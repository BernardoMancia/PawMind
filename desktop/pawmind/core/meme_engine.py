from __future__ import annotations

from collections import deque
from pathlib import Path
import random
import re
import time

from ..store import read_json, write_json
from .character_memes import (
    CHARACTER_THEMES,
    character_image_plan,
    character_meme_count,
    get_character_meme_catalog,
    invent_character_meme,
    normalize_character_id,
)
from .character_play import (
    build_custom_play,
    character_play_count,
    invent_character_play,
    pick_character_play,
)

SUPPORTED_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

MEME_TEMPLATES = (
    "classic_meme",
    "breaking_news",
    "two_panel_comic",
    "fake_chart",
    "certificate",
    "rpg_card",
    "bsod_humor",
    "motivational_chaos",
    "pixel_art_canvas",
    "vector_doodle",
)

STICKER_CATALOG: dict[str, dict] = {
    "fire": {"emoji": "🔥", "color": "#ff7043", "label": "Pegando Fogo"},
    "stonks": {"emoji": "📈", "color": "#69f0ae", "label": "Stonks"},
    "coffee": {"emoji": "☕", "color": "#bcaaa4", "label": "Café Infinito"},
    "bug": {"emoji": "🐛", "color": "#ff5252", "label": "Bug Selvagem"},
    "brain": {"emoji": "🧠", "color": "#b388ff", "label": "Cérebro Explodindo"},
    "heart": {"emoji": "💖", "color": "#ff4081", "label": "Coração Pixelado"},
    "trophy": {"emoji": "🏆", "color": "#ffd54f", "label": "Troféu"},
    "ghost": {"emoji": "👻", "color": "#80d8ff", "label": "Fantasma"},
    "cat": {"emoji": "🐱", "color": "#ffab91", "label": "Gato Surpreso"},
    "rocket": {"emoji": "🚀", "color": "#00e5ff", "label": "Foguete"},
    "music": {"emoji": "🎵", "color": "#ea80fc", "label": "Batida Boa"},
    "crown": {"emoji": "👑", "color": "#ffd740", "label": "Realeza"},
    "skull": {"emoji": "💀", "color": "#cfd8dc", "label": "Morto de Rir"},
    "rainbow": {"emoji": "🌈", "color": "#64ffda", "label": "Arco-Íris"},
    "bolt": {"emoji": "⚡", "color": "#ffff00", "label": "Energia Pura"},
    "pizza": {"emoji": "🍕", "color": "#ffab40", "label": "Pizza"},
    "duck": {"emoji": "🦆", "color": "#ffd54f", "label": "Patinho Dev"},
    "robot": {"emoji": "🤖", "color": "#4fc3f7", "label": "Robô Raiz"},
    "alien": {"emoji": "👽", "color": "#69f0ae", "label": "Alienígena"},
    "star": {"emoji": "⭐", "color": "#fff176", "label": "Estrela"},
    "clown": {"emoji": "🤡", "color": "#ff8a80", "label": "Zueira"},
    "cool": {"emoji": "😎", "color": "#00e5ff", "label": "Estiloso"},
    "eyes": {"emoji": "👀", "color": "#ffd180", "label": "De Olho"},
    "sleep": {"emoji": "💤", "color": "#90caf9", "label": "Soneca"},
    "sparkle": {"emoji": "✨", "color": "#ffe57f", "label": "Brilho"},
    "game": {"emoji": "🎮", "color": "#7c4dff", "label": "Modo Gamer"},
    "code": {"emoji": "💻", "color": "#00e676", "label": "Modo Dev"},
    "art": {"emoji": "🎨", "color": "#ff80ab", "label": "Artista"},
    "party": {"emoji": "🎉", "color": "#ffd740", "label": "Festa"},
    "chaos": {"emoji": "🌀", "color": "#e040fb", "label": "Caos"},
    "medal": {"emoji": "🏅", "color": "#ffd54f", "label": "Medalha"},
    "shield": {"emoji": "🛡️", "color": "#80deea", "label": "Escudo"},
}

