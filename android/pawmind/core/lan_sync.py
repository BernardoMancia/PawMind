from __future__ import annotations

import base64
import hashlib
import hmac
import http.server
import ipaddress
import json
import secrets
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

from ..store import _sem_nan
from .unified_backup import MAX_BUNDLE_BYTES, merge_unified_bundles, validate_bundle

_LAN_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _lan_urlopen(req: urllib.request.Request, timeout: float):
    if urllib.request.getproxies():
        return _LAN_NO_PROXY_OPENER.open(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout)

PORT_MIN = 45820
PORT_MAX = 45890
MAX_FAILED_PINS = 5
MAX_CONCURRENT_REQUESTS = 4
SOCKET_TIMEOUT_SECONDS = 10.0
PBKDF2_ITERATIONS = 60_000
MAX_WIRE_BYTES = int(MAX_BUNDLE_BYTES * 1.45) + 65536


def local_lan_ip() -> str:
    for probe_ip in ("192.0.2.1", "8.8.8.8"):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((probe_ip, 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            continue
        finally:
            sock.close()
    return "127.0.0.1"


def validate_peer_endpoint(host: str, port: int) -> tuple[str, int]:
    clean_host = str(host or "").strip()
    if clean_host.startswith("[") and clean_host.endswith("]"):
        clean_host = clean_host[1:-1]
    try:
        addr = ipaddress.ip_address(clean_host)
    except ValueError as exc:
        raise ValueError("Host deve ser um endereço IP local da mesma rede Wi-Fi.") from exc
    mapped = getattr(addr, "ipv4_mapped", None)
    eff = mapped if mapped is not None else addr
    if str(eff) == "169.254.169.254" or eff.is_unspecified or eff.is_multicast:
        raise ValueError("Endereço IP não permitido para sincronização local.")
    if not (eff.is_private or eff.is_loopback or eff.is_link_local):
        raise ValueError("A sincronização aceita apenas IPs da rede local (RFC1918/LAN).")
    try:
        p = int(port)
    except (TypeError, ValueError) as exc:
        raise ValueError("Porta inválida.") from exc
    if eff.is_loopback:
        if not (1024 <= p <= 65535):
            raise ValueError(f"Porta deve estar entre {PORT_MIN} e {PORT_MAX}.")
    elif not (PORT_MIN <= p <= PORT_MAX):
        raise ValueError(f"Porta deve estar entre {PORT_MIN} e {PORT_MAX}.")
    return str(addr), p


def generate_pin() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_qr_token() -> str:
    return secrets.token_urlsafe(16)


def _format_url_host(host: str) -> str:
    return f"[{host}]" if ":" in host and not host.startswith("[") else host


def request_token(pin: str, server_nonce: str, client_nonce: str, method: str, path: str) -> str:
    salt = f"pawmind-auth-v2:{server_nonce}".encode("utf-8")
    auth_key = hashlib.pbkdf2_hmac("sha256", str(pin).strip().encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=32)
    msg = f"pawmind:v2:{server_nonce}:{client_nonce}:{method.upper()}:{path}".encode("utf-8")
    return hmac.new(auth_key, msg, hashlib.sha256).hexdigest()


def _derive_keys(pin: str, server_nonce: str, iv: bytes) -> tuple[bytes, bytes]:
    salt = f"pawmind-lan-v2:{server_nonce}:".encode("utf-8") + iv
    material = hashlib.pbkdf2_hmac("sha256", str(pin).strip().encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=64)
    return material[:32], material[32:]


def _xor_ctr_stream(enc_key: bytes, iv: bytes, data: bytes) -> bytes:
    if not data:
        return b""
    out = bytearray(len(data))
    n = len(data)
    block_idx = 0
    pos = 0
    while pos < n:
        ks = hmac.new(enc_key, iv + block_idx.to_bytes(4, "big"), hashlib.sha256).digest()
        chunk = data[pos : pos + 32]
        clen = len(chunk)
        x = int.from_bytes(chunk, "big") ^ int.from_bytes(ks[:clen], "big")
        out[pos : pos + clen] = x.to_bytes(clen, "big")
        pos += clen
        block_idx += 1
    return bytes(out)


def encrypt_payload(pin: str, server_nonce: str, client_nonce: str, path: str, obj: dict) -> dict:
    raw = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(raw) > MAX_BUNDLE_BYTES + 16384:
        raise ValueError("Payload excede o limite máximo permitido.")
    iv = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(pin, server_nonce, iv)
    ct = _xor_ctr_stream(enc_key, iv, raw)
    aad = f"{server_nonce}:{client_nonce}:{path}".encode("utf-8")
    tag = hmac.new(mac_key, b"pawmind-v2:" + aad + iv + ct, hashlib.sha256).hexdigest()
    return {
        "enc": "v2",
        "iv": iv.hex(),
        "ct": base64.b64encode(ct).decode("ascii"),
        "tag": tag,
    }


def decrypt_payload(pin: str, server_nonce: str, client_nonce: str, path: str, envelope: dict) -> dict:
    if not isinstance(envelope, dict) or envelope.get("enc") != "v2":
        raise ValueError("Envelope criptográfico inválido.")
    try:
        iv = bytes.fromhex(str(envelope.get("iv", "")))
        if len(iv) != 16:
            raise ValueError("IV inválido.")
        ct = base64.b64decode(str(envelope.get("ct", "")).encode("ascii"), validate=True)
        tag = str(envelope.get("tag", ""))
    except Exception as exc:
        raise ValueError("Pacote cifrado malformado.") from exc
    if len(ct) > MAX_BUNDLE_BYTES + 16384:
        raise ValueError("Pacote cifrado excede o limite permitido.")
    enc_key, mac_key = _derive_keys(pin, server_nonce, iv)
    aad = f"{server_nonce}:{client_nonce}:{path}".encode("utf-8")
    expected_tag = hmac.new(mac_key, b"pawmind-v2:" + aad + iv + ct, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(tag.encode("utf-8", errors="ignore"), expected_tag.encode("utf-8")):
        raise ValueError("Falha de autenticação do pacote (PIN ou integridade inválida).")
    plain = _xor_ctr_stream(enc_key, iv, ct)
    parsed = json.loads(plain.decode("utf-8"), parse_constant=_sem_nan)
    if not isinstance(parsed, dict):
        raise ValueError("Payload decifrado inválido.")
    return parsed


def pairing_uri(host: str, port: int, pin: str, mode: str = "teleport", role: str = "receive") -> str:
    clean_host, clean_port = validate_peer_endpoint(host, port)
    clean_mode = "sync" if mode == "sync" else "teleport"
    clean_role = role if role in ("send", "receive", "sync") else "receive"
    q = urllib.parse.urlencode({"host": clean_host, "port": str(clean_port), "pin": str(pin).strip(), "mode": clean_mode, "role": clean_role})
    return f"pawmind://sync?{q}"


def parse_pairing_input(text: str) -> dict:
    raw = str(text or "").strip()
    if (raw.startswith("pawmind://") or raw.startswith("pestinha://")):
        parsed = urllib.parse.urlparse(raw)
        qs = urllib.parse.parse_qs(parsed.query)
        host = (qs.get("host") or [""])[0].strip()
        port = int((qs.get("port") or ["0"])[0])
        clean_host, clean_port = validate_peer_endpoint(host, port)
        pin = (qs.get("pin") or [""])[0].strip()
        mode = (qs.get("mode") or ["teleport"])[0].strip()
        role = (qs.get("role") or ["receive"])[0].strip()
        if mode not in ("teleport", "sync"):
            mode = "teleport"
        if role not in ("send", "receive", "sync"):
            role = "receive"
        return {"host": clean_host, "port": clean_port, "pin": pin, "mode": mode, "role": role}
    parts = raw.split()
    host_port = parts[0] if parts else ""
    pin = parts[1] if len(parts) > 1 else ""
    if ":" in host_port:
        host, port_s = host_port.rsplit(":", 1)
        clean_host, clean_port = validate_peer_endpoint(host.strip(), int(port_s))
        return {"host": clean_host, "port": clean_port, "pin": pin.strip(), "mode": "teleport", "role": "receive"}
    raise ValueError("Informe `IP:PORTA` ou a URI `pawmind://sync?...`.")


class LanSyncServer:

    def __init__(
        self,
        device_name: str = "PawMind",
        mode: str = "teleport",
        role: str = "receive",
        on_receive: Callable[[dict, str], None] | None = None,
        bundle_provider: Callable[[], dict] | None = None,
        on_pulled: Callable[[str], None] | None = None,
        on_synced: Callable[[dict], None] | None = None,
        bind_host: str | None = None,
        timeout_seconds: int = 300,
        pin: str | None = None,
    ):
        self.device_name = device_name
        self.mode = "sync" if mode == "sync" else "teleport"
        self.role = role if role in ("send", "receive", "sync") else "receive"
        self.on_receive = on_receive
        self.bundle_provider = bundle_provider
        self.on_pulled = on_pulled
        self.on_synced = on_synced
        self.host = "127.0.0.1" if bind_host == "127.0.0.1" else (bind_host if bind_host and bind_host != "0.0.0.0" else local_lan_ip())
        self.bind_host = self.host
        self.timeout_seconds = max(30, int(timeout_seconds))
        self.pin = pin or generate_pin()
        self.qr_token = generate_qr_token() if pin is None else self.pin
        self.nonce = secrets.token_hex(16)
        self.port: int = 0
        self.failed_attempts = 0
        self.completed = False
        self._in_progress = False
        self.last_error = ""
        self._httpd: http.server.ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._timer: threading.Timer | None = None
        self._stop_timer: threading.Timer | None = None
        self._lock = threading.Lock()
        self._used_nonces: set[str] = set()
        self._sem = threading.BoundedSemaphore(MAX_CONCURRENT_REQUESTS)

    def _schedule_close(self, delay: float = 0.35):
        def _do():
            self.stop()
        t = threading.Timer(delay, _do)
        t.daemon = True
        self._stop_timer = t
        t.start()

    def start(self) -> dict:
        if self._httpd is not None:
            self.stop()
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            timeout = SOCKET_TIMEOUT_SECONDS

            def setup(self):
                self.request.settimeout(SOCKET_TIMEOUT_SECONDS)
                super().setup()

            def log_message(self, fmt, *args):
                return

            def _send_json(self, code: int, obj: dict):
                payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def _check_auth(self, method: str, path: str) -> tuple[str, str] | None:
                cnonce = (self.headers.get("X-PawMind-Client-Nonce") or "").strip()
                supplied_tok = (self.headers.get("X-PawMind-Token") or "").strip()
                err_code = 0
                err_msg = ""
                with outer._lock:
                    if outer.completed:
                        err_code, err_msg = 410, "Sessão já concluída."
                    elif outer._in_progress:
                        err_code, err_msg = 409, "Transferência já em andamento."
                    elif outer.failed_attempts >= MAX_FAILED_PINS:
                        err_code, err_msg = 429, "PIN bloqueado por excesso de tentativas."
                    else:
                        nonce_already_used = cnonce in outer._used_nonces
                        s_nonce = outer.nonce
                        candidates = (outer.qr_token,) if outer.qr_token == outer.pin else (outer.qr_token, outer.pin)
                if err_code:
                    self._send_json(err_code, {"error": err_msg})
                    return None

                ok = False
                matched_secret = ""
                try:
                    if cnonce and 12 <= len(cnonce) <= 64 and not nonce_already_used and supplied_tok:
                        for cand in candidates:
                            expected_tok = request_token(cand, s_nonce, cnonce, method, path)
                            if hmac.compare_digest(
                                supplied_tok.encode("utf-8", errors="ignore"),
                                expected_tok.encode("utf-8"),
                            ):
                                ok = True
                                matched_secret = cand
                                break
                except Exception:
                    ok = False

                lockout_now = False
                with outer._lock:
                    if outer.completed:
                        err_code, err_msg = 410, "Sessão já concluída."
                    elif outer._in_progress:
                        err_code, err_msg = 409, "Transferência já em andamento."
                    elif outer.failed_attempts >= MAX_FAILED_PINS:
                        err_code, err_msg = 429, "PIN bloqueado por excesso de tentativas."
                    elif not ok or cnonce in outer._used_nonces:
                        ok = False
                        outer.failed_attempts += 1
                        lockout_now = outer.failed_attempts >= MAX_FAILED_PINS
                    else:
                        outer._used_nonces.add(cnonce)
                        outer._in_progress = True
                if err_code:
                    self._send_json(err_code, {"error": err_msg})
                    return None
                if not ok:
                    if lockout_now:
                        self._send_json(429, {"error": "PIN bloqueado por excesso de tentativas."})
                        outer._schedule_close(0.15)
                    else:
                        self._send_json(403, {"error": "Autenticação inválida."})
                    return None
                return cnonce, matched_secret

            def _read_body(self) -> bytes | None:
                try:
                    length = int(self.headers.get("Content-Length") or "0")
                except ValueError:
                    self._send_json(400, {"error": "Cabeçalho inválido."})
                    return None
                if length <= 0 or length > MAX_WIRE_BYTES:
                    self._send_json(413, {"error": "Pacote inválido ou acima do limite."})
                    return None
                data = self.rfile.read(length)
                if len(data) != length:
                    self._send_json(400, {"error": "Corpo incompleto."})
                    return None
                return data

            def do_GET(self):
                if not outer._sem.acquire(blocking=False):
                    self._send_json(503, {"error": "Servidor ocupado."})
                    return
                try:
                    if self.path == "/ping":
                        self._send_json(200, {
                            "app": "pawmind",
                            "proto": 2,
                            "device": outer.device_name,
                            "mode": outer.mode,
                            "role": outer.role,
                            "nonce": outer.nonce,
                        })
                        return
                    if self.path == "/bundle":
                        if outer.role != "send" or outer.bundle_provider is None:
                            self._send_json(405, {"error": "Servidor não está configurado para envio."})
                            return
                        auth = self._check_auth("GET", "/bundle")
                        if not auth:
                            return
                        cnonce, secret = auth
                        try:
                            bundle = outer.bundle_provider()
                            enc = encrypt_payload(secret, outer.nonce, cnonce, "/bundle", {"ok": True, "mode": outer.mode, "bundle": bundle})
                            self._send_json(200, enc)
                            with outer._lock:
                                outer.completed = True
                                outer._in_progress = False
                            if outer.on_pulled is not None:
                                try:
                                    outer.on_pulled(outer.mode)
                                except Exception:
                                    pass
                            outer._schedule_close(0.35)
                        except Exception as exc:
                            with outer._lock:
                                outer._in_progress = False
                            outer.last_error = str(exc)
                            try:
                                self._send_json(500, {"error": "Falha interna ao preparar pacote."})
                            except OSError:
                                pass
                        return
                    self._send_json(404, {"error": "Endpoint não encontrado."})
                finally:
                    outer._sem.release()

            def do_POST(self):
                if not outer._sem.acquire(blocking=False):
                    self._send_json(503, {"error": "Servidor ocupado."})
                    return
                try:
                    if self.path == "/transfer":
                        if outer.role != "receive":
                            self._send_json(405, {"error": "Servidor não está configurado para recebimento."})
                            return
                        auth = self._check_auth("POST", "/transfer")
                        if not auth:
                            return
                        cnonce, secret = auth
                        try:
                            raw = self._read_body()
                            if raw is None:
                                with outer._lock:
                                    outer._in_progress = False
                                return
                            wire = json.loads(raw.decode("utf-8"), parse_constant=_sem_nan)
                            envelope = decrypt_payload(secret, outer.nonce, cnonce, "/transfer", wire)
                            mode = "sync" if envelope.get("mode") == "sync" else "teleport"
                            bundle = validate_bundle(envelope.get("bundle", envelope))
                            if outer.on_receive is not None:
                                outer.on_receive(bundle, mode)
                            with outer._lock:
                                outer.completed = True
                                outer._in_progress = False
                            self._send_json(200, {"ok": True, "mode": mode, "pet_id": bundle["pet_id"]})
                            outer._schedule_close(0.35)
                        except Exception as exc:
                            with outer._lock:
                                outer._in_progress = False
                            outer.last_error = str(exc)
                            self._send_json(400, {"error": "Pacote inválido."})
                        return

                    if self.path == "/sync":
                        if outer.role != "sync" or outer.bundle_provider is None:
                            self._send_json(405, {"error": "Sincronização bidirecional indisponível neste servidor."})
                            return
                        auth = self._check_auth("POST", "/sync")
                        if not auth:
                            return
                        cnonce, secret = auth
                        try:
                            raw = self._read_body()
                            if raw is None:
                                with outer._lock:
                                    outer._in_progress = False
                                return
                            wire = json.loads(raw.decode("utf-8"), parse_constant=_sem_nan)
                            envelope = decrypt_payload(secret, outer.nonce, cnonce, "/sync", wire)
                            remote_bundle = validate_bundle(envelope.get("bundle", envelope))
                            local_bundle = validate_bundle(outer.bundle_provider())
                            merged = merge_unified_bundles(local_bundle, remote_bundle)
                            if outer.on_synced is not None:
                                outer.on_synced(merged)
                            elif outer.on_receive is not None:
                                outer.on_receive(merged, "sync")
                            enc = encrypt_payload(secret, outer.nonce, cnonce, "/sync", {"ok": True, "mode": "sync", "bundle": merged})
                            self._send_json(200, enc)
                            with outer._lock:
                                outer.completed = True
                                outer._in_progress = False
                            outer._schedule_close(0.35)
                        except Exception as exc:
                            with outer._lock:
                                outer._in_progress = False
                            outer.last_error = str(exc)
                            try:
                                self._send_json(400, {"error": "Falha ao sincronizar pacotes."})
                            except OSError:
                                pass
                        return

                    self._send_json(404, {"error": "Endpoint não encontrado."})
                finally:
                    outer._sem.release()

        server_cls = http.server.ThreadingHTTPServer
        try:
            if ipaddress.ip_address(self.bind_host).version == 6:
                class _IPv6ThreadingHTTPServer(http.server.ThreadingHTTPServer):
                    address_family = socket.AF_INET6
                server_cls = _IPv6ThreadingHTTPServer
        except ValueError:
            pass
        for candidate_port in range(PORT_MIN, PORT_MAX + 1):
            try:
                self._httpd = server_cls((self.bind_host, candidate_port), Handler)
                self._httpd.daemon_threads = True
                self.port = candidate_port
                break
            except OSError:
                continue
        if self._httpd is None:
            raise OSError(f"Nenhuma porta LAN disponível entre {PORT_MIN} e {PORT_MAX}.")

        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        self._timer = threading.Timer(self.timeout_seconds, self.stop)
        self._timer.daemon = True
        self._timer.start()
        return self.info()

    def info(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "pin": self.pin,
            "qr_token": self.qr_token,
            "mode": self.mode,
            "role": self.role,
            "uri": pairing_uri(self.host, self.port, self.qr_token, self.mode, self.role),
            "completed": self.completed,
        }

    def stop(self):
        with self._lock:
            timer = self._timer
            self._timer = None
            stop_timer = self._stop_timer
            self._stop_timer = None
            httpd = self._httpd
            self._httpd = None
        if timer is not None:
            timer.cancel()
        if stop_timer is not None:
            stop_timer.cancel()
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass


def _read_limited(resp, limit: int = MAX_WIRE_BYTES) -> bytes:
    data = resp.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Resposta do dispositivo excedeu o tamanho máximo permitido.")
    return data


def _ping_peer(base: str, timeout: float) -> dict:
    ping_req = urllib.request.Request(f"{base}/ping", method="GET")
    with _lan_urlopen(ping_req, timeout=timeout) as resp:
        meta = json.loads(_read_limited(resp, 65536).decode("utf-8"), parse_constant=_sem_nan)
    if meta.get("app") != "pawmind":
        raise ValueError("Dispositivo de destino não é um PawMind.")
    nonce = str(meta.get("nonce", "")).strip()
    if len(nonce) < 12:
        raise ValueError("Handshake inválido do dispositivo remoto.")
    return meta


def send_bundle_to_peer(host: str, port: int, pin: str, bundle: dict, mode: str = "teleport", timeout: float = 15.0) -> dict:
    clean_host, clean_port = validate_peer_endpoint(host, port)
    base = f"http://{_format_url_host(clean_host)}:{clean_port}"
    meta = _ping_peer(base, timeout)
    snonce = str(meta["nonce"])
    cnonce = secrets.token_hex(16)
    wire = encrypt_payload(pin, snonce, cnonce, "/transfer", {"mode": mode, "bundle": bundle})
    payload = json.dumps(wire, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/transfer",
        data=payload,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-PawMind-Client-Nonce": cnonce,
            "X-PawMind-Token": request_token(pin, snonce, cnonce, "POST", "/transfer"),
        },
        method="POST",
    )
    with _lan_urlopen(req, timeout=timeout) as resp:
        return json.loads(_read_limited(resp, 65536).decode("utf-8"), parse_constant=_sem_nan)


def pull_bundle_from_peer(host: str, port: int, pin: str, timeout: float = 15.0) -> dict:
    clean_host, clean_port = validate_peer_endpoint(host, port)
    base = f"http://{_format_url_host(clean_host)}:{clean_port}"
    meta = _ping_peer(base, timeout)
    snonce = str(meta["nonce"])
    cnonce = secrets.token_hex(16)
    req = urllib.request.Request(
        f"{base}/bundle",
        headers={
            "X-PawMind-Client-Nonce": cnonce,
            "X-PawMind-Token": request_token(pin, snonce, cnonce, "GET", "/bundle"),
        },
        method="GET",
    )
    with _lan_urlopen(req, timeout=timeout) as resp:
        wire = json.loads(_read_limited(resp).decode("utf-8"), parse_constant=_sem_nan)
    data = decrypt_payload(pin, snonce, cnonce, "/bundle", wire)
    data["bundle"] = validate_bundle(data["bundle"])
    return data


def sync_bundle_with_peer(host: str, port: int, pin: str, local_bundle: dict, timeout: float = 20.0) -> dict:
    clean_host, clean_port = validate_peer_endpoint(host, port)
    base = f"http://{_format_url_host(clean_host)}:{clean_port}"
    meta = _ping_peer(base, timeout)
    snonce = str(meta["nonce"])
    cnonce = secrets.token_hex(16)
    wire = encrypt_payload(pin, snonce, cnonce, "/sync", {"mode": "sync", "bundle": local_bundle})
    payload = json.dumps(wire, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/sync",
        data=payload,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-PawMind-Client-Nonce": cnonce,
            "X-PawMind-Token": request_token(pin, snonce, cnonce, "POST", "/sync"),
        },
        method="POST",
    )
    with _lan_urlopen(req, timeout=timeout) as resp:
        resp_wire = json.loads(_read_limited(resp).decode("utf-8"), parse_constant=_sem_nan)
    data = decrypt_payload(pin, snonce, cnonce, "/sync", resp_wire)
    data["bundle"] = validate_bundle(data["bundle"])
    return data


_QR_VERSIONS_L = [
    (1, 21, 19, 7, ()),
    (2, 25, 34, 10, (6, 18)),
    (3, 29, 55, 15, (6, 22)),
    (4, 33, 80, 20, (6, 26)),
    (5, 37, 108, 26, (6, 30)),
    (6, 41, 136, 18, (6, 34)),
]

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_encode(data: list[int], ec_len: int) -> list[int]:
    gen = [1]
    for i in range(ec_len):
        nxt = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, _GF_EXP[i])
        gen = nxt
    rem = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = rem[i]
        if coef:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], coef)
    return rem[len(data):]


