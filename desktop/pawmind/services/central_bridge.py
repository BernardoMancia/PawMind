from __future__ import annotations

import collections
from datetime import datetime, timedelta, timezone
import getpass
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import ssl
import sys
import threading
import time
import urllib.parse

from .. import config

_MAX_LOG_ROWS = 50_000
_MAX_LOG_AGE_DAYS = 30
_PRUNE_EVERY = 500
_TRUTHY = frozenset({"1", "true", "yes", "on", "sim"})


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    try:
        for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            key = k.strip()
            val = v.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            if key:
                out[key] = val
    except OSError:
        return {}
    return out


def _resolve_env(bundle_root: Path | None = None, data_root: Path | None = None) -> dict[str, str]:
    merged: dict[str, str] = {}
    candidates: list[Path] = []
    if bundle_root is not None:
        br = Path(bundle_root).resolve()
        candidates.extend([br.parent / ".env", br / ".env"])
    if data_root is not None:
        candidates.append(Path(data_root).resolve() / ".env")
    for cand in candidates:
        if cand.is_file():
            merged.update(_parse_dotenv(cand))
    for k in (
        "PAWMIND_CENTRAL_MONITOR",
        "CENTRAL_LOGS_ROOT",
        "CENTRAL_API_URL",
        "CENTRAL_APP_TOKEN",
        "CENTRAL_ENVIRONMENT",
        "CENTRAL_HEALTH_PORT",
    ):
        ev = os.environ.get(k)
        if ev is not None:
            merged[k] = ev
    return merged


def _validate_api_url(raw: str) -> str:
    cleaned = str(raw or "").strip().rstrip("/")
    if not cleaned:
        return ""
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return cleaned


