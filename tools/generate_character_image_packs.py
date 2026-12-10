from __future__ import annotations

import math
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
DESKTOP_DIR = ROOT / "desktop"
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QApplication

from pawmind.body.furry_face import compute_fullbody_pose, draw_organic_fullbody_pet
from pawmind.body.pet_art import load_pet_art, load_rig_parts
from pawmind.core.character_memes import (
    BUILTIN_CHARACTER_IDS,
    CHARACTER_THEMES,
    character_image_plan,
)
from pawmind.core.meme_engine import STICKER_CATALOG

CARD_W = 320
CARD_H = 240

_FOLDER_EMOTION_MAP = {
    "feliz": ("feliz", "joy_bounce", 0.35, False),
    "travesso": ("travesso", "wiggle_excite", 0.25, False),
    "curioso": ("curioso", "curious_tilt", 0.0, False),
    "empolgado": ("empolgado", "celebrate", 0.30, True),
    "inspirado": ("inspirado", "wave_hello", 0.20, True),
    "bravo": ("bravo", "", 0.0, False),
    "triste": ("triste", "", 0.0, False),
    "sarcastico": ("sarcastico", "curious_tilt", 0.0, False),
    "dormindo": ("dormindo", "", 0.0, False),
    "trabalho": ("observando", "wave_hello", 0.0, False),
}


def _clean_text(raw: str) -> str:
    return (
        str(raw or "")
        .replace("{owner}", "")
        .replace("{owner_sp}", " você")
        .replace("{owner_upper}", "VOCÊ")
        .replace("  ", " ")
        .strip()
    )


def _draw_bg_decor(p: QPainter, theme: dict, tpl: str, seq: int):
    w, h = float(CARD_W), float(CARD_H)
    accent = QColor(theme["accent"])
    sec = QColor(theme["secondary"])
    bg = QLinearGradient(0, 0, w, h)
    if tpl == "bsod_humor":
        bg.setColorAt(0.0, QColor("#0c3d8f"))
        bg.setColorAt(1.0, QColor("#1565c0"))
    elif tpl == "certificate":
        bg.setColorAt(0.0, QColor("#2a2011"))
        bg.setColorAt(1.0, QColor("#4a3614"))
    elif tpl == "rpg_card":
        bg.setColorAt(0.0, QColor("#1e1036"))
        bg.setColorAt(1.0, QColor("#0d2238"))
    elif tpl == "breaking_news":
        bg.setColorAt(0.0, QColor("#1b1216"))
        bg.setColorAt(1.0, QColor("#121a22"))
    else:
        c1 = QColor(theme["bg_a"])
        c2 = QColor(theme["bg_b"])
        if seq % 2 == 1:
            bg.setColorAt(0.0, c2)
            bg.setColorAt(1.0, c1)
        else:
            bg.setColorAt(0.0, c1)
            bg.setColorAt(1.0, c2)

    p.setBrush(bg)
    border_col = QColor("#ffd54f") if tpl == "certificate" else (sec if seq % 3 == 0 else accent)
    p.setPen(QPen(border_col, 2.5))
    p.drawRoundedRect(QRectF(1.5, 1.5, w - 3.0, h - 3.0), 12.0, 12.0)

    p.save()
    p.setPen(Qt.NoPen)
    dot_col = QColor(accent)
    dot_col.setAlpha(28)
    p.setBrush(dot_col)
    for k in range(6):
        ang = (seq * 0.73 + k * 1.15)
        cx = 28.0 + ((k * 53 + seq * 19) % int(w - 56))
        cy = 24.0 + ((k * 37 + seq * 29) % int(h - 48))
        rad = 6.0 + (k % 3) * 4.0 + math.sin(ang) * 2.0
        p.drawEllipse(QPointF(cx, cy), rad, rad)
    p.restore()