def _format_bits_l(mask: int) -> int:
    data = (0b01 << 3) | (mask & 0b111)
    rem = data << 10
    for i in range(4, -1, -1):
        if rem & (1 << (i + 10)):
            rem ^= 0b10100110111 << i
    return ((data << 10) | rem) ^ 0b101010000010010


def _qr_mask_cond(mask: int, r: int, c: int) -> bool:
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _qr_penalty(mat: list[list[bool]]) -> int:
    n = len(mat)
    score = 0
    for r in range(n):
        run = 1
        prev = mat[r][0]
        for c in range(1, n):
            if mat[r][c] == prev:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                prev = mat[r][c]
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(n):
        run = 1
        prev = mat[0][c]
        for r in range(1, n):
            if mat[r][c] == prev:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                prev = mat[r][c]
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if mat[r][c + 1] == v and mat[r + 1][c] == v and mat[r + 1][c + 1] == v:
                score += 3
    p1 = (True, False, True, True, True, False, True, False, False, False, False)
    p2 = (False, False, False, False, True, False, True, True, True, False, True)
    for r in range(n):
        row = mat[r]
        for c in range(n - 10):
            seg = tuple(row[c : c + 11])
            if seg == p1 or seg == p2:
                score += 40
    for c in range(n):
        for r in range(n - 10):
            seg = tuple(mat[r + k][c] for k in range(11))
            if seg == p1 or seg == p2:
                score += 40
    dark = sum(1 for row in mat for v in row if v)
    ratio = (dark * 100) / (n * n)
    k = int(abs(ratio - 50.0) // 5)
    score += k * 10
    return score


def _apply_format_bits(mat: list[list[bool]], mask: int):
    size = len(mat)
    fmt = _format_bits_l(mask)
    fmt_coords_1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    fmt_coords_2 = [
        (size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
        (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1),
    ]
    for i in range(15):
        v = bool((fmt >> (14 - i)) & 1)
        r1, c1 = fmt_coords_1[i]
        r2, c2 = fmt_coords_2[i]
        mat[r1][c1] = v
        mat[r2][c2] = v


def encode_qr_matrix(text: str) -> list[list[bool]]:
    raw = text.encode("utf-8")
    chosen = None
    for spec in _QR_VERSIONS_L:
        cap = spec[2] - 2
        if len(raw) <= cap:
            chosen = spec
            break
    if chosen is None:
        raise ValueError("Texto excede a capacidade máxima do QR Code compacto (134 bytes).")

    version, size, total_data, ec_len, aligns = chosen
    bits: list[int] = []

    def push(val: int, width: int):
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push(0b0100, 4)
    push(len(raw), 8)
    for b in raw:
        push(b, 8)
    push(0, min(4, total_data * 8 - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    codewords = [
        sum(bits[i + k] << (7 - k) for k in range(8))
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = (0xEC, 0x11)
    idx = 0
    while len(codewords) < total_data:
        codewords.append(pad_bytes[idx % 2])
        idx += 1

    if version == 6:
        b1, b2 = codewords[:68], codewords[68:]
        e1, e2 = _rs_encode(b1, ec_len), _rs_encode(b2, ec_len)
        stream = [x for pair in zip(b1, b2) for x in pair] + [x for pair in zip(e1, e2) for x in pair]
    else:
        stream = codewords + _rs_encode(codewords, ec_len)

    base = [[False] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    def set_mod(r: int, c: int, val: bool, is_func: bool = True):
        if 0 <= r < size and 0 <= c < size:
            base[r][c] = val
            if is_func:
                reserved[r][c] = True

    def place_finder(r0: int, c0: int):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_core = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_mod(r, c, in_outer and (on_border or in_core), True)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    for i in range(8, size - 8):
        set_mod(6, i, i % 2 == 0, True)
        set_mod(i, 6, i % 2 == 0, True)

    for ar in aligns:
        for ac in aligns:
            if reserved[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    set_mod(ar + dr, ac + dc, max(abs(dr), abs(dc)) != 1, True)

    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(8):
        reserved[8][size - 1 - i] = True
        reserved[size - 1 - i][8] = True
    set_mod(size - 8, 8, True, True)

    data_bits = [(byte >> shift) & 1 for byte in stream for shift in range(7, -1, -1)]
    bit_i = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    b = data_bits[bit_i] if bit_i < len(data_bits) else 0
                    bit_i += 1
                    base[r][c] = bool(b)
        upward = not upward
        col -= 2

    best_mat = None
    best_score = 10**9
    for mask in range(8):
        cand = [row[:] for row in base]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and _qr_mask_cond(mask, r, c):
                    cand[r][c] = not cand[r][c]
        _apply_format_bits(cand, mask)
        sc = _qr_penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    return best_mat if best_mat is not None else base
