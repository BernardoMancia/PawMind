from __future__ import annotations

import ctypes
import os
from pathlib import Path
import subprocess
import sys
import threading
import time


def default_runtime_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(local) / "PawMind" / "cuda_runtime"


_DLL_DIRS_LOCK = threading.Lock()
_ADDED_DLL_DIRS: set[str] = set()
_DLL_HANDLES: list[object] = []


def attach_runtime_paths(runtime_dir: Path | None = None) -> list[str]:
    added: list[str] = []
    candidates: list[Path] = []
    if runtime_dir is not None:
        candidates.append(Path(runtime_dir))
    candidates.append(default_runtime_dir())
    candidates.append(default_runtime_dir() / "site-packages")
    with _DLL_DIRS_LOCK:
        for base in candidates:
            if not base.is_dir():
                continue
            s = str(base)
            if s not in sys.path:
                sys.path.insert(0, s)
                added.append(s)
            if not hasattr(os, "add_dll_directory"):
                continue
            for sub in (
                base / "nvidia",
                base / "cupy_backends",
                base / "torch" / "lib",
                base / "ctranslate2",
            ):
                if not sub.is_dir():
                    continue
                sub_key = str(sub.resolve())
                if sub_key in _ADDED_DLL_DIRS:
                    continue
                dirs_to_add = [sub] + [p for p in sub.rglob("bin") if p.is_dir()] + [p for p in sub.rglob("lib") if p.is_dir()]
                for dll_dir in dirs_to_add:
                    dk = str(dll_dir.resolve())
                    if dk in _ADDED_DLL_DIRS:
                        continue
                    try:
                        h = os.add_dll_directory(dk)
                        _ADDED_DLL_DIRS.add(dk)
                        _DLL_HANDLES.append(h)
                    except Exception:
                        pass
                _ADDED_DLL_DIRS.add(sub_key)
    return added


class _NvmlMemory(ctypes.Structure):
    _fields_ = [
        ("total", ctypes.c_ulonglong),
        ("free", ctypes.c_ulonglong),
        ("used", ctypes.c_ulonglong),
    ]


class _NvmlUtilization(ctypes.Structure):
    _fields_ = [
        ("gpu", ctypes.c_uint),
        ("memory", ctypes.c_uint),
    ]


_NVML_LOCK = threading.Lock()
_NVML_LIB = None
_NVML_INITED = False
_NVML_PROBED = False
_SMI_CACHE_LOCK = threading.Lock()
_SMI_CACHE_TS = 0.0
_SMI_CACHE_VAL: dict | None = None


def _get_nvml():
    global _NVML_LIB, _NVML_INITED, _NVML_PROBED
    with _NVML_LOCK:
        if _NVML_PROBED:
            return _NVML_LIB if _NVML_INITED else None
        _NVML_PROBED = True
        if os.name != "nt":
            return None
        search = [
            Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvml.dll",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "NVIDIA Corporation" / "NVSMI" / "nvml.dll",
        ]
        lib = None
        for p in search:
            if p.is_file():
                try:
                    lib = ctypes.WinDLL(str(p))
                    break
                except Exception:
                    lib = None
        if lib is None:
            try:
                lib = ctypes.WinDLL("nvml.dll")
            except Exception:
                lib = None
        _NVML_LIB = lib
        if lib is None:
            return None
        try:
            lib.nvmlInit_v2.argtypes = []
            lib.nvmlInit_v2.restype = ctypes.c_int
            lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
            lib.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
            lib.nvmlDeviceGetName.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
            lib.nvmlDeviceGetName.restype = ctypes.c_int
            lib.nvmlDeviceGetMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_NvmlMemory)]
            lib.nvmlDeviceGetMemoryInfo.restype = ctypes.c_int
            lib.nvmlDeviceGetUtilizationRates.argtypes = [ctypes.c_void_p, ctypes.POINTER(_NvmlUtilization)]
            lib.nvmlDeviceGetUtilizationRates.restype = ctypes.c_int
            rc = lib.nvmlInit_v2()
            _NVML_INITED = rc == 0
        except Exception:
            _NVML_INITED = False
        return lib if _NVML_INITED else None


