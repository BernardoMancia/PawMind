from __future__ import annotations

import atexit
import base64
import ctypes
from ctypes import Structure, byref, c_int, c_size_t, c_uint32, c_uint64, c_void_p, sizeof
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
import weakref

import numpy as np


def _v_log(msg: str):
    try:
        from ..log import log as _log
        _log(f"[voz-neural] {msg}")
    except Exception:
        pass


_REG_CACHE_LOCK = threading.Lock()
_REG_CACHE: tuple[str, float, dict] = ("", 0.0, {})
_INFO_CACHE: dict[str, dict | None] = {}
_JOB_HANDLE = None
_JOB_LOCK = threading.Lock()
_ALLOWED_PY_NAMES = frozenset({"python.exe", "pythonw.exe", "python", "python3", "python3.11", "python3.12"})


class _IO_COUNTERS(Structure):
    _fields_ = [
        ("ReadOperationCount", c_uint64),
        ("WriteOperationCount", c_uint64),
        ("OtherOperationCount", c_uint64),
        ("ReadTransferCount", c_uint64),
        ("WriteTransferCount", c_uint64),
        ("OtherTransferCount", c_uint64),
    ]


class _JOBOBJECT_BASIC_LIMIT_INFORMATION(Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", c_uint64),
        ("PerJobUserTimeLimit", c_uint64),
        ("LimitFlags", c_uint32),
        ("MinimumWorkingSetSize", c_size_t),
        ("MaximumWorkingSetSize", c_size_t),
        ("ActiveProcessLimit", c_uint32),
        ("Affinity", c_size_t),
        ("PriorityClass", c_uint32),
        ("SchedulingClass", c_uint32),
    ]


class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(Structure):
    _fields_ = [
        ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", c_size_t),
        ("JobMemoryLimit", c_size_t),
        ("PeakProcessMemoryUsed", c_size_t),
        ("PeakJobMemoryUsed", c_size_t),
    ]


def _attach_kill_on_close_job(pid: int):
    global _JOB_HANDLE
    if sys.platform != "win32" or pid <= 0:
        return
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateJobObjectW.argtypes = [c_void_p, c_void_p]
        k32.CreateJobObjectW.restype = c_void_p
        k32.SetInformationJobObject.argtypes = [c_void_p, c_int, c_void_p, c_uint32]
        k32.SetInformationJobObject.restype = c_int
        k32.OpenProcess.argtypes = [c_uint32, c_int, c_uint32]
        k32.OpenProcess.restype = c_void_p
        k32.AssignProcessToJobObject.argtypes = [c_void_p, c_void_p]
        k32.AssignProcessToJobObject.restype = c_int
        k32.CloseHandle.argtypes = [c_void_p]
        k32.CloseHandle.restype = c_int
        with _JOB_LOCK:
            if not _JOB_HANDLE:
                jh = k32.CreateJobObjectW(None, None)
                if not jh:
                    return
                info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
                info.BasicLimitInformation.LimitFlags = 0x2000
                k32.SetInformationJobObject(jh, 9, byref(info), sizeof(info))
                _JOB_HANDLE = jh
            job = _JOB_HANDLE
        ph = k32.OpenProcess(0x0100 | 0x0001, 0, int(pid))
        if ph:
            try:
                k32.AssignProcessToJobObject(job, ph)
            finally:
                k32.CloseHandle(ph)
    except Exception:
        pass