def _draw_mascot_stage(p: QPainter, pet_id: str, parts: dict, fallback_pm, folder: str, seq: int, cx: float, cy: float, scale: float):
    emo, anim, blush, star_eyes = _FOLDER_EMOTION_MAP.get(folder, ("feliz", "wave_hello", 0.2, False))
    theme = CHARACTER_THEMES[pet_id]
    glow = QRadialGradient(cx, cy, 62.0 * scale)
    c_in = QColor(theme["accent"])
    c_in.setAlpha(95)
    c_mid = QColor(theme["secondary"])
    c_mid.setAlpha(35)
    c_out = QColor(theme["bg_a"])
    c_out.setAlpha(0)
    glow.setColorAt(0.0, c_in)
    glow.setColorAt(0.6, c_mid)
    glow.setColorAt(1.0, c_out)
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(cx, cy), 62.0 * scale, 62.0 * scale)

    t_phase = (seq % 10) * 0.37
    gaze = (0.35 if cx < CARD_W / 2 else -0.35, -0.10 if seq % 2 == 0 else 0.12)
    is_dance = (folder == "empolgado" and seq % 2 == 0)
    pose = compute_fullbody_pose(
        now=t_phase,
        walk_vx=95.0 if seq % 5 == 0 else 0.0,
        walk_phase=t_phase * 2.1,
        grounded=True,
        emotion=emo,
        anim=anim,
        anim_prog=0.42,
        dancing=is_dance,
        gaze=gaze,
        carinho=(folder == "feliz" and seq % 3 == 0),
        speaking=(seq % 4 == 0 and folder != "dormindo"),
        sitting=(folder == "trabalho"),
    )
    p.translate(cx, cy)
    p.scale(scale, scale)
    draw_organic_fullbody_pet(
        p,
        pet_id,
        parts,
        fallback_pm=fallback_pm,
        pose=pose,
        gaze=gaze,
        blink=0.0 if folder == "dormindo" else 1.0,
        emotion=emo,
        carinho=(folder == "feliz" and seq % 3 == 0),
        wink_side=(1 if folder == "travesso" and seq % 2 == 0 else 0),
        blush=blush,
        star_eyes=star_eyes,
        speaking=(seq % 4 == 0 and folder != "dormindo"),
        speech_phase=0.65,
    )
    p.restore()