def query_gpu_telemetry() -> dict:
    base = {
        "available": False,
        "name": "",
        "total_mb": 0.0,
        "used_mb": 0.0,
        "free_mb": 0.0,
        "gpu_util_pct": 0.0,
        "mem_util_pct": 0.0,
        "source": "none",
    }
    nvml = _get_nvml()
    if nvml is not None:
        try:
            handle = ctypes.c_void_p()
            if nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)) == 0:
                name_buf = ctypes.create_string_buffer(96)
                rc_n = nvml.nvmlDeviceGetName(handle, name_buf, 96)
                mem = _NvmlMemory()
                rc_m = nvml.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(mem))
                if rc_m == 0 and mem.total > 0:
                    util = _NvmlUtilization()
                    rc_u = nvml.nvmlDeviceGetUtilizationRates(handle, ctypes.byref(util))
                    mb = 1024.0 * 1024.0
                    return {
                        "available": True,
                        "name": name_buf.value.decode("utf-8", errors="replace").strip() if rc_n == 0 else "NVIDIA GPU",
                        "total_mb": round(mem.total / mb, 1),
                        "used_mb": round(mem.used / mb, 1),
                        "free_mb": round(mem.free / mb, 1),
                        "gpu_util_pct": float(util.gpu) if rc_u == 0 else 0.0,
                        "mem_util_pct": float(util.memory) if rc_u == 0 else 0.0,
                        "source": "nvml",
                    }
        except Exception:
            pass
    now_m = time.monotonic()
    with _SMI_CACHE_LOCK:
        if _SMI_CACHE_VAL is not None and (now_m - _SMI_CACHE_TS) < 15.0:
            return dict(_SMI_CACHE_VAL)
    result = base
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=2.5,
            creationflags=flags,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = [p.strip() for p in res.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 5:
                def _fnum(raw: str) -> float:
                    try:
                        v = float(raw)
                        return v if v == v and v >= 0.0 else 0.0
                    except Exception:
                        return 0.0
                tot = _fnum(parts[1])
                used = _fnum(parts[2])
                free = _fnum(parts[3])
                gutil = _fnum(parts[4])
                result = {
                    "available": True,
                    "name": parts[0],
                    "total_mb": tot,
                    "used_mb": used,
                    "free_mb": free,
                    "gpu_util_pct": gutil,
                    "mem_util_pct": round(used / max(1.0, tot) * 100.0, 1),
                    "source": "nvidia-smi",
                }
    except Exception:
        pass
    with _SMI_CACHE_LOCK:
        globals()["_SMI_CACHE_TS"] = now_m
        globals()["_SMI_CACHE_VAL"] = dict(result)
    return result


def probe_cuda_backend(runtime_dir: Path | None = None) -> dict:
    attach_runtime_paths(runtime_dir)
    gpu = query_gpu_telemetry()
    backend = "none"
    detail = "Pacote CUDA (NVRTC, CuPy ou PyTorch CUDA) não instalado; operando em CPU."
    try:
        from .cuda_driver import probe_native_cuda
        nat = probe_native_cuda(runtime_dir)
        if nat.get("ready"):
            backend = "nvrtc"
            detail = str(nat.get("detail") or "CUDA Nativo NVRTC pronto na GPU.")
    except Exception:
        pass
    if backend == "none":
        try:
            import cupy as cp
            if cp.cuda.runtime.getDeviceCount() > 0:
                backend = "cupy"
                detail = f"CuPy {getattr(cp, '__version__', '')} ativo na GPU."
        except Exception:
            pass
    if backend == "none":
        try:
            import torch
            if torch.cuda.is_available():
                backend = "torch"
                detail = f"PyTorch CUDA {getattr(torch, '__version__', '')} ativo na GPU."
        except Exception:
            pass
    return {
        **gpu,
        "cuda_ready": backend != "none" and bool(gpu.get("available")),
        "backend": backend,
        "detail": detail,
        "runtime_dir": str(runtime_dir or default_runtime_dir()),
    }