class CentralMonitorBridge:
    def __init__(
        self,
        *,
        logs_root: str | Path,
        app_name: str = "pawmind",
        version: str | None = None,
        environment: str = "producao",
        health_port: int = 0,
        api_url: str = "",
        app_token: str = "",
        sbom_files: list[str] | None = None,
        sensitive_paths: list[str] | None = None,
        heartbeat_interval_sec: float = 60.0,
    ):
        self.app_name = str(app_name or "pawmind").strip()
        self.version = str(version or config.APP_VERSAO)
        self.environment = str(environment or "producao").strip().lower()
        if self.environment not in ("producao", "homologacao"):
            self.environment = "producao"
        self.port = max(0, min(65535, int(health_port or 0)))
        self.api_url = _validate_api_url(api_url)
        self.app_token = str(app_token or "").strip()
        self.sbom_files = list(sbom_files or [])
        self.sensitive_paths = list(sensitive_paths or [])
        self.project_dir = Path(logs_root) / self.app_name
        self.logs_db_path = self.project_dir / "logs.db"
        self.manifest_path = self.project_dir / "central-app.json"
        self.started_mono = time.monotonic()
        self.started_at = _utc_now()
        self.degraded = False
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None
        self._write_count = 0
        self._http_server: ThreadingHTTPServer | None = None
        self._http_thread: threading.Thread | None = None
        self._stop_ev = threading.Event()
        self._queue: collections.deque[dict] = collections.deque(maxlen=250)
        self._q_cond = threading.Condition()
        self._worker: threading.Thread | None = None
        self._hb_thread: threading.Thread | None = None
        self._hb_interval = max(15.0, float(heartbeat_interval_sec))
        self._init_storage()
        if self.port > 0:
            self._start_health_server()
        self.write_manifest()
        if self.api_url and self.app_token:
            self._start_remote_workers()

    def _init_storage(self):
        try:
            self.project_dir.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.logs_db_path), timeout=5.0, check_same_thread=False)
            conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS logs ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "timestamp TEXT NOT NULL, "
                "level TEXT NOT NULL, "
                "source TEXT NOT NULL, "
                "message TEXT NOT NULL, "
                "raw_line TEXT NOT NULL)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp)")
            conn.commit()
            with self._lock:
                self._conn = conn
        except Exception:
            self.degraded = True

    def health_payload(self) -> dict:
        return {
            "status": "ok",
            "app_name": self.app_name,
            "version": self.version,
            "uptime_sec": round(time.monotonic() - self.started_mono, 2),
        }

    def write_manifest(self):
        try:
            owner = getpass.getuser()
        except Exception:
            owner = "user"
        runtime = "windows_service" if sys.platform == "win32" else "systemd"
        payload = {
            "schema_version": "2.0",
            "app_name": self.app_name,
            "version": self.version,
            "runtime": runtime,
            "service_name": self.app_name,
            "owner_user": owner,
            "port": self.port,
            "health_url": f"http://127.0.0.1:{self.port}/health" if self.port > 0 else "",
            "environment": self.environment,
            "logs_db_path": str(self.logs_db_path),
            "protected": False,
            "pid": os.getpid(),
            "updated_at": _utc_now(),
        }
        if self.sbom_files:
            payload["sbom_files"] = self.sbom_files
        if self.sensitive_paths:
            payload["sensitive_paths"] = self.sensitive_paths
        try:
            self.project_dir.mkdir(parents=True, exist_ok=True)
            tmp = self.manifest_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.manifest_path)
        except OSError:
            self.degraded = True

    def _start_health_server(self):
        bridge = self

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.split("?", 1)[0] == "/health":
                    body = json.dumps(bridge.health_payload()).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

            def log_message(self, format, *args):
                return

        try:
            srv = ThreadingHTTPServer(("127.0.0.1", self.port), _Handler)
            self.port = int(srv.server_address[1])
            self._http_server = srv
            t = threading.Thread(target=srv.serve_forever, name="PawMindHealthHTTP", daemon=True)
            t.start()
            self._http_thread = t
        except OSError:
            self.port = 0
            self.degraded = True

    def _prune_locked(self, conn: sqlite3.Connection):
        try:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=_MAX_LOG_AGE_DAYS)).isoformat().replace("+00:00", "Z")
            conn.execute("DELETE FROM logs WHERE timestamp < ?", (cutoff,))
            row = conn.execute("SELECT COUNT(*) FROM logs").fetchone()
            total = int(row[0]) if row else 0
            if total > _MAX_LOG_ROWS:
                excess = total - _MAX_LOG_ROWS
                conn.execute(
                    "DELETE FROM logs WHERE id IN (SELECT id FROM logs ORDER BY id ASC LIMIT ?)",
                    (excess,),
                )
            conn.commit()
            conn.execute("PRAGMA incremental_vacuum(200)")
        except sqlite3.Error:
            pass

    def record_log(self, level: str, source: str, message: str, raw_line: str = ""):
        if self._stop_ev.is_set():
            return
        ts = _utc_now()
        lvl = str(level or "INFO").upper()[:16]
        src = str(source or "pawmind")[:64]
        msg = str(message or "")[:2000]
        raw = str(raw_line or f"{ts} [{src}] {msg}")[:2200]
        with self._lock:
            conn = self._conn
            if conn is not None:
                try:
                    conn.execute(
                        "INSERT INTO logs (timestamp, level, source, message, raw_line) VALUES (?, ?, ?, ?, ?)",
                        (ts, lvl, src, msg, raw),
                    )
                    conn.commit()
                    self._write_count += 1
                    if (self._write_count % _PRUNE_EVERY) == 0:
                        self._prune_locked(conn)
                except sqlite3.Error:
                    self.degraded = True
        if lvl in ("ERROR", "CRITICAL") and self.api_url and self.app_token:
            self._enqueue({
                "path": "/api/v1/sdk/event",
                "body": {
                    "app_name": self.app_name,
                    "timestamp": ts,
                    "level": lvl,
                    "source": src,
                    "message": msg,
                    "raw_line": raw,
                    "trigger_alert": lvl == "CRITICAL",
                },
            })

    def _enqueue(self, item: dict):
        with self._q_cond:
            self._queue.append(item)
            self._q_cond.notify()

    def _post_json(self, path: str, body: dict) -> bool:
        if not self.api_url or not self.app_token:
            return False
        parsed = urllib.parse.urlparse(self.api_url)
        host = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        full_path = f"{parsed.path.rstrip('/')}{path}"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "X-App-Token": self.app_token,
            "User-Agent": f"PawMind/{self.version}",
        }
        conn = None
        try:
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(host, port, timeout=5.0, context=ssl.create_default_context())
            else:
                conn = http.client.HTTPConnection(host, port, timeout=5.0)
            conn.request("POST", full_path, body=data, headers=headers)
            resp = conn.getresponse()
            resp.read(4096)
            return 200 <= int(resp.status) < 300
        except Exception:
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _start_remote_workers(self):
        def _sender():
            while True:
                with self._q_cond:
                    while not self._queue and not self._stop_ev.is_set():
                        self._q_cond.wait(timeout=1.0)
                    if not self._queue and self._stop_ev.is_set():
                        return
                    item = self._queue.popleft()
                self._post_json(item["path"], item["body"])

        def _hb():
            while not self._stop_ev.is_set():
                self._enqueue({
                    "path": "/api/v1/sdk/heartbeat",
                    "body": {
                        "app_name": self.app_name,
                        "version": self.version,
                        "pid": os.getpid(),
                        "uptime_sec": round(time.monotonic() - self.started_mono, 2),
                        "timestamp": _utc_now(),
                    },
                })
                self._stop_ev.wait(self._hb_interval)

        self._worker = threading.Thread(target=_sender, name="PawMindCentralSender", daemon=True)
        self._worker.start()
        self._hb_thread = threading.Thread(target=_hb, name="PawMindCentralHB", daemon=True)
        self._hb_thread.start()

    def stop(self):
        self._stop_ev.set()
        with self._q_cond:
            self._q_cond.notify_all()
        srv = self._http_server
        self._http_server = None
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass
        for t in (self._hb_thread, self._worker):
            if t is not None and t.is_alive():
                t.join(timeout=1.5)
        with self._lock:
            conn = self._conn
            self._conn = None
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def maybe_create_central_bridge(*, bundle_root: Path | None = None, data_root: Path | None = None) -> CentralMonitorBridge | None:
    if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen" and os.environ.get("PAWMIND_CENTRAL_MONITOR", "").lower() not in _TRUTHY:
        return None
    env = _resolve_env(bundle_root=bundle_root, data_root=data_root)
    enabled = str(env.get("PAWMIND_CENTRAL_MONITOR", "")).strip().lower() in _TRUTHY
    logs_root = str(env.get("CENTRAL_LOGS_ROOT", "")).strip()
    if not enabled or not logs_root:
        return None
    try:
        port = int(str(env.get("CENTRAL_HEALTH_PORT", "0") or "0").strip())
    except ValueError:
        port = 0
    sbom: list[str] = []
    if bundle_root is not None:
        req = Path(bundle_root).resolve() / "requirements.txt"
        if req.is_file():
            sbom.append(str(req))
    return CentralMonitorBridge(
        logs_root=logs_root,
        app_name="pawmind",
        version=config.APP_VERSAO,
        environment=env.get("CENTRAL_ENVIRONMENT", "producao"),
        health_port=port,
        api_url=env.get("CENTRAL_API_URL", ""),
        app_token=env.get("CENTRAL_APP_TOKEN", ""),
        sbom_files=sbom,
    )