_PAL = {
    "R": "#ff5252",
    "P": "#ff80ab",
    "Y": "#ffd54f",
    "G": "#69f0ae",
    "C": "#00e5ff",
    "B": "#448aff",
    "V": "#b388ff",
    "W": "#ffffff",
    "K": "#1a2228",
    "O": "#ff9100",
    ".": "",
}

_RAW_PIXEL_ART: dict[str, list[str]] = {
    "coracao": [
        "............",
        "..RR....RR..",
        ".RRRR..RRRR.",
        "RRRRRRRRRRRR",
        "RRRRPRRRRRRR",
        "RRRRRRRRRRRR",
        ".RRRRRRRRRR.",
        "..RRRRRRRR..",
        "...RRRRRR...",
        "....RRRR....",
        ".....RR.....",
        "............",
    ],
    "foguete": [
        ".....WW.....",
        "....WWWW....",
        "...WWCCWW...",
        "...WCCCCW...",
        "...WWWWWW...",
        "..RWWWWWW...",
        "..RWWYYWWR..",
        ".RRWWWWWWWR.",
        ".R..WWWW..R.",
        "....OOOO....",
        "....OYYO....",
        ".....YY.....",
    ],
    "patinho": [
        "............",
        "....YYYY....",
        "...YYYYYY...",
        "...YYKYYYOO.",
        "...YYYYYYOO.",
        "....YYYY....",
        "..YYYYYYYY..",
        ".YYYYYYYYYY.",
        ".YYYYYYYYYY.",
        "..YYYYYYYY..",
        "...OO..OO...",
        "............",
    ],
    "fantasma": [
        "....CCCC....",
        "..CCCCCCCC..",
        ".CCCCCCCCCC.",
        ".CCWWCCWWCC.",
        ".CCKWCCKWCC.",
        ".CCCCCCCCCC.",
        ".CCCCCCCCCC.",
        ".CCCCCCCCCC.",
        ".CCCCCCCCCC.",
        ".CC..CC..CC.",
        ".C...CC...C.",
        "............",
    ],
    "cafe": [
        "....W..W....",
        "...W..W.....",
        "............",
        "..WWWWWWWW..",
        "..WOOOOOOWWW",
        "..WOOOOOOW.W",
        "..WOOOOOOWWW",
        "..WOOOOOOW..",
        "...WWWWWW...",
        ".CCCCCCCCCC.",
        "..CCCCCCCC..",
        "............",
    ],
    "estrela": [
        ".....YY.....",
        ".....YY.....",
        "....YYYY....",
        ".YYYYYYYYYY.",
        "..YYYYYYYY..",
        "...YYWWYY...",
        "...YYYYYY...",
        "..YYYYYYYY..",
        "..YYY..YYY..",
        ".YY......YY.",
        "............",
        "............",
    ],
}


def decode_pixel_art(name: str) -> list[list[str]]:
    rows = _RAW_PIXEL_ART.get(name) or _RAW_PIXEL_ART["coracao"]
    return [[_PAL.get(ch, "") for ch in row] for row in rows]


def normalize_pixel_grid(raw_grid) -> list[list[str]]:
    if not isinstance(raw_grid, list) or not raw_grid:
        return decode_pixel_art("estrela")
    hex_re = re.compile(r"^#[0-9a-fA-F]{6}$")
    grid: list[list[str]] = []
    for row in raw_grid[:24]:
        if isinstance(row, str):
            grid.append([_PAL.get(ch, "") for ch in row[:24]])
        elif isinstance(row, list):
            out_row = []
            for cell in row[:24]:
                s = str(cell or "").strip()
                if hex_re.match(s):
                    out_row.append(s)
                elif s in _PAL:
                    out_row.append(_PAL[s])
                else:
                    out_row.append("")
            grid.append(out_row)
    return grid or decode_pixel_art("estrela")


