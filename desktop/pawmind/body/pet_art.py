from __future__ import annotations

from collections import OrderedDict
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap

from ..paths import Paths

BUILTIN_ART_IDS = ("palacio", "lupy", "dokkie", "delphy", "luke")
STANDALONE_ART_FILES = {
    "palacio": "palacio-furry.png",
    "lupy": "lupy-furry.png",
    "dokkie": "dokkie-furry.png",
    "delphy": "delphy-furry.png",
    "luke": "luke-furry.png",
}
PRESERVE_ART_PALETTE = frozenset(BUILTIN_ART_IDS)
SIGNATURE_ACCESSORIES = {
    "palacio": {"colar_pizza"},
    "lupy": {"juba_neon", "fone_gamer"},
    "dokkie": {"coleira_goodboy"},
    "delphy": {"chapeu_chef"},
    "luke": {"chifres_dragao", "coleira_goodboy", "asas"},
}
BAKED_ACCESSORIES = {
    "palacio": {"colar_pizza"},
    "lupy": {"juba_neon", "fone_gamer"},
    "dokkie": {"coleira_goodboy"},
    "delphy": {"chapeu_chef"},
    "luke": {"chifres_dragao", "coleira_goodboy", "asas"},
}
EYE_OFFSETS = {
    "palacio": (0.72, 0.72, -16.0),
    "lupy": (0.70, 0.70, -12.0),
    "dokkie": (0.72, 0.72, -13.0),
    "delphy": (0.68, 0.68, 1.0),
    "luke": (0.72, 0.72, -14.0),
}

_SPRITE_EMOTION_MAP = {
    "feliz": ("happy", "idle"),
    "contente": ("happy", "idle"),
    "empolgado": ("happy", "idle"),
    "orgulhoso": ("happy", "idle"),
    "inspirado": ("happy", "idle"),
    "travesso": ("happy", "idle"),
    "apaixonado": ("love", "happy", "idle"),
    "dormindo": ("sleepy", "blink", "idle"),
    "entediado": ("sleepy", "idle"),
    "bravo": ("angry", "idle"),
    "sarcastico": ("angry", "idle"),
    "triste": ("sad", "idle"),
    "envergonhado": ("sad", "idle"),
    "assustado": ("surprised", "idle"),
    "dramatico": ("surprised", "idle"),
    "drama_morto": ("surprised", "blink", "idle"),
    "confuso": ("surprised", "idle"),
    "curioso": ("idle",),
    "observando": ("idle",),
}

_MISSING_PATHS: set[str] = set()
_MISSING_SPRITE_DIRS: set[str] = set()
_SPRITE_MISS_CACHE: set[tuple[str, str, bool, bool]] = set()
_MASK_CACHE: dict[tuple[str, str, int], np.ndarray] = {}
_PIXMAP_CACHE: OrderedDict[tuple[str, str, int], QPixmap] = OrderedDict()
_RIG_CACHE: OrderedDict[tuple[str, str], dict[str, QPixmap]] = OrderedDict()
_SPRITE_CACHE: OrderedDict[tuple[str, int], QPixmap] = OrderedDict()
_MAX_CACHE = 24


def clear_cache():
    _PIXMAP_CACHE.clear()
    _RIG_CACHE.clear()
    _SPRITE_CACHE.clear()
    _MASK_CACHE.clear()
    _MISSING_PATHS.clear()
    _MISSING_SPRITE_DIRS.clear()
    _SPRITE_MISS_CACHE.clear()


def cache_memory_bytes() -> int:
    total = 0
    for pm in _PIXMAP_CACHE.values():
        total += pm.width() * pm.height() * 4
    for parts in _RIG_CACHE.values():
        for pm in parts.values():
            total += pm.width() * pm.height() * 4
    for pm in _SPRITE_CACHE.values():
        total += pm.width() * pm.height() * 4
    return total


