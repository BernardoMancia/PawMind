import datetime
import os
import threading
from pathlib import Path

MAX_BYTES = 1_000_000
_TRIM_EVERY = 50
_file = None
_sink = None
_dir_ready = False
_write_count = 0
_LOCK = threading.Lock()


def setup(path):
    global _file, _dir_ready, _write_count
    with _LOCK:
        _file = Path(path)
        _dir_ready = False
        _write_count = 0


def set_sink(sink_fn):
    global _sink
    with _LOCK:
        _sink = sink_fn


def desligar_arquivo():
    global _file, _dir_ready
    with _LOCK:
        _file = None
        _dir_ready = False


def _trim():
    try:
        if _file is not None and _file.exists() and _file.stat().st_size > MAX_BYTES:
            lines = _file.read_text(encoding="utf-8", errors="replace").splitlines()
            kept = "\n".join(lines[len(lines) // 2:]) + "\n"
            tmp = _file.with_suffix(_file.suffix + ".tmp")
            with open(tmp, "w", encoding="utf-8", newline="\n") as tf:
                tf.write(kept)
            os.replace(tmp, _file)
    except OSError:
        pass


def _infer_level_source(text: str) -> tuple[str, str]:
    low = text.lower()
    level = "INFO"
    if "erro-nao-tratado" in low or "traceback" in low or "critical" in low:
        level = "ERROR"
    elif "erro" in low or "falh" in low or "exception" in low:
        level = "ERROR"
    elif "aviso" in low or "warn" in low or "recusado" in low:
        level = "WARN"
    source = "pawmind"
    if text.startswith("[") and "]" in text[:36]:
        tag = text[1 : text.index("]")].strip()
        if tag:
            source = tag
    return level, source


def log(*parts):
    global _dir_ready, _write_count
    text = " ".join(str(p) for p in parts)
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"))
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    raw_line = f"{stamp} {text}"
    with _LOCK:
        target = _file
        sink = _sink
        if target is not None:
            try:
                if not _dir_ready:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    _dir_ready = True
                with open(target, "a", encoding="utf-8", newline="\n") as f:
                    f.write(raw_line + "\n")
                _write_count += 1
                if (_write_count % _TRIM_EVERY) == 0:
                    _trim()
            except OSError:
                pass
    if callable(sink):
        try:
            lvl, src = _infer_level_source(text)
            sink(lvl, src, text, raw_line)
        except Exception:
            pass