def _format_owner_fields(text: str, owner_name: str) -> str:
    owner_tag = f", {owner_name}" if owner_name else ""
    owner_sp = f" {owner_name}" if owner_name else " você"
    owner_upper = owner_name.upper() if owner_name else "HUMANO INCRÍVEL"
    return (
        str(text or "")
        .replace("{owner}", owner_tag)
        .replace("{owner_sp}", owner_sp)
        .replace("{owner_upper}", owner_upper)
    )


_SCAN_CACHE_TTL_S = 20.0
_SCAN_CACHE: dict[tuple[str, str, str], tuple[float, list[dict]]] = {}
MAX_CUSTOM_MEMES = 1500
MAX_CUSTOM_PLAYS = 600


def _meme_sig(m: dict) -> str:
    mid = str(m.get("id") or "").strip()
    if mid:
        return mid
    return f"{m.get('template', '')}:{m.get('title', '')}:{m.get('top', '')}:{m.get('bottom', '')}"


def _safe_int_meme(val, default: int = 0) -> int:
    try:
        if isinstance(val, bool) or val is None:
            return default
        return int(val)
    except (TypeError, ValueError, OverflowError):
        return default


def _safe_float_meme(val, default: float = 0.0) -> float:
    try:
        if isinstance(val, bool) or val is None:
            return default
        f = float(val)
        return f if f == f and abs(f) != float("inf") else default
    except (TypeError, ValueError, OverflowError):
        return default


def scan_user_memes(
    memes_dir: Path | str | None,
    extra_folder: str = "",
    bundled_dir: Path | str | None = None,
    *,
    force_refresh: bool = False,
) -> list[dict]:
    cache_key = (str(memes_dir or ""), str(extra_folder or ""), str(bundled_dir or ""))
    now = time.monotonic()
    if not force_refresh:
        cached = _SCAN_CACHE.get(cache_key)
        if cached is not None and (now - cached[0]) < _SCAN_CACHE_TTL_S:
            return list(cached[1])
    folders: list[Path] = []
    if bundled_dir:
        folders.append(Path(bundled_dir))
    if memes_dir:
        folders.append(Path(memes_dir))
    if extra_folder:
        folders.append(Path(extra_folder))
    seen: set[str] = set()
    results: list[dict] = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in SUPPORTED_IMAGE_EXTS:
                continue
            key = str(p.resolve())
            if key in seen:
                continue
            seen.add(key)
            parent_tag = p.parent.name.lower() if p.parent != folder else ""
            tokens = [t for t in re.split(r"[^a-z0-9]+", p.stem.lower()) if len(t) >= 2]
            if parent_tag and parent_tag not in tokens:
                tokens.insert(0, parent_tag)
            results.append({
                "path": str(p),
                "name": p.stem,
                "folder": parent_tag or "feliz",
                "is_gif": p.suffix.lower() == ".gif",
                "tags": tokens[:12],
            })
            if len(results) >= 1200:
                break
        if len(results) >= 1200:
            break
    if len(_SCAN_CACHE) > 24:
        _SCAN_CACHE.clear()
    _SCAN_CACHE[cache_key] = (now, list(results))
    return results