def resolve_art_id(pet_id: str | None, acessorios: tuple | dict | None = None) -> tuple[str, set[str]]:
    pid = str(pet_id or "").strip().lower()
    if pid in STANDALONE_ART_FILES:
        return pid, set(BAKED_ACCESSORIES.get(pid, set()))
    return "", set()


def eye_params_for_art(art_id: str) -> tuple[float, float, float]:
    return EYE_OFFSETS.get(str(art_id or "").lower(), (0.72, 0.72, -12.0))


def _load_source_image(path: Path) -> QImage | None:
    key = str(path)
    if key in _MISSING_PATHS:
        return None
    if not path.is_file():
        _MISSING_PATHS.add(key)
        return None
    img = QImage(key)
    if img.isNull():
        _MISSING_PATHS.add(key)
        return None
    return img.convertToFormat(QImage.Format_RGBA8888)


def _clean_isolated_alpha(rgba: np.ndarray):
    h, w, _ = rgba.shape
    mask = rgba[:, :, 3] >= 48
    if not mask.any():
        return
    ys_all, xs_all = np.nonzero(mask)
    y0, y1 = int(ys_all.min()), int(ys_all.max()) + 1
    x0, x1 = int(xs_all.min()), int(xs_all.max()) + 1
    sub = mask[y0:y1, x0:x1]
    sh, sw = sub.shape
    labels = np.zeros((sh, sw), dtype=np.int32)
    cur_label = 0
    parent: list[int] = [0]

    def _find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for r in range(sh):
        row = sub[r]
        if not row.any():
            continue
        prev_row = labels[r - 1] if r > 0 else None
        cur_row = labels[r]
        c = 0
        while c < sw:
            if not row[c]:
                c += 1
                continue
            start = c
            while c < sw and row[c]:
                c += 1
            above = prev_row[start:c] if prev_row is not None else None
            if above is not None:
                nz = above[above > 0]
                if nz.size > 0:
                    root = _find(int(nz[0]))
                    for val in np.unique(nz):
                        rv = _find(int(val))
                        if rv != root:
                            parent[rv] = root
                    cur_row[start:c] = root
                    continue
            cur_label += 1
            parent.append(cur_label)
            cur_row[start:c] = cur_label

    if cur_label == 0:
        return
    lut = np.zeros(cur_label + 1, dtype=np.int32)
    for i in range(1, cur_label + 1):
        lut[i] = _find(i)
    resolved = lut[labels]
    counts = np.bincount(resolved.ravel())
    if counts.size <= 1:
        return
    counts[0] = 0
    best_label = int(np.argmax(counts))
    best_count = int(counts[best_label])
    if best_count <= 0:
        return
    keep = np.zeros((h, w), dtype=np.bool_)
    keep[y0:y1, x0:x1] = resolved == best_label
    rgba[~keep, 3] = 0


