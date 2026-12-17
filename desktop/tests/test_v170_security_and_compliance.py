from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import socket
import sqlite3
import threading
import types
import urllib.request

import pytest

from pawmind.core import ai_chat
from pawmind.core.self_module_forge import PetSandboxAPI, SafeModuleValidator, SelfModuleForge
from pawmind.plataforma.audio_router import VolumeGuard
from pawmind.plataforma.secret_store import SecretProtectionError, protect_secret
from pawmind.services.central_bridge import CentralMonitorBridge
from pawmind.services.persistence import PersistenceService

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_audit_module():
    spec = importlib.util.spec_from_file_location("audit_clean_repo_mod", REPO_ROOT / "tools" / "audit_clean_repo.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_sandbox_blocks_match_class_fstring_bomb_pow_and_loop_growth(tmp_path):
    rce_payload = (
        "class Exploit:\n"
        "    def tick(self, api):\n"
        "        match api:\n"
        "            case object(__class__=c):\n"
        "                return c\n"
    )
    ok, errs = SafeModuleValidator.validate(rce_payload)
    assert ok is False and errs

    fstr_bomb = (
        "class Bomb:\n"
        "    def tick(self, api):\n"
        "        return f'{1:999999999}'\n"
    )
    ok2, _ = SafeModuleValidator.validate(fstr_bomb)
    assert ok2 is False

    fstr_dyn = (
        "class Dyn:\n"
        "    def tick(self, api):\n"
        "        w = '100'\n"
        "        return f'{1:{w}}'\n"
    )
    ok3, _ = SafeModuleValidator.validate(fstr_dyn)
    assert ok3 is False

    pow_chain = (
        "class Pow:\n"
        "    def tick(self, api):\n"
        "        return 2 ** 3 ** 4\n"
    )
    ok4, _ = SafeModuleValidator.validate(pow_chain)
    assert ok4 is False

    grow_loop = (
        "class Grow:\n"
        "    def tick(self, api):\n"
        "        x = 'a'\n"
        "        for _ in range(10):\n"
        "            x += x\n"
        "        return x\n"
    )
    ok5, _ = SafeModuleValidator.validate(grow_loop)
    assert ok5 is False

    rec_code = (
        "class LearnedModule:\n"
        "    def dive(self, n):\n"
        "        if n <= 0:\n"
        "            return 0\n"
        "        return self.dive(n - 1)\n"
        "    def on_tick(self, api):\n"
        "        return self.dive(500)\n"
    )
    forge = SelfModuleForge(tmp_path / "mods", index_path=tmp_path / "idx.json")
    res = forge.forge_from_code(slug="rec_test", title="RecTest", description="test", code=rec_code)
    assert res.get("ok") is False or isinstance(
        forge.tick_active_modules(lambda st: PetSandboxAPI(state_store=st, emotion="curioso")), list
    )


def test_secret_store_refuses_silent_plaintext_and_ai_url_hardening(monkeypatch):
    import sys
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(SecretProtectionError):
        protect_secret("my-secret-value")

    with pytest.raises(ValueError):
        ai_chat._validate_http_url("http://user:pass@127.0.0.1:11434", has_api_key=False)
    with pytest.raises(ValueError):
        ai_chat._validate_http_url("http://169.254.169.254/latest/meta-data", has_api_key=False)
    with pytest.raises(ValueError):
        ai_chat._validate_http_url("http://example.com/v1", has_api_key=True)
    assert ai_chat._validate_http_url("https://example.com/v1", has_api_key=True) == "https://example.com/v1"
    assert ai_chat._validate_http_url("http://127.0.0.1:11434", has_api_key=True) == "http://127.0.0.1:11434"


def test_audit_catches_voice_training_and_synthetic_token(tmp_path, monkeypatch):
    mod = _load_audit_module()
    fake_tok = "sk-" + "proj-" + ("a" * 24)
    (tmp_path / "leak.txt").write_text(f"token={fake_tok}\n", encoding="utf-8")
    vdir = tmp_path / "Treinamento de Voz"
    vdir.mkdir()
    (vdir / "sample.ogg").write_bytes(b"OggS")
    monkeypatch.setattr(mod, "_git_files", lambda _repo: ["Treinamento de Voz/sample.ogg", "leak.txt"])
    issues = mod.audit_repository(tmp_path, check_comments=False)
    assert any("Treinamento de Voz" in i for i in issues)
    assert any("leak.txt" in i for i in issues)


def test_persistence_plus_flush_merges_pending_paths(tmp_path):
    p_a = tmp_path / "a.json"
    p_b = tmp_path / "b.json"
    gate = threading.Event()
    started = threading.Event()

    app = types.SimpleNamespace(wiping=False)
    ex = ThreadPoolExecutor(max_workers=1)
    try:
        svc = PersistenceService.__new__(PersistenceService)
        svc.app = app
        svc.executor = ex
        svc._plus_lock = threading.Lock()
        svc._plus_pending_tasks = [(p_a, {"v": 1}, None, False, None)]
        svc._plus_inflight = True
        svc._collect_plus_tasks = lambda: [(p_b, {"v": 2}, None, False, None)]
        svc._schedule_plus_flush()
        paths = {str(item[0]) for item in svc._plus_pending_tasks}
        assert str(p_a) in paths and str(p_b) in paths
        svc._plus_inflight = False
        svc._collect_plus_tasks = lambda: [(p_a, {"v": 3}, None, False, None)]
        svc._schedule_plus_flush()
    finally:
        ex.shutdown(wait=True)
    assert started.is_set() is False and gate.is_set() is False
    assert json.loads(p_a.read_text(encoding="utf-8"))["v"] == 3
    assert json.loads(p_b.read_text(encoding="utf-8"))["v"] == 2


def test_volume_guard_reentrancy_and_non_default_guard():
    state = {"vol": 0.50, "sets": []}

    def _get(_dev):
        return state["vol"]

    def _set(val, _dev):
        state["vol"] = float(val)
        state["sets"].append(round(float(val), 4))
        return True

    vg = VolumeGuard(get_vol_fn=_get, set_vol_fn=_set, max_hold_s=5.0)
    with vg.guarded("shout", wasapi_device_id="", is_default_output=False) as rec:
        assert rec["changed"] is False
        assert rec["reason"] == "unknown_non_default_endpoint"
    assert state["sets"] == []

    with vg.guarded("whisper", wasapi_device_id="dev1", is_default_output=True) as outer:
        assert outer["changed"] is True
        with vg.guarded("shout", wasapi_device_id="dev1", is_default_output=True) as inner:
            assert inner.get("nested") is True
    assert abs(state["vol"] - 0.50) < 0.001


def test_central_monitor_bridge_sqlite_manifest_and_health(tmp_path):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    free_port = int(sock.getsockname()[1])
    sock.close()

    br = CentralMonitorBridge(
        logs_root=tmp_path / "logs",
        app_name="pawmind-test",
        version="1.7.0",
        environment="homologacao",
        health_port=free_port,
    )
    try:
        br.record_log("WARNING", "unit", "teste de alerta", "[unit] alerta")
        with urllib.request.urlopen(f"http://127.0.0.1:{free_port}/health", timeout=3.0) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
        assert payload["status"] == "ok"
        assert payload["app_name"] == "pawmind-test"
        assert payload["version"] == "1.7.0"
        mf = json.loads(br.manifest_path.read_text(encoding="utf-8"))
        assert mf["port"] == free_port
        assert mf["schema_version"] == "2.0"
    finally:
        br.stop()

    con = sqlite3.connect(str(br.logs_db_path))
    cols = [r[1] for r in con.execute("PRAGMA table_info(logs)").fetchall()]
    rows = con.execute("SELECT level, source, message FROM logs").fetchall()
    con.close()
    assert cols == ["id", "timestamp", "level", "source", "message", "raw_line"]
    assert rows == [("WARNING", "unit", "teste de alerta")]