def _data_base_dir() -> Path:
    override = os.environ.get("PAWMIND_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
    return (Path(local) / "PawMind") if local else (Path.home() / ".pawmind")


def default_neural_registry_path() -> Path:
    return _data_base_dir() / "voices" / "neural" / "registry.json"


def _worker_stderr_log_path() -> Path:
    return _data_base_dir() / "memory" / "logs" / "voice_worker.log"


def _is_allowed_python_exe(py_exe: Path) -> bool:
    if not py_exe.is_file():
        return False
    return py_exe.name.lower() in _ALLOWED_PY_NAMES


def load_neural_registry(ttl_s: float = 10.0) -> dict:
    reg_path = default_neural_registry_path()
    key = str(reg_path)
    now = time.monotonic()
    with _REG_CACHE_LOCK:
        c_key, ts, cached = _REG_CACHE
        if c_key == key and (now - ts) < ttl_s:
            return cached
    data: dict = {}
    if reg_path.is_file():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data = raw
        except Exception:
            data = {}
    with _REG_CACHE_LOCK:
        globals()["_REG_CACHE"] = (key, now, data)
        _INFO_CACHE.clear()
    return data


def invalidate_neural_registry_cache():
    with _REG_CACHE_LOCK:
        globals()["_REG_CACHE"] = ("", 0.0, {})
        _INFO_CACHE.clear()


def trained_voice_info(pet_id: str) -> dict | None:
    pid = str(pet_id or "").strip().lower()
    if not pid:
        return None
    reg = load_neural_registry()
    with _REG_CACHE_LOCK:
        if pid in _INFO_CACHE:
            cached = _INFO_CACHE[pid]
            return dict(cached) if cached is not None else None
    result: dict | None = None
    py_exe = Path(str(reg.get("python_exe", "")))
    if _is_allowed_python_exe(py_exe):
        voices = reg.get("voices")
        if isinstance(voices, dict):
            entry = voices.get(pid)
            if isinstance(entry, dict):
                ckpt = Path(str(entry.get("checkpoint", "")))
                vocab = Path(str(entry.get("vocab", "")))
                manifest = Path(str(entry.get("manifest", "")))
                if ckpt.is_file() and vocab.is_file() and manifest.is_file():
                    result = dict(entry)
    with _REG_CACHE_LOCK:
        _INFO_CACHE[pid] = dict(result) if result is not None else None
    return result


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


def _close_stream_quiet(stream):
    if stream is None:
        return
    try:
        stream.close()
    except Exception:
        pass


def _terminate_proc(proc: subprocess.Popen | None, stderr_fp=None):
    if proc is not None:
        try:
            if proc.poll() is None:
                if proc.stdin is not None:
                    try:
                        proc.stdin.write(json.dumps({"cmd": "shutdown"}) + "\n")
                        proc.stdin.flush()
                    except Exception:
                        pass
                try:
                    proc.wait(timeout=1.5)
                except Exception:
                    proc.kill()
                    try:
                        proc.wait(timeout=2.0)
                    except Exception:
                        pass
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=2.0)
            except Exception:
                pass
        _close_stream_quiet(proc.stdin)
        _close_stream_quiet(proc.stdout)
    _close_stream_quiet(stderr_fp)


class _LineReader:
    def __init__(self, stream):
        self._stream = stream
        self._q: queue.Queue[str | None] = queue.Queue()
        self._closed = False
        self._thread = threading.Thread(target=self._loop, name="PawMindNeuralVoiceReader", daemon=True)
        self._thread.start()

    def _loop(self):
        try:
            while not self._closed:
                line = self._stream.readline()
                if not line:
                    break
                self._q.put(line)
        except Exception:
            pass
        finally:
            self._q.put(None)

    def readline(self, timeout_s: float) -> str:
        try:
            item = self._q.get(timeout=max(0.5, float(timeout_s)))
            return "" if item is None else item
        except queue.Empty:
            raise TimeoutError(f"worker_timeout:{timeout_s:.1f}s")

    def close(self):
        self._closed = True
        try:
            self._q.put_nowait(None)
        except Exception:
            pass


def _atexit_stop_client(ref: weakref.ReferenceType):
    cli = ref()
    if cli is not None:
        try:
            cli.stop()
        except Exception:
            pass