def load_sprite_pack_frame(
    sprites_dir: Path | None,
    emotion: str = "observando",
    blink: float = 1.0,
    speaking: bool = False,
    size: int = 240,
) -> QPixmap | None:
    if sprites_dir is None:
        return None
    folder = Path(sprites_dir)
    folder_key = str(folder)
    if folder_key in _MISSING_SPRITE_DIRS:
        return None
    emo_key = str(emotion or "observando").lower()
    blink_low = bool(blink < 0.5)
    spk = bool(speaking)
    miss_key = (folder_key, emo_key, blink_low, spk)
    if miss_key in _SPRITE_MISS_CACHE:
        return None
    if not folder.is_dir():
        _MISSING_SPRITE_DIRS.add(folder_key)
        return None
    candidates: list[str] = []
    if spk:
        candidates.append("talking")
    if blink_low:
        candidates.append("blink")
    candidates.extend(_SPRITE_EMOTION_MAP.get(emo_key, ("idle",)))
    if "idle" not in candidates:
        candidates.append("idle")

    chosen: Path | None = None
    for name in candidates:
        for ext in (".png", ".webp"):
            cand = folder / f"{name}{ext}"
            if cand.is_file():
                chosen = cand
                break
        if chosen is not None:
            break
    if chosen is None:
        if len(_SPRITE_MISS_CACHE) < 256:
            _SPRITE_MISS_CACHE.add(miss_key)
        return None

    key = (str(chosen), int(size))
    if key in _SPRITE_CACHE:
        _SPRITE_CACHE.move_to_end(key)
        return _SPRITE_CACHE[key]
    src = _load_source_image(chosen)
    if src is None:
        return None
    scaled = src.scaled(int(size), int(size), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    pm = QPixmap.fromImage(scaled)
    _SPRITE_CACHE[key] = pm
    while len(_SPRITE_CACHE) > _MAX_CACHE:
        _SPRITE_CACHE.popitem(last=False)
    return pm


def load_pet_art(
    art_id: str,
    frame_color: QColor | None = None,
    art_dir: Path | None = None,
    size: int = 240,
) -> QPixmap | None:
    aid = str(art_id or "").strip().lower()
    standalone = STANDALONE_ART_FILES.get(aid)
    if not standalone:
        return None
    folder = Path(art_dir) if art_dir is not None else Paths().art
    cache_key = (str(folder), aid, int(size))
    if cache_key in _PIXMAP_CACHE:
        _PIXMAP_CACHE.move_to_end(cache_key)
        return _PIXMAP_CACHE[cache_key]

    src = _load_source_image(folder / standalone)
    if src is None:
        return None

    scaled = src.scaled(int(size), int(size), Qt.KeepAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGBA8888)
    w, h = scaled.width(), scaled.height()
    bpl = scaled.bytesPerLine()
    buf = np.frombuffer(scaled.constBits(), dtype=np.uint8).reshape((h, bpl))
    rgba = buf[:, : w * 4].reshape((h, w, 4)).copy()

    mask_key = (str(folder), aid, int(size))
    cached_mask = _MASK_CACHE.get(mask_key)
    if cached_mask is not None and cached_mask.shape == (h, w):
        rgba[~cached_mask, 3] = 0
    else:
        _clean_isolated_alpha(rgba)
        _MASK_CACHE[mask_key] = (rgba[:, :, 3] > 0).copy()

    out_img = QImage(rgba.data, w, h, w * 4, QImage.Format_RGBA8888).copy()
    pm = QPixmap.fromImage(out_img)
    _PIXMAP_CACHE[cache_key] = pm
    while len(_PIXMAP_CACHE) > _MAX_CACHE:
        _PIXMAP_CACHE.popitem(last=False)
    return pm


def load_rig_parts(
    art_id: str,
    art_dir: Path | None = None,
) -> dict[str, QPixmap]:
    aid = str(art_id or "").strip().lower()
    if aid not in STANDALONE_ART_FILES:
        return {}
    folder = Path(art_dir) if art_dir is not None else Paths().art
    cache_key = (str(folder), aid)
    if cache_key in _RIG_CACHE:
        _RIG_CACHE.move_to_end(cache_key)
        return _RIG_CACHE[cache_key]

    rig_dir = folder / "rig" / aid
    parts: dict[str, QPixmap] = {}
    max_dims = {
        "head": 200,
        "torso": 160,
        "larm": 120,
        "rarm": 120,
        "lleg": 112,
        "rleg": 112,
        "lwing": 120,
        "rwing": 120,
    }
    if rig_dir.is_dir():
        for pname in ("head", "torso", "larm", "rarm", "lleg", "rleg", "lwing", "rwing"):
            fp = rig_dir / f"{pname}.png"
            if not fp.is_file():
                continue
            src = _load_source_image(fp)
            if src is not None and not src.isNull():
                lim = max_dims.get(pname, 180)
                if src.width() > lim or src.height() > lim:
                    src = src.scaled(lim, lim, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                parts[pname] = QPixmap.fromImage(src)
    _RIG_CACHE[cache_key] = parts
    while len(_RIG_CACHE) > _MAX_CACHE:
        _RIG_CACHE.popitem(last=False)
    return parts