def render_meme_card_image(
    pet_id: str,
    entry: dict,
    parts: dict,
    fallback_pm,
) -> QImage:
    img = QImage(CARD_W, CARD_H, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    theme = CHARACTER_THEMES[pet_id]
    accent = QColor(theme["accent"])
    sec = QColor(theme["secondary"])
    meme = entry["meme"]
    folder = entry["folder"]
    seq = int(entry["seq"])
    tpl = str(meme.get("template", "classic_meme"))
    title = _clean_text(meme.get("title", theme["name"]))
    top = _clean_text(meme.get("top", ""))
    bottom = _clean_text(meme.get("bottom", ""))
    st_key = str(meme.get("sticker", "sparkle"))
    emoji = str(STICKER_CATALOG.get(st_key, STICKER_CATALOG["sparkle"])["emoji"])

    _draw_bg_decor(p, theme, tpl, seq)

    badge_rect = QRectF(10, 8, 186, 22)
    badge_bg = QColor("#d32f2f") if tpl == "breaking_news" else QColor(12, 18, 22, 200)
    p.setBrush(badge_bg)
    p.setPen(QPen(QColor("#ffffff") if tpl == "breaking_news" else accent, 1.2))
    p.drawRoundedRect(badge_rect, 8, 8)
    p.setPen(QColor("#ffffff"))
    hdr_font = QFont("Segoe UI", 8, QFont.Bold)
    p.setFont(hdr_font)
    if tpl == "breaking_news":
        p.save()
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(badge_rect.x() + 10.0, badge_rect.center().y()), 3.4, 3.4)
        p.restore()
        elided = p.fontMetrics().elidedText(title, Qt.ElideRight, int(badge_rect.width() - 24))
        p.drawText(badge_rect.adjusted(18, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, elided)
    else:
        hdr_txt = f"{emoji} {theme['name'].upper()} · #{seq:03d}"
        p.drawText(badge_rect.adjusted(6, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, hdr_txt)

    tag_rect = QRectF(CARD_W - 110, 8, 100, 22)
    p.setBrush(QColor(10, 14, 18, 190))
    p.setPen(QPen(sec, 1.0))
    p.drawRoundedRect(tag_rect, 8, 8)
    p.setPen(sec)
    p.setFont(QFont("Segoe UI", 7, QFont.Bold))
    p.drawText(tag_rect, Qt.AlignCenter, folder.upper())

    mascot_right = (seq % 2 == 1) and tpl not in ("fake_chart", "pixel_art_canvas", "vector_doodle")
    mascot_x = 254.0 if mascot_right else 66.0
    mascot_y = 132.0
    _draw_mascot_stage(p, pet_id, parts, fallback_pm, folder, seq, mascot_x, mascot_y, 0.88)

    tx = 12.0 if mascot_right else 130.0
    tw = 178.0

    if tpl == "fake_chart":
        p.setPen(accent)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(tx, 38, tw, 28), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, title[:48])
        bars = list(meme.get("bars") or [])[:4]
        by = 74.0
        for b in bars:
            lbl = str(b.get("label", ""))[:14]
            val = max(5, min(100, int(b.get("value", 50))))
            col = QColor(str(b.get("color", theme["accent"])))
            p.setPen(QColor("#eff8f2"))
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.drawText(QRectF(tx, by, tw, 14), Qt.AlignLeft | Qt.AlignVCenter, f"{lbl} ({val}%)")
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 28))
            p.drawRoundedRect(QRectF(tx, by + 16, tw - 6, 11), 5, 5)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(tx, by + 16, max(10.0, (tw - 6) * val / 100.0), 11), 5, 5)
            by += 36.0
    elif tpl == "pixel_art_canvas":
        p.setPen(accent)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(tx, 36, tw, 22), Qt.AlignCenter, top[:28] or title[:28])
        box = QRectF(tx + 24, 62, 126, 118)
        p.setBrush(QColor("#091014"))
        p.setPen(QPen(accent, 1.3))
        p.drawRoundedRect(box, 8, 8)
        grid = meme.get("pixel_grid") or []
        if grid:
            rows = len(grid)
            cols = max((len(r) for r in grid), default=1)
            cell = min((box.width() - 10) / max(1, cols), (box.height() - 10) / max(1, rows))
            ox = box.x() + (box.width() - cell * cols) / 2.0
            oy = box.y() + (box.height() - cell * rows) / 2.0
            p.setPen(Qt.NoPen)
            for ry, row in enumerate(grid):
                for cx_i, col_hex in enumerate(row):
                    if col_hex:
                        p.setBrush(QColor(col_hex))
                        p.drawRect(QRectF(ox + cx_i * cell, oy + ry * cell, cell + 0.4, cell + 0.4))
        p.setPen(QColor("#eff8f2"))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(tx, 184, tw, 44), Qt.AlignCenter | Qt.TextWordWrap, bottom[:72])
    elif tpl == "vector_doodle":
        p.setPen(accent)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(tx, 36, tw, 22), Qt.AlignCenter, top[:28] or title[:28])
        box = QRectF(tx + 10, 62, tw - 20, 118)
        p.setBrush(QColor("#091014"))
        p.setPen(QPen(sec, 1.3))
        p.drawRoundedRect(box, 8, 8)
        for prim in (meme.get("primitives") or []):
            kind = str(prim.get("kind", ""))
            col = QColor(str(prim.get("color", theme["accent"])))
            p.setPen(QPen(col, float(prim.get("width", 2.0))))
            p.setBrush(col if prim.get("fill", False) else Qt.NoBrush)
            if kind == "circle":
                rx = box.x() + float(prim.get("x", 0.5)) * box.width()
                ry = box.y() + float(prim.get("y", 0.5)) * box.height()
                rad = float(prim.get("r", 0.14)) * min(box.width(), box.height())
                p.drawEllipse(QPointF(rx, ry), rad, rad)
            elif kind == "rect":
                rx = box.x() + float(prim.get("x", 0.2)) * box.width()
                ry = box.y() + float(prim.get("y", 0.2)) * box.height()
                rw = float(prim.get("w", 0.3)) * box.width()
                rh = float(prim.get("h", 0.3)) * box.height()
                p.drawRect(QRectF(rx, ry, rw, rh))
            elif kind == "line":
                x1 = box.x() + float(prim.get("x1", 0.1)) * box.width()
                y1 = box.y() + float(prim.get("y1", 0.1)) * box.height()
                x2 = box.x() + float(prim.get("x2", 0.9)) * box.width()
                y2 = box.y() + float(prim.get("y2", 0.9)) * box.height()
                p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        p.setPen(QColor("#eff8f2"))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(tx, 184, tw, 44), Qt.AlignCenter | Qt.TextWordWrap, bottom[:72])
    else:
        panel = QRectF(tx, 38, tw, 188)
        p.setBrush(QColor(8, 14, 18, 178))
        p.setPen(QPen(QColor("#ffd54f") if tpl == "certificate" else accent, 1.3))
        p.drawRoundedRect(panel, 10, 10)

        p.setPen(QColor("#ffd54f") if tpl in ("certificate", "rpg_card", "breaking_news") else QColor("#ffffff"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        head_str = title if tpl in ("bsod_humor", "certificate", "rpg_card") else top
        p.drawText(panel.adjusted(8, 8, -8, -96), Qt.AlignCenter | Qt.TextWordWrap, head_str[:92])

        p.setPen(QPen(sec, 1.2))
        p.drawLine(QPointF(panel.x() + 18, panel.y() + 94), QPointF(panel.right() - 18, panel.y() + 94))

        body_str = f"{top}\n{bottom}" if tpl in ("bsod_humor", "rpg_card") else bottom
        p.setPen(QColor("#e8f7ee"))
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.drawText(panel.adjusted(8, 100, -8, -8), Qt.AlignCenter | Qt.TextWordWrap, body_str[:128])

    p.end()
    return img


def generate_all(preview_out: Path | None = None) -> dict:
    app = QApplication.instance() or QApplication(sys.argv)
    _ = app
    art_dir = DESKTOP_DIR / "assets" / "art"
    summary: dict[str, dict] = {}
    samples: list[tuple[str, QImage]] = []

    for pid in BUILTIN_CHARACTER_IDS:
        parts = load_rig_parts(pid, art_dir=art_dir)
        fallback_pm = load_pet_art(pid, art_dir=art_dir, size=240)
        plan = character_image_plan(pid, per_folder=10)
        desk_memes = DESKTOP_DIR / "pets" / pid / "memes"
        and_memes = ROOT / "android" / "pets" / pid / "memes"
        if desk_memes.exists():
            shutil.rmtree(desk_memes)
        if and_memes.exists():
            shutil.rmtree(and_memes)

        total_bytes = 0
        count = 0
        for idx, entry in enumerate(plan):
            img = render_meme_card_image(pid, entry, parts, fallback_pm)
            out_desk = desk_memes / entry["folder"] / entry["filename"]
            out_and = and_memes / entry["folder"] / entry["filename"]
            out_desk.parent.mkdir(parents=True, exist_ok=True)
            out_and.parent.mkdir(parents=True, exist_ok=True)
            ok = img.save(str(out_desk), "WEBP", 82)
            if not ok:
                raise RuntimeError(f"Falha ao salvar {out_desk}")
            shutil.copy2(out_desk, out_and)
            total_bytes += out_desk.stat().st_size
            count += 1
            if idx in (0, 22, 45, 89):
                samples.append((f"{pid} #{entry['seq']:03d}", img.copy()))
        summary[pid] = {"count": count, "bytes": total_bytes}

    if preview_out is not None and samples:
        cols = 4
        rows = (len(samples) + cols - 1) // cols
        pad = 10
        sheet = QImage(cols * (CARD_W + pad) + pad, rows * (CARD_H + pad) + pad, QImage.Format_ARGB32_Premultiplied)
        sheet.fill(QColor("#0a0f14"))
        sp = QPainter(sheet)
        for i, (_lbl, im) in enumerate(samples):
            r = i // cols
            c = i % cols
            sp.drawImage(pad + c * (CARD_W + pad), pad + r * (CARD_H + pad), im)
        sp.end()
        preview_out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(str(preview_out), "PNG")

    return summary


if __name__ == "__main__":
    prev = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    res = generate_all(preview_out=prev)
    tot_n = sum(v["count"] for v in res.values())
    tot_b = sum(v["bytes"] for v in res.values())
    for k, v in res.items():
        print(f"{k}: {v['count']} imagens ({v['bytes'] / 1024:.1f} KB)")
    print(f"TOTAL: {tot_n} imagens ({tot_b / (1024 * 1024):.2f} MB)")