class MemeEngine:
    def __init__(
        self,
        path: Path | None = None,
        memes_dir: Path | None = None,
        pet_id: str = "palacio",
        bundled_memes_dir: Path | None = None,
    ):
        self.path = Path(path) if path is not None else None
        self.memes_dir = Path(memes_dir) if memes_dir is not None else None
        self.bundled_memes_dir = Path(bundled_memes_dir) if bundled_memes_dir is not None else None
        self.pet_id: str = normalize_character_id(pet_id)
        self.extra_folder: str = ""
        self.template_scores: dict[str, float] = {t: 0.0 for t in MEME_TEMPLATES}
        self.total_sent: int = 0
        self.likes: int = 0
        self.dislikes: int = 0
        self.custom_memes: list[dict] = []
        self.custom_plays: list[dict] = []
        self.recent_signatures: deque[str] = deque(maxlen=120)
        self.recent_images: deque[str] = deque(maxlen=60)
        self.recent_play_ids: deque[str] = deque(maxlen=80)
        self.dirty: bool = False
        if self.path is not None:
            self.load()

    def load(self):
        if self.path is None:
            return
        data = read_json(self.path, default=None)
        if not isinstance(data, dict):
            return
        self.extra_folder = str(data.get("extra_folder", "") or "")
        self.total_sent = max(0, _safe_int_meme(data.get("total_sent", 0), 0))
        self.likes = max(0, _safe_int_meme(data.get("likes", 0), 0))
        self.dislikes = max(0, _safe_int_meme(data.get("dislikes", 0), 0))
        sc = data.get("template_scores")
        if isinstance(sc, dict):
            for k in MEME_TEMPLATES:
                if k in sc:
                    self.template_scores[k] = max(-2.0, min(2.0, _safe_float_meme(sc[k], 0.0)))
        cm = data.get("custom_memes")
        if isinstance(cm, list):
            self.custom_memes = [dict(x) for x in cm if isinstance(x, dict) and (x.get("top") or x.get("title") or x.get("image_path"))][-MAX_CUSTOM_MEMES:]
        cp = data.get("custom_plays")
        if isinstance(cp, list):
            self.custom_plays = [dict(x) for x in cp if isinstance(x, dict) and x.get("question") and x.get("options")][-MAX_CUSTOM_PLAYS:]
        self.dirty = False

    def save(self):
        if self.path is None:
            return
        write_json(self.path, self.to_dict())
        self.dirty = False

    def to_dict(self) -> dict:
        return {
            "version": 2,
            "pet_id": self.pet_id,
            "extra_folder": self.extra_folder,
            "total_sent": self.total_sent,
            "likes": self.likes,
            "dislikes": self.dislikes,
            "template_scores": {k: round(float(v), 3) for k, v in self.template_scores.items()},
            "custom_memes": self.custom_memes[-MAX_CUSTOM_MEMES:],
            "custom_plays": self.custom_plays[-MAX_CUSTOM_PLAYS:],
        }

    def base_catalog_count(self) -> int:
        return character_meme_count(self.pet_id)

    def custom_meme_count(self) -> int:
        return len(self.custom_memes)

    def catalog_count(self) -> int:
        return self.base_catalog_count() + self.custom_meme_count()

    def base_play_count(self) -> int:
        return character_play_count(self.pet_id)

    def custom_play_count(self) -> int:
        return len(self.custom_plays)

    def play_catalog_count(self) -> int:
        return self.base_play_count() + self.custom_play_count()

    def image_pack_entries(self) -> list[dict]:
        on_disk = scan_user_memes(self.memes_dir, self.extra_folder, bundled_dir=self.bundled_memes_dir)
        if on_disk:
            return on_disk
        plan = character_image_plan(self.pet_id, per_folder=10)
        out: list[dict] = []
        for entry in plan:
            meme = entry["meme"]
            out.append({
                "path": "",
                "rel_asset": entry["rel_asset"],
                "name": entry["filename"].rsplit(".", 1)[0],
                "caption": str(meme.get("top") or meme.get("title") or ""),
                "folder": entry["folder"],
                "is_gif": False,
                "tags": [self.pet_id, entry["folder"], str(meme.get("topic", ""))],
            })
        return out

    def image_pack_count(self) -> int:
        return len(self.image_pack_entries())

    def summary_stats(self) -> dict:
        return {
            "pet_id": self.pet_id,
            "base_memes": self.base_catalog_count(),
            "custom_memes": self.custom_meme_count(),
            "total_memes": self.catalog_count(),
            "images": self.image_pack_count(),
            "base_plays": self.base_play_count(),
            "custom_plays": self.custom_play_count(),
            "total_plays": self.play_catalog_count(),
            "total_sent": self.total_sent,
            "likes": self.likes,
            "dislikes": self.dislikes,
        }

    def record_feedback(self, template: str, liked: bool):
        tpl = str(template or "classic_meme").strip().lower()
        if tpl in MEME_TEMPLATES:
            delta = 0.28 if liked else -0.32
            cur = float(self.template_scores.get(tpl, 0.0))
            self.template_scores[tpl] = max(-2.0, min(2.0, cur + delta))
        if liked:
            self.likes += 1
        else:
            self.dislikes += 1
        self.dirty = True

    def build_spec(
        self,
        *,
        template: str = "classic_meme",
        title: str = "",
        top: str = "",
        bottom: str = "",
        sticker: str = "sparkle",
        bars: list[dict] | None = None,
        pixel_grid: list | None = None,
        primitives: list[dict] | None = None,
        image_path: str = "",
        asset_image: str = "",
        emotion: str = "travesso",
        pet_name: str = "Pet",
        duration: float = 14.0,
        created_by: str = "",
    ) -> dict:
        tpl = str(template or "classic_meme").strip().lower()
        if tpl not in MEME_TEMPLATES and tpl != "local_image":
            tpl = "classic_meme"
        st_key = str(sticker or "sparkle").strip().lower()
        if st_key not in STICKER_CATALOG:
            st_key = "sparkle"
        theme = CHARACTER_THEMES[self.pet_id]
        spec = {
            "id": f"meme_{int(time.time() * 1000)}_{random.randint(10, 99)}",
            "pet_id": self.pet_id,
            "template": tpl,
            "title": str(title or f"Criação de {pet_name}").strip()[:64],
            "top": str(top or "").strip()[:140],
            "bottom": str(bottom or "").strip()[:160],
            "sticker": st_key,
            "sticker_emoji": STICKER_CATALOG[st_key]["emoji"],
            "accent": theme["accent"] if tpl in ("local_image", "classic_meme", "rpg_card") else STICKER_CATALOG[st_key]["color"],
            "bars": list(bars or [])[:5],
            "pixel_grid": normalize_pixel_grid(pixel_grid) if tpl == "pixel_art_canvas" else [],
            "primitives": list(primitives or [])[:24] if tpl == "vector_doodle" else [],
            "image_path": str(image_path or ""),
            "asset_image": str(asset_image or ""),
            "emotion": str(emotion or "travesso"),
            "pet_name": str(pet_name or theme["name"]),
            "duration": max(6.0, min(30.0, float(duration))),
        }
        if created_by:
            spec["created_by"] = str(created_by)
        self.total_sent += 1
        self.dirty = True
        return spec

    def create_meme(
        self,
        *,
        top: str,
        bottom: str = "",
        title: str = "",
        template: str = "classic_meme",
        sticker: str = "sparkle",
        bars: list[dict] | None = None,
        pixel_grid: list | None = None,
        primitives: list[dict] | None = None,
        image_path: str = "",
        emotion: str = "travesso",
        pet_name: str = "",
        owner_name: str = "",
        created_by: str = "user",
    ) -> dict:
        tpl = str(template or "classic_meme").strip().lower()
        if tpl not in MEME_TEMPLATES and tpl != "local_image":
            tpl = "classic_meme"
        st_key = str(sticker or "sparkle").strip().lower()
        if st_key not in STICKER_CATALOG:
            st_key = "sparkle"
        pname = str(pet_name or CHARACTER_THEMES[self.pet_id]["name"]).strip()
        entry = {
            "id": f"{self.pet_id}_u_{int(time.time() * 1000)}_{random.randint(10, 99)}",
            "pet_id": self.pet_id,
            "template": tpl,
            "title": str(title or f"Meme Novo de {pname}").strip()[:64],
            "top": str(top or "").strip()[:140],
            "bottom": str(bottom or "").strip()[:160],
            "sticker": st_key,
            "bars": list(bars or [])[:5],
            "pixel_grid": list(pixel_grid or []) if tpl == "pixel_art_canvas" else [],
            "primitives": list(primitives or [])[:24] if tpl == "vector_doodle" else [],
            "image_path": str(image_path or ""),
            "emotion_folder": str(emotion or "travesso"),
            "created_by": str(created_by or "user"),
            "created_at": round(time.time(), 2),
        }
        self.custom_memes.append(entry)
        if len(self.custom_memes) > MAX_CUSTOM_MEMES:
            self.custom_memes = self.custom_memes[-MAX_CUSTOM_MEMES:]
        self.dirty = True
        if self.path is not None:
            self.save()
        return self.build_spec(
            template=entry["template"],
            title=_format_owner_fields(entry["title"], owner_name),
            top=_format_owner_fields(entry["top"], owner_name),
            bottom=_format_owner_fields(entry["bottom"], owner_name),
            sticker=entry["sticker"],
            bars=entry["bars"],
            pixel_grid=entry["pixel_grid"] or None,
            primitives=entry["primitives"] or None,
            image_path=entry["image_path"],
            emotion=emotion,
            pet_name=pname,
            created_by=entry["created_by"],
        )

    def invent_new_meme(
        self,
        *,
        pet_name: str = "",
        owner_name: str = "",
        emotion: str = "travesso",
        activity: str = "IDLE",
        topic_hint: str = "",
        save_to_catalog: bool = True,
        rng=None,
    ) -> dict:
        existing_sigs = {
            f"{m.get('template', '')}:{m.get('title', '')}:{m.get('top', '')}:{m.get('bottom', '')}"
            for m in (get_character_meme_catalog(self.pet_id) + self.custom_memes)
        }
        fresh = invent_character_meme(
            self.pet_id,
            pet_name=pet_name,
            owner_name=owner_name,
            emotion=emotion,
            activity=activity,
            topic_hint=topic_hint,
            existing_sigs=existing_sigs,
            rng=rng,
        )
        if save_to_catalog:
            self.custom_memes.append(dict(fresh))
            if len(self.custom_memes) > MAX_CUSTOM_MEMES:
                self.custom_memes = self.custom_memes[-MAX_CUSTOM_MEMES:]
            self.dirty = True
            if self.path is not None:
                self.save()
        pname = str(pet_name or CHARACTER_THEMES[self.pet_id]["name"])
        return self.build_spec(
            template=fresh["template"],
            title=fresh["title"],
            top=fresh["top"],
            bottom=fresh["bottom"],
            sticker=fresh["sticker"],
            bars=fresh.get("bars"),
            emotion=emotion,
            pet_name=pname,
            created_by="pet",
        )

    def pick_play_image(
        self,
        *,
        emotion: str = "feliz",
        topic_hint: str = "",
        pet_name: str = "",
        owner_name: str = "",
        rng=None,
    ) -> tuple[dict, dict] | None:
        r = rng or random
        gallery = self.image_pack_entries()
        if not gallery:
            return None
        em_low = str(emotion or "").strip().lower()
        hint_low = str(topic_hint or "").strip().lower()
        fresh = [g for g in gallery if (g.get("path") or g.get("rel_asset")) not in self.recent_images]
        pool = fresh or gallery
        matches = [g for g in pool if (hint_low and any(hint_low in t or t in hint_low for t in g.get("tags", ()))) or (em_low and g.get("folder") == em_low)]
        pick = r.choice(matches) if matches else r.choice(pool)
        self.recent_images.append(pick.get("path") or pick.get("rel_asset") or pick.get("name", ""))
        pname = str(pet_name or CHARACTER_THEMES[self.pet_id]["name"])
        owner_tag = f", {owner_name}" if owner_name else ""
        spec = self.build_spec(
            template="local_image",
            title=f"Álbum de {pname} ({len(gallery)} imagens)",
            top=f"Olha essa cena que separei pra gente{owner_tag}!",
            bottom=str(pick.get("caption") or pick["name"].replace("_", " ").replace("-", " "))[:90],
            sticker="sparkle",
            image_path=str(pick.get("path") or ""),
            asset_image=str(pick.get("rel_asset") or ""),
            emotion=emotion,
            pet_name=pname,
            duration=20.0,
        )
        return spec, pick

    def create_custom_play(
        self,
        title: str,
        question: str,
        options: list[str | dict],
        *,
        category: str = "play_challenge",
        correct: str = "",
    ) -> dict | None:
        play = build_custom_play(
            title,
            question,
            options,
            category=category,
            correct=correct,
            pet_id=self.pet_id,
        )
        if play is None:
            return None
        self.custom_plays.append(play)
        if len(self.custom_plays) > MAX_CUSTOM_PLAYS:
            self.custom_plays = self.custom_plays[-MAX_CUSTOM_PLAYS:]
        self.dirty = True
        if self.path is not None:
            self.save()
        return play

    def invent_new_play(self, *, owner_name: str = "", save_to_catalog: bool = True, rng=None) -> dict:
        play = invent_character_play(self.pet_id, owner_name=owner_name, rng=rng)
        if save_to_catalog:
            self.custom_plays.append(dict(play))
            if len(self.custom_plays) > MAX_CUSTOM_PLAYS:
                self.custom_plays = self.custom_plays[-MAX_CUSTOM_PLAYS:]
            self.dirty = True
            if self.path is not None:
                self.save()
        return play

    def pick_play(self, *, category: str | None = None, owner_name: str = "", rng=None) -> dict:
        play = pick_character_play(
            self.pet_id,
            category=category,
            owner_name=owner_name,
            recent_ids=tuple(self.recent_play_ids),
            custom_plays=self.custom_plays,
            rng=rng,
        )
        self.recent_play_ids.append(str(play.get("id", "")).rsplit("_", 1)[0])
        return play

    def _full_meme_pool(self) -> list[dict]:
        return list(get_character_meme_catalog(self.pet_id)) + list(self.custom_memes)

    def _entry_to_spec(self, chosen: dict, *, pet_name: str, owner_name: str, emotion: str) -> dict:
        return self.build_spec(
            template=str(chosen.get("template", "classic_meme")),
            title=_format_owner_fields(str(chosen.get("title", f"Meme de {pet_name}")), owner_name),
            top=_format_owner_fields(str(chosen.get("top", "")), owner_name),
            bottom=_format_owner_fields(str(chosen.get("bottom", "")), owner_name),
            sticker=str(chosen.get("sticker", "sparkle")),
            bars=chosen.get("bars"),
            pixel_grid=chosen.get("pixel_grid"),
            primitives=chosen.get("primitives"),
            image_path=str(chosen.get("image_path", "")),
            emotion=emotion,
            pet_name=pet_name,
            created_by=str(chosen.get("created_by", "")),
        )

    def generate_procedural(
        self,
        *,
        pet_name: str = "Pet",
        owner_name: str = "",
        emotion: str = "travesso",
        activity: str = "IDLE",
        topic_hint: str = "",
        prefer_drawing: bool = False,
        rng=None,
    ) -> dict:
        r = rng or random
        pool = self._full_meme_pool()
        if prefer_drawing:
            draw_pool = [m for m in pool if m.get("template") in ("pixel_art_canvas", "vector_doodle")]
            if draw_pool:
                chosen = r.choice(draw_pool)
                return self._entry_to_spec(chosen, pet_name=pet_name, owner_name=owner_name, emotion="inspirado")
            art_name = r.choice(list(_RAW_PIXEL_ART.keys()))
            return self.build_spec(
                template="pixel_art_canvas",
                title=f"Pixel-Art de {pet_name}: {art_name.title()}",
                bottom=f"Desenhei isso ao vivo pra você{', ' + owner_name if owner_name else ''}!",
                sticker="art",
                pixel_grid=decode_pixel_art(art_name),
                emotion="inspirado",
                pet_name=pet_name,
            )

        gallery = self.image_pack_entries()
        if gallery and r.random() < 0.28:
            res = self.pick_play_image(
                emotion=emotion,
                topic_hint=topic_hint or activity,
                pet_name=pet_name,
                owner_name=owner_name,
                rng=r,
            )
            if res is not None:
                return res[0]

        fresh = [m for m in pool if _meme_sig(m) not in self.recent_signatures]
        cand = fresh or pool
        if not cand:
            return self.build_spec(
                template="classic_meme",
                title=f"Meme de {pet_name}",
                top="CRIATIVIDADE ATIVADA",
                bottom=f"Pensando em algo legal pra você{', ' + owner_name if owner_name else ''}!",
                emotion=emotion,
                pet_name=pet_name,
            )
        em_low = str(emotion or "").strip().lower()
        hint_low = str(topic_hint or "").strip().lower()
        weights = []
        for m in cand:
            w = max(0.2, 1.0 + float(self.template_scores.get(m.get("template", "classic_meme"), 0.0)))
            if em_low and m.get("emotion_folder") == em_low:
                w *= 1.65
            if hint_low and hint_low in f"{m.get('top', '')} {m.get('bottom', '')} {m.get('topic', '')}".lower():
                w *= 2.0
            if m.get("created_by") == "user":
                w *= 1.35
            weights.append(w)
        chosen = r.choices(cand, weights=weights, k=1)[0]
        self.recent_signatures.append(_meme_sig(chosen))
        return self._entry_to_spec(chosen, pet_name=pet_name, owner_name=owner_name, emotion=emotion)

    def set_gallery_folder(self, folder: str):
        self.extra_folder = str(folder or "").strip()
        _SCAN_CACHE.clear()
        self.dirty = True

    def generate_contextual_meme(
        self,
        *,
        emotion: str = "travesso",
        activity: str = "IDLE",
        pet_name: str = "Pet",
        owner_name: str = "",
        topic_hint: str = "",
        template: str = "",
        rng=None,
    ) -> dict:
        r = rng or random
        tpl = str(template or "").strip().lower()
        if not tpl:
            return self.generate_procedural(
                pet_name=pet_name,
                owner_name=owner_name,
                emotion=emotion,
                activity=activity,
                topic_hint=topic_hint,
                rng=r,
            )
        if tpl == "local_image":
            res = self.pick_play_image(
                emotion=emotion,
                topic_hint=topic_hint or activity,
                pet_name=pet_name,
                owner_name=owner_name,
                rng=r,
            )
            if res is not None:
                return res[0]
        pool = self._full_meme_pool()
        matches = [m for m in pool if m.get("template") == tpl]
        if matches:
            fresh = [m for m in matches if _meme_sig(m) not in self.recent_signatures]
            chosen = r.choice(fresh or matches)
            self.recent_signatures.append(_meme_sig(chosen))
            return self._entry_to_spec(chosen, pet_name=pet_name, owner_name=owner_name, emotion=emotion)
        if tpl == "pixel_art_canvas":
            return self.generate_procedural(
                pet_name=pet_name,
                owner_name=owner_name,
                emotion=emotion,
                activity=activity,
                prefer_drawing=True,
                rng=r,
            )
        if tpl == "vector_doodle":
            return self.build_spec(
                template="vector_doodle",
                title=f"Rabisco ao Vivo • {pet_name}",
                bottom=f"Arte vetorial feita agora{', ' + owner_name if owner_name else ''}!",
                sticker="art",
                primitives=[
                    {"kind": "circle", "x": 0.5, "y": 0.45, "r": 0.24, "color": "#00e5ff", "fill": False},
                    {"kind": "circle", "x": 0.42, "y": 0.41, "r": 0.05, "color": "#ffd54f", "fill": True},
                    {"kind": "circle", "x": 0.58, "y": 0.41, "r": 0.05, "color": "#ffd54f", "fill": True},
                    {"kind": "line", "x1": 0.42, "y1": 0.54, "x2": 0.58, "y2": 0.54, "color": "#69f0ae"},
                ],
                emotion=emotion,
                pet_name=pet_name,
            )
        return self.build_spec(
            template=tpl,
            title=f"Criação de {pet_name}",
            top=f"Modo {emotion}",
            bottom=f"Atividade: {activity}",
            sticker="sparkle",
            emotion=emotion,
            pet_name=pet_name,
        )