class NeuralVoiceClient:
    def __init__(
        self,
        *,
        idle_timeout_s: float = 1800.0,
        ready_timeout_s: float = 30.0,
        warmup_timeout_s: float = 600.0,
        synth_timeout_s: float = 180.0,
    ):
        self._lock = threading.Lock()
        self._proc_lock = threading.Lock()
        self._warm_lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._reader: _LineReader | None = None
        self._stderr_fp = None
        self._idle_timeout_s = max(30.0, float(idle_timeout_s))
        self._ready_timeout_s = max(3.0, float(ready_timeout_s))
        self._warmup_timeout_s = max(10.0, float(warmup_timeout_s))
        self._synth_timeout_s = max(5.0, float(synth_timeout_s))
        self._last_used = 0.0
        self._idle_timer: threading.Timer | None = None
        self._warming = False
        self._warming_pet = ""
        self._ready_pet = ""
        self._last_error = ""
        atexit.register(_atexit_stop_client, weakref.ref(self))

    @property
    def is_warming(self) -> bool:
        with self._warm_lock:
            return bool(self._warming)

    def is_warm(self, pet_id: str) -> bool:
        pid = str(pet_id or "").strip().lower()
        with self._proc_lock:
            proc = self._proc
            ready = self._ready_pet
        return bool(pid and ready == pid and proc is not None and proc.poll() is None)

    def _open_stderr_log(self):
        try:
            lp = _worker_stderr_log_path()
            lp.parent.mkdir(parents=True, exist_ok=True)
            if lp.is_file() and lp.stat().st_size > 512_000:
                lp.unlink()
            return open(lp, "ab")
        except Exception:
            return None

    def _detach_proc(self) -> tuple[subprocess.Popen | None, _LineReader | None, object]:
        with self._proc_lock:
            timer = self._idle_timer
            self._idle_timer = None
            proc = self._proc
            reader = self._reader
            sfp = self._stderr_fp
            self._proc = None
            self._reader = None
            self._stderr_fp = None
            self._ready_pet = ""
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass
        if reader is not None:
            reader.close()
        return proc, reader, sfp

    def _stop_proc_now(self):
        proc, _reader, sfp = self._detach_proc()
        _terminate_proc(proc, sfp)

    def _ensure_proc(self) -> tuple[subprocess.Popen, _LineReader] | tuple[None, None]:
        with self._proc_lock:
            if self._proc is not None and self._proc.poll() is None and self._reader is not None:
                return self._proc, self._reader
        self._stop_proc_now()
        reg = load_neural_registry(ttl_s=2.0)
        py_exe = Path(str(reg.get("python_exe", "")))
        worker_script = _resolve_worker_script()
        if not _is_allowed_python_exe(py_exe) or worker_script is None:
            self._last_error = "invalid_worker_runtime"
            return None, None
        sync_worker_script_to_appdata()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        hf_cache = str(reg.get("hf_cache", "")).strip()
        if hf_cache:
            env["HF_HOME"] = hf_cache
        stderr_fp = self._open_stderr_log()
        try:
            proc = subprocess.Popen(
                [str(py_exe), "-u", str(worker_script), "--registry", str(default_neural_registry_path())],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=stderr_fp if stderr_fp is not None else subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
                env=env,
            )
        except Exception as exc:
            self._last_error = str(exc)
            _close_stream_quiet(stderr_fp)
            return None, None
        _attach_kill_on_close_job(proc.pid)
        reader = _LineReader(proc.stdout)
        with self._proc_lock:
            self._proc = proc
            self._reader = reader
            self._stderr_fp = stderr_fp
        try:
            ready_line = reader.readline(self._ready_timeout_s)
            ready_obj = json.loads(ready_line) if ready_line else {}
        except Exception as exc:
            self._last_error = f"ready_failed:{exc}"
            self._stop_proc_now()
            return None, None
        if ready_obj.get("event") != "ready":
            self._last_error = "worker_missing_ready"
            self._stop_proc_now()
            return None, None
        return proc, reader

    def _schedule_idle_stop(self):
        with self._proc_lock:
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
        if (time.monotonic() - self._last_used) >= self._idle_timeout_s:
            self._stop_proc_now()

    def stop(self):
        self._stop_proc_now()
        with self._warm_lock:
            self._warming = False
            self._warming_pet = ""

    def warmup(self, pet_id: str) -> bool:
        pid = str(pet_id or "").strip().lower()
        if not has_trained_voice(pid):
            return False
        with self._lock:
            if self.is_warm(pid):
                return True
            t0 = time.monotonic()
            proc, reader = self._ensure_proc()
            if proc is None or reader is None or proc.stdin is None:
                self._last_error = self._last_error or "worker_spawn_failed"
                _v_log(f"falha ao iniciar worker neural para {pid}: {self._last_error}")
                return False
            try:
                proc.stdin.write(json.dumps({"cmd": "warmup", "pet_id": pid}) + "\n")
                proc.stdin.flush()
                raw = reader.readline(self._warmup_timeout_s)
                resp = json.loads(raw) if raw else {}
            except Exception as exc:
                self._last_error = str(exc)
                _v_log(f"erro no warmup de {pid}: {exc}")
                self._stop_proc_now()
                return False
            self._last_used = time.monotonic()
            self._schedule_idle_stop()
            ok = bool(resp.get("ok"))
            if ok:
                with self._proc_lock:
                    if self._proc is proc:
                        self._ready_pet = pid
                self._last_error = ""
                dt = round(time.monotonic() - t0, 1)
                _v_log(f"voz treinada de {pid} pronta em {resp.get('device', 'gpu')} ({dt}s)")
            else:
                self._last_error = str(resp.get("error", "warmup_failed"))
                _v_log(f"warmup de {pid} recusado: {self._last_error}")
            return ok

    def warmup_async(self, pet_id: str):
        pid = str(pet_id or "").strip().lower()
        if not has_trained_voice(pid) or self.is_warm(pid):
            return
        with self._warm_lock:
            if self._warming and self._warming_pet == pid:
                return
            self._warming = True
            self._warming_pet = pid

        def _bg():
            try:
                self.warmup(pid)
            finally:
                with self._warm_lock:
                    if self._warming_pet == pid:
                        self._warming = False
                        self._warming_pet = ""

        threading.Thread(target=_bg, name="PawMindNeuralVoiceWarmup", daemon=True).start()

    def synthesize(
        self,
        pet_id: str,
        text: str,
        *,
        emotion: str = "observando",
        delivery: str = "normal",
        wait_if_warming: bool = False,
    ) -> tuple[np.ndarray, int] | None:
        pid = str(pet_id or "").strip().lower()
        if not has_trained_voice(pid):
            return None
        if not wait_if_warming and not self.is_warm(pid):
            self.warmup_async(pid)
            return None
        with self._lock:
            proc, reader = self._ensure_proc()
            if proc is None or reader is None or proc.stdin is None:
                return None
            payload = {
                "cmd": "synthesize",
                "pet_id": pid,
                "text": str(text),
                "emotion": str(emotion or "observando"),
                "delivery": str(delivery or "normal"),
            }
            timeout_s = self._synth_timeout_s if self.is_warm(pid) else (self._warmup_timeout_s + self._synth_timeout_s)
            try:
                proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                raw = reader.readline(timeout_s)
            except Exception as exc:
                self._last_error = str(exc)
                _v_log(f"erro na sintese neural de {pid}: {exc}")
                self._stop_proc_now()
                return None
            if not raw:
                self._last_error = "worker_eof"
                self._stop_proc_now()
                return None
            try:
                resp = json.loads(raw)
            except Exception as exc:
                self._last_error = str(exc)
                self._stop_proc_now()
                return None
            self._last_used = time.monotonic()
            self._schedule_idle_stop()
            if not resp.get("ok"):
                self._last_error = str(resp.get("error", "synth_failed"))
                _v_log(f"sintese neural falhou para {pid}: {self._last_error}")
                return None
            with self._proc_lock:
                if self._proc is proc:
                    self._ready_pet = pid
            self._last_error = ""
            b64 = resp.get("pcm_b64")
            sr = int(resp.get("sr", 24000))
            if not b64 or sr < 8000:
                return None
            try:
                raw_bytes = base64.b64decode(b64, validate=False)
                aligned = len(raw_bytes) - (len(raw_bytes) % 2)
                if aligned <= 0:
                    return None
                pcm = np.frombuffer(raw_bytes[:aligned], dtype="<i2").astype(np.int16, copy=True)
            except Exception as exc:
                self._last_error = f"bad_pcm:{exc}"
                return None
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
    wait_if_warming: bool = False,
) -> tuple[np.ndarray, int] | None:
    return _GLOBAL_NEURAL_CLIENT.synthesize(
        pet_id=pet_id,
        text=text,
        emotion=emotion,
        delivery=delivery,
        wait_if_warming=wait_if_warming,
    )


def neural_voice_runtime_state(pet_id: str) -> dict:
    pid = str(pet_id or "").strip().lower()
    return {
        "warm": _GLOBAL_NEURAL_CLIENT.is_warm(pid),
        "warming": _GLOBAL_NEURAL_CLIENT.is_warming,
        "last_error": _GLOBAL_NEURAL_CLIENT._last_error,
    }


def stop_neural_voice_worker():
    _GLOBAL_NEURAL_CLIENT.stop()


def warmup_neural_voice_async(pet_id: str):
    _GLOBAL_NEURAL_CLIENT.warmup_async(pet_id)
