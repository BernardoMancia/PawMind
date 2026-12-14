from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

import numpy as np


_REG_CACHE_LOCK = threading.Lock()
_REG_CACHE: tuple[float, dict] = (0.0, {})


def default_neural_registry_path() -> Path:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(local) / "PawMind" / "voices" / "neural" / "registry.json"


def load_neural_registry(ttl_s: float = 10.0) -> dict:
    now = time.monotonic()
    with _REG_CACHE_LOCK:
        ts, cached = _REG_CACHE
        if (now - ts) < ttl_s:
            return cached
    reg_path = default_neural_registry_path()
    data: dict = {}
    if reg_path.is_file():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data = raw
        except Exception:
            data = {}
    with _REG_CACHE_LOCK:
        globals()["_REG_CACHE"] = (now, data)
    return data


def invalidate_neural_registry_cache():
    with _REG_CACHE_LOCK:
        globals()["_REG_CACHE"] = (0.0, {})


def trained_voice_info(pet_id: str) -> dict | None:
    pid = str(pet_id or "").strip().lower()
    if not pid:
        return None
    reg = load_neural_registry()
    py_exe = Path(str(reg.get("python_exe", "")))
    if not py_exe.is_file():
        return None
    voices = reg.get("voices")
    if not isinstance(voices, dict):
        return None
    entry = voices.get(pid)
    if not isinstance(entry, dict):
        return None
    ckpt = Path(str(entry.get("checkpoint", "")))
    vocab = Path(str(entry.get("vocab", "")))
    manifest = Path(str(entry.get("manifest", "")))
    if not (ckpt.is_file() and vocab.is_file() and manifest.is_file()):
        return None
    return dict(entry)


def has_trained_voice(pet_id: str) -> bool:
    return trained_voice_info(pet_id) is not None


def _resolve_worker_script() -> Path | None:
    src = Path(__file__).resolve().parent / "voice_neural_worker.py"
    if src.is_file():
        return src
    fallback = default_neural_registry_path().parent / "voice_neural_worker.py"
    if fallback.is_file():
        return fallback
    return None


def sync_worker_script_to_appdata():
    src = Path(__file__).resolve().parent / "voice_neural_worker.py"
    if not src.is_file():
        return
    dst = default_neural_registry_path().parent / "voice_neural_worker.py"
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    except Exception:
        pass


class NeuralVoiceClient:
    def __init__(self, *, idle_timeout_s: float = 600.0):
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._idle_timeout_s = max(30.0, float(idle_timeout_s))
        self._last_used = 0.0
        self._idle_timer: threading.Timer | None = None
        self._warming = False

    def _ensure_proc(self) -> subprocess.Popen | None:
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        reg = load_neural_registry(ttl_s=2.0)
        py_exe = Path(str(reg.get("python_exe", "")))
        worker_script = _resolve_worker_script()
        if not py_exe.is_file() or worker_script is None:
            return None
        sync_worker_script_to_appdata()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        hf_cache = str(reg.get("hf_cache", "")).strip()
        if hf_cache:
            env["HF_HOME"] = hf_cache
        try:
            proc = subprocess.Popen(
                [str(py_exe), "-u", str(worker_script), "--registry", str(default_neural_registry_path())],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
                env=env,
            )
        except Exception:
            return None
        ready_line = proc.stdout.readline() if proc.stdout is not None else ""
        try:
            ready_obj = json.loads(ready_line) if ready_line else {}
        except Exception:
            ready_obj = {}
        if ready_obj.get("event") != "ready":
            try:
                proc.kill()
            except Exception:
                pass
            return None
        self._proc = proc
        return proc

    def _schedule_idle_stop(self):
        if self._idle_timer is not None:
            try:
                self._idle_timer.cancel()
            except Exception:
                pass
        t = threading.Timer(self._idle_timeout_s, self._idle_check)
        t.daemon = True
        t.start()
        self._idle_timer = t

    def _idle_check(self):
        with self._lock:
            if self._proc is not None and (time.monotonic() - self._last_used) >= self._idle_timeout_s:
                self._stop_locked()

    def _stop_locked(self):
        if self._idle_timer is not None:
            try:
                self._idle_timer.cancel()
            except Exception:
                pass
            self._idle_timer = None
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.poll() is None and proc.stdin is not None:
                proc.stdin.write(json.dumps({"cmd": "shutdown"}) + "\n")
                proc.stdin.flush()
                proc.wait(timeout=3.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def stop(self):
        with self._lock:
            self._stop_locked()

    def warmup(self, pet_id: str) -> bool:
        if not has_trained_voice(pet_id):
            return False
        with self._lock:
            proc = self._ensure_proc()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return False
            try:
                proc.stdin.write(json.dumps({"cmd": "warmup", "pet_id": str(pet_id).strip().lower()}) + "\n")
                proc.stdin.flush()
                raw = proc.stdout.readline()
                resp = json.loads(raw) if raw else {}
            except Exception:
                self._stop_locked()
                return False
            self._last_used = time.monotonic()
            self._schedule_idle_stop()
            return bool(resp.get("ok"))

    def warmup_async(self, pet_id: str):
        if not has_trained_voice(pet_id) or self._warming:
            return
        self._warming = True

        def _bg():
            try:
                self.warmup(pet_id)
            finally:
                self._warming = False

        threading.Thread(target=_bg, name="PawMindNeuralVoiceWarmup", daemon=True).start()

    def synthesize(
        self,
        pet_id: str,
        text: str,
        *,
        emotion: str = "observando",
        delivery: str = "normal",
    ) -> tuple[np.ndarray, int] | None:
        if not has_trained_voice(pet_id):
            return None
        with self._lock:
            proc = self._ensure_proc()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None
            payload = {
                "cmd": "synthesize",
                "pet_id": str(pet_id).strip().lower(),
                "text": str(text),
                "emotion": str(emotion or "observando"),
                "delivery": str(delivery or "normal"),
            }
            try:
                proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                raw = proc.stdout.readline()
            except Exception:
                self._stop_locked()
                return None
            if not raw:
                self._stop_locked()
                return None
            try:
                resp = json.loads(raw)
            except Exception:
                self._stop_locked()
                return None
            self._last_used = time.monotonic()
            self._schedule_idle_stop()
            if not resp.get("ok"):
                return None
            b64 = resp.get("pcm_b64")
            sr = int(resp.get("sr", 24000))
            if not b64:
                return None
            pcm = np.frombuffer(base64.b64decode(b64), dtype=np.int16).copy()
            if pcm.size == 0:
                return None
            return pcm, sr


_GLOBAL_NEURAL_CLIENT = NeuralVoiceClient()


def synthesize_neural_character_pcm(
    text: str,
    *,
    pet_id: str,
    emotion: str = "observando",
    delivery: str = "normal",
) -> tuple[np.ndarray, int] | None:
    return _GLOBAL_NEURAL_CLIENT.synthesize(
        pet_id=pet_id,
        text=text,
        emotion=emotion,
        delivery=delivery,
    )


def stop_neural_voice_worker():
    _GLOBAL_NEURAL_CLIENT.stop()


def warmup_neural_voice_async(pet_id: str):
    _GLOBAL_NEURAL_CLIENT.warmup_async(pet_id)
