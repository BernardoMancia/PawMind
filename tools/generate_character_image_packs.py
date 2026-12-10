from __future__ import annotations

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
DESKTOP_DIR = ROOT / "desktop"
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication

from pawmind.body.furry_face import compute_fullbody_pose, draw_organic_fullbody_pet
from pawmind.body.pet_art import load_pet_art, load_rig_parts
from pawmind.core.character_memes import (
    BUILTIN_CHARACTER_IDS,
    character_image_plan,
)

CARD_W = 300
CARD_H = 300

_FOLDER_EMOTION_MAP = {
    "feliz": ("feliz", "joy_bounce", 0.55, False),
    "travesso": ("travesso", "wiggle_excite", 0.30, False),
    "curioso": ("curioso", "curious_tilt", 0.0, False),
    "empolgado": ("empolgado", "celebrate", 0.40, True),
    "inspirado": ("inspirado", "wave_hello", 0.25, True),
    "bravo": ("bravo", "", 0.0, False),
    "triste": ("triste", "", 0.0, False),
    "sarcastico": ("sarcastico", "curious_tilt", 0.0, False),
    "dormindo": ("dormindo", "", 0.0, False),
    "trabalho": ("observando", "wave_hello", 0.0, False),
}

_UNIVERSES: dict[str, dict] = {
    "luke": {
        "name": "LUKE",
        "os_tag": "LUKE://CYBER.OS",
        "bg_top": "#040612",
        "bg_bot": "#120826",
        "primary": "#00f0ff",
        "secondary": "#ff2a85",
        "tertiary": "#38ff7a",
        "glow": "#00e5ff",
        "scenes": (
            "cyber_skyline",
            "cyber_hud_window",
            "cyber_grid_horizon",
            "cyber_desk_terminal",
            "cyber_holo_clouds",
            "cyber_glitch_alert",
            "cyber_stasis_pod",
            "cyber_portal",
        ),
    },
    "palacio": {
        "name": "PALACIO",
        "os_tag": "XINOS-95.EXE",
        "bg_top": "#060c08",
        "bg_bot": "#181008",
        "primary": "#63e56f",
        "secondary": "#ffb300",
        "tertiary": "#ff6e40",
        "glow": "#63e56f",
        "scenes": (
            "palacio_window_90s",
            "palacio_tavern_dnd",
            "palacio_sunset_beach",
            "palacio_star_island",
            "palacio_gamer_desk",
            "palacio_arcade_crt",
        ),
    },
    "lupy": {
        "name": "LUPY",
        "os_tag": "SYNTH-140BPM",
        "bg_top": "#040814",
        "bg_bot": "#180a2e",
        "primary": "#00f0ff",
        "secondary": "#9c4dff",
        "tertiary": "#ff4081",
        "glow": "#00f0ff",
        "scenes": (
            "lupy_dj_booth",
            "lupy_synth_highway",
            "lupy_retro_player",
            "lupy_lofi_desk",
            "lupy_sound_island",
            "lupy_laser_club",
        ),
    },
    "dokkie": {
        "name": "DOKKIE",
        "os_tag": "GOODBOY.SYS",
        "bg_top": "#05101d",
        "bg_bot": "#0c2238",
        "primary": "#4fc3f7",
        "secondary": "#ffd54f",
        "tertiary": "#69f0ae",
        "glow": "#4fc3f7",
        "scenes": (
            "dokkie_aurora_sky",
            "dokkie_ice_window",
            "dokkie_star_park",
            "dokkie_cozy_cabin",
            "dokkie_frozen_lake",
            "dokkie_snow_globe",
        ),
    },
    "delphy": {
        "name": "DELPHY",
        "os_tag": "MAKER-CAD.3D",
        "bg_top": "#061015",
        "bg_bot": "#1c150c",
        "primary": "#18d8e6",
        "secondary": "#ffca28",
        "tertiary": "#ff8a65",
        "glow": "#18d8e6",
        "scenes": (
            "delphy_3d_printer",
            "delphy_blueprint_cad",
            "delphy_patisserie",
            "delphy_maker_desk",
            "delphy_terrace_night",
            "delphy_oven_alert",
        ),
    },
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


def _pick_scene(pet_id: str, folder: str, seq: int) -> str:
    if pet_id == "luke":
        pref = {
            "feliz": ("cyber_hud_window", "cyber_holo_clouds", "cyber_skyline"),
            "empolgado": ("cyber_portal", "cyber_skyline", "cyber_grid_horizon"),
            "travesso": ("cyber_glitch_alert", "cyber_hud_window", "cyber_skyline"),
            "curioso": ("cyber_hud_window", "cyber_portal", "cyber_grid_horizon"),
            "inspirado": ("cyber_holo_clouds", "cyber_grid_horizon", "cyber_portal"),
            "bravo": ("cyber_glitch_alert", "cyber_skyline"),
            "sarcastico": ("cyber_glitch_alert", "cyber_hud_window"),
            "triste": ("cyber_desk_terminal", "cyber_stasis_pod", "cyber_grid_horizon"),
            "dormindo": ("cyber_stasis_pod", "cyber_holo_clouds"),
            "trabalho": ("cyber_desk_terminal", "cyber_hud_window"),
        }
    elif pet_id == "palacio":
        pref = {
            "feliz": ("palacio_window_90s", "palacio_sunset_beach", "palacio_tavern_dnd"),
            "empolgado": ("palacio_arcade_crt", "palacio_tavern_dnd", "palacio_sunset_beach"),
            "travesso": ("palacio_window_90s", "palacio_arcade_crt"),
            "curioso": ("palacio_window_90s", "palacio_tavern_dnd"),
            "inspirado": ("palacio_sunset_beach", "palacio_tavern_dnd"),
            "bravo": ("palacio_arcade_crt", "palacio_window_90s"),
            "sarcastico": ("palacio_window_90s", "palacio_gamer_desk"),
            "triste": ("palacio_star_island", "palacio_gamer_desk"),
            "dormindo": ("palacio_star_island", "palacio_sunset_beach"),
            "trabalho": ("palacio_gamer_desk", "palacio_window_90s"),
        }
    elif pet_id == "lupy":
        pref = {
            "feliz": ("lupy_retro_player", "lupy_dj_booth", "lupy_laser_club"),
            "empolgado": ("lupy_laser_club", "lupy_dj_booth", "lupy_synth_highway"),
            "travesso": ("lupy_retro_player", "lupy_laser_club"),
            "curioso": ("lupy_synth_highway", "lupy_retro_player"),
            "inspirado": ("lupy_dj_booth", "lupy_synth_highway"),
            "bravo": ("lupy_laser_club", "lupy_retro_player"),
            "sarcastico": ("lupy_retro_player", "lupy_lofi_desk"),
            "triste": ("lupy_lofi_desk", "lupy_sound_island"),
            "dormindo": ("lupy_sound_island", "lupy_lofi_desk"),
            "trabalho": ("lupy_lofi_desk", "lupy_dj_booth"),
        }
    elif pet_id == "dokkie":
        pref = {
            "feliz": ("dokkie_aurora_sky", "dokkie_ice_window", "dokkie_star_park"),
            "empolgado": ("dokkie_star_park", "dokkie_aurora_sky", "dokkie_snow_globe"),
            "travesso": ("dokkie_ice_window", "dokkie_star_park"),
            "curioso": ("dokkie_aurora_sky", "dokkie_snow_globe"),
            "inspirado": ("dokkie_aurora_sky", "dokkie_cozy_cabin"),
            "bravo": ("dokkie_ice_window", "dokkie_snow_globe"),
            "sarcastico": ("dokkie_ice_window", "dokkie_cozy_cabin"),
            "triste": ("dokkie_frozen_lake", "dokkie_cozy_cabin"),
            "dormindo": ("dokkie_cozy_cabin", "dokkie_frozen_lake"),
            "trabalho": ("dokkie_cozy_cabin", "dokkie_ice_window"),
        }
    else:
        pref = {
            "feliz": ("delphy_blueprint_cad", "delphy_patisserie", "delphy_3d_printer"),
            "empolgado": ("delphy_3d_printer", "delphy_patisserie"),
            "travesso": ("delphy_oven_alert", "delphy_blueprint_cad"),
            "curioso": ("delphy_3d_printer", "delphy_blueprint_cad"),
            "inspirado": ("delphy_patisserie", "delphy_3d_printer"),
            "bravo": ("delphy_oven_alert", "delphy_blueprint_cad"),
            "sarcastico": ("delphy_oven_alert", "delphy_maker_desk"),
            "triste": ("delphy_maker_desk", "delphy_terrace_night"),
            "dormindo": ("delphy_terrace_night", "delphy_patisserie"),
            "trabalho": ("delphy_maker_desk", "delphy_3d_printer"),
        }
    opts = pref.get(folder, _UNIVERSES[pet_id]["scenes"])
    return opts[seq % len(opts)]


def _draw_dither_strip(p: QPainter, x: float, y: float, w: float, h: float, col: QColor, step: int = 4):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    ix0, iy0 = int(x), int(y)
    ix1, iy1 = int(x + w), int(y + h)
    for py in range(iy0, iy1, step):
        row_off = (step // 2) if ((py // step) % 2 == 1) else 0
        for px in range(ix0 + row_off, ix1, step):
            p.drawRect(px, py, max(1, step // 2), max(1, step // 2))
    p.restore()


def _draw_stars(p: QPainter, seq: int, col: QColor, y_max: float = 165.0, count: int = 26):
    p.save()
    p.setPen(Qt.NoPen)
    for k in range(count):
        sx = 14.0 + ((seq * 37 + k * 61) % (CARD_W - 28))
        sy = 14.0 + ((seq * 23 + k * 43) % max(20, int(y_max - 18)))
        c = QColor(col)
        c.setAlpha(110 + ((k * 31 + seq * 13) % 135))
        p.setBrush(c)
        r = 1.1 if k % 4 else 2.2
        p.drawRect(QRectF(sx, sy, r * 2.0, r * 2.0))
    cx = CARD_W * 0.5 + (((seq % 5) - 2) * 26.0)
    cy = min(y_max - 16.0, 114.0)
    p.setBrush(QColor(255, 255, 255, 235))
    p.drawRect(QRectF(cx - 1.5, cy - 6.0, 3.0, 12.0))
    p.drawRect(QRectF(cx - 6.0, cy - 1.5, 12.0, 3.0))
    p.restore()


def _draw_pixel_heart(p: QPainter, cx: float, cy: float, size: float, col: QColor):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    u = size / 5.0
    pts = (
        (-2, -1), (-1, -2), (1, -2), (2, -1),
        (-2, 0), (-1, 0), (0, -1), (0, 0), (1, 0), (2, 0),
        (-1, 1), (0, 1), (1, 1),
        (0, 2),
    )
    for gx, gy in pts:
        p.drawRect(QRectF(cx + gx * u, cy + gy * u, u + 0.3, u + 0.3))
    p.restore()


def _draw_pixel_sparkle(p: QPainter, cx: float, cy: float, size: float, col: QColor):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(col)
    p.drawRect(QRectF(cx - 1.2, cy - size, 2.4, size * 2.0))
    p.drawRect(QRectF(cx - size, cy - 1.2, size * 2.0, 2.4))
    p.restore()


def _draw_retro_window_frame(p: QPainter, col: QColor, sec: QColor, title_tag: str, cyber: bool = False):
    p.save()
    p.setBrush(QColor("#060a0d"))
    p.setPen(QPen(col, 3.0))
    if cyber:
        poly = QPolygonF([
            QPointF(16, 12), QPointF(CARD_W - 26, 12), QPointF(CARD_W - 12, 26),
            QPointF(CARD_W - 12, CARD_H - 16), QPointF(26, CARD_H - 16), QPointF(12, CARD_H - 30),
            QPointF(12, 26),
        ])
        p.drawPolygon(poly)
        p.setBrush(QColor(col.red(), col.green(), col.blue(), 42))
        p.drawRect(QRectF(14, 14, CARD_W - 38, 22))
        p.setPen(QPen(sec, 2.0))
        p.drawLine(QPointF(16, 36), QPointF(CARD_W - 14, 36))
        p.setPen(col)
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.drawText(QRectF(22, 15, 175, 20), Qt.AlignVCenter | Qt.AlignLeft, title_tag)
        for i, bx in enumerate((CARD_W - 64, CARD_W - 48, CARD_W - 32)):
            p.setPen(QPen(sec if i == 2 else col, 1.5))
            p.setBrush(QColor("#080c16"))
            p.drawRect(QRectF(bx, 18, 12, 12))
    else:
        p.drawRect(QRectF(12, 12, CARD_W - 24, CARD_H - 24))
        p.setBrush(col)
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(12, 12, CARD_W - 24, 24))
        _draw_dither_strip(p, 15, 15, 48, 18, QColor("#060a0d"), step=4)
        p.setPen(QColor("#060a0d"))
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.drawText(QRectF(68, 14, 145, 20), Qt.AlignVCenter | Qt.AlignLeft, title_tag)
        for sym, bx in (("−", CARD_W - 64), ("□", CARD_W - 48), ("×", CARD_W - 32)):
            p.setBrush(QColor("#060a0d"))
            p.setPen(QPen(col, 1.2))
            p.drawRect(QRectF(bx, 17, 13, 13))
            p.setPen(col)
            p.setFont(QFont("Consolas", 8, QFont.Bold))
            p.drawText(QRectF(bx, 16, 13, 14), Qt.AlignCenter, sym)
    _draw_dither_strip(p, 14, CARD_H - 26, CARD_W - 28, 12, QColor(col.red(), col.green(), col.blue(), 130), step=4)
    p.restore()


def _draw_speech_bubble_box(p: QPainter, rect: QRectF, border: QColor, fill: QColor, tail_x: float, cyber: bool = False):
    p.save()
    p.setBrush(fill)
    p.setPen(QPen(border, 2.8))
    if cyber:
        x0, y0, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        c = 10.0
        poly = QPolygonF([
            QPointF(x0 + c, y0), QPointF(x0 + w - c, y0), QPointF(x0 + w, y0 + c),
            QPointF(x0 + w, y0 + h - c), QPointF(x0 + w - c, y0 + h),
            QPointF(tail_x + 14, y0 + h), QPointF(tail_x, y0 + h + 16), QPointF(tail_x - 2, y0 + h),
            QPointF(x0 + c, y0 + h), QPointF(x0, y0 + h - c), QPointF(x0, y0 + c),
        ])
        p.drawPolygon(poly)
    else:
        path = QPainterPath()
        path.addRoundedRect(rect, 11.0, 11.0)
        p.drawPath(path)
        tri = QPolygonF([
            QPointF(tail_x - 8, rect.bottom() - 2),
            QPointF(tail_x + 12, rect.bottom() - 2),
            QPointF(tail_x - 2, rect.bottom() + 16),
        ])
        p.setPen(Qt.NoPen)
        p.drawPolygon(tri)
        p.setPen(QPen(border, 2.8))
        p.drawLine(QPointF(tail_x - 8, rect.bottom()), QPointF(tail_x - 2, rect.bottom() + 16))
        p.drawLine(QPointF(tail_x + 12, rect.bottom()), QPointF(tail_x - 2, rect.bottom() + 16))
    p.restore()


def _draw_steaming_mug(p: QPainter, x: float, y: float, accent: QColor):
    p.save()
    p.setPen(QPen(accent, 2.0))
    p.setBrush(QColor("#0a1216"))
    p.drawRoundedRect(QRectF(x, y, 30, 34), 4, 4)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(x + 24, y + 6, 13, 20), -90 * 16, 180 * 16)
    p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 175), 1.8))
    for dx in (8, 16, 23):
        path = QPainterPath()
        path.moveTo(x + dx, y - 4)
        path.cubicTo(x + dx - 4, y - 12, x + dx + 4, y - 18, x + dx - 1, y - 26)
        p.drawPath(path)
    p.restore()


def _draw_book_stack(p: QPainter, x: float, y: float, col: QColor, sec: QColor):
    p.save()
    for idx, (bw, bh, off_x) in enumerate(((52, 13, 4), (56, 13, 0), (50, 13, 6))):
        by = y - idx * 13
        p.setBrush(QColor("#0d171c") if idx % 2 == 0 else QColor("#121f26"))
        p.setPen(QPen(sec if idx == 1 else col, 1.8))
        p.drawRect(QRectF(x + off_x, by, bw, bh))
        p.setPen(QPen(QColor(255, 255, 255, 110), 1.0))
        p.drawLine(QPointF(x + off_x + 6, by + 6), QPointF(x + off_x + bw - 6, by + 6))
    p.restore()


def _draw_scene_bg(p: QPainter, pet_id: str, scene: str, seq: int) -> dict:
    uni = _UNIVERSES[pet_id]
    pri = QColor(uni["primary"])
    sec = QColor(uni["secondary"])
    ter = QColor(uni["tertiary"])
    w, h = float(CARD_W), float(CARD_H)

    grad = QLinearGradient(0, 0, 0, h)
    grad.setColorAt(0.0, QColor(uni["bg_top"]))
    grad.setColorAt(1.0, QColor(uni["bg_bot"]))
    p.setPen(Qt.NoPen)
    p.setBrush(grad)
    p.drawRect(QRectF(0, 0, w, h))

    layout = {
        "text_rect": QRectF(18, 14, w - 36, 98),
        "mascot_x": w * 0.5,
        "mascot_y": 212.0,
        "mascot_scale": 1.02,
        "fg_desk": False,
        "cyber_glitch": False,
    }

    if scene == "cyber_skyline":
        _draw_stars(p, seq, pri, y_max=135.0, count=24)
        glow_h = QLinearGradient(0, 110, 0, 250)
        glow_h.setColorAt(0.0, QColor(255, 42, 133, 0))
        glow_h.setColorAt(0.65, QColor(255, 42, 133, 55))
        glow_h.setColorAt(1.0, QColor(0, 240, 255, 85))
        p.setBrush(glow_h)
        p.drawRect(QRectF(0, 110, w, 150))
        buildings = ((8, 150, 38), (44, 128, 34), (78, 165, 36), (186, 158, 34), (218, 124, 38), (254, 146, 42))
        for bx, by, bw in buildings:
            p.setBrush(QColor("#07091a"))
            p.setPen(QPen(QColor(pri.red(), pri.green(), pri.blue(), 130), 1.4))
            p.drawRect(QRectF(bx, by, bw, h - by))
            p.setPen(Qt.NoPen)
            for wy in range(by + 10, int(h - 36), 12):
                for wx in range(bx + 6, bx + bw - 8, 9):
                    if (wx + wy + seq * 7) % 3 != 0:
                        wc = sec if (wx + wy) % 2 == 0 else pri
                        p.setBrush(QColor(wc.red(), wc.green(), wc.blue(), 170))
                        p.drawRect(QRectF(wx, wy, 4.5, 6.0))
        p.setBrush(QColor("#140928"))
        p.setPen(QPen(sec, 2.0))
        p.drawRect(QRectF(236, 138, 16, 48))
        p.setPen(QPen(pri, 2.0))
        p.drawRect(QRectF(26, 164, 14, 42))
        p.setPen(QPen(QColor(0, 240, 255, 90), 1.2))
        for r in range(18):
            rx = (seq * 29 + r * 23) % int(w)
            ry = 95 + ((r * 37 + seq * 11) % 165)
            p.drawLine(QPointF(rx, ry), QPointF(rx - 5, ry + 14))
        p.setBrush(QColor("#0a0d22"))
        p.setPen(QPen(pri, 2.4))
        p.drawRect(QRectF(0, 252, w, 48))
        p.setPen(QPen(sec, 1.4))
        p.drawLine(QPointF(0, 260), QPointF(w, 260))
        layout["mascot_y"] = 204.0
        layout["mascot_scale"] = 1.04

    elif scene == "cyber_hud_window":
        _draw_retro_window_frame(p, pri, sec, uni["os_tag"], cyber=True)
        bub = QRectF(26, 44, w - 52, 86)
        _draw_speech_bubble_box(p, bub, sec if seq % 2 else pri, QColor("#070c1c"), tail_x=166.0, cyber=True)
        _draw_pixel_heart(p, 246, 168, 14, sec)
        _draw_pixel_heart(p, 264, 194, 11, pri)
        _draw_pixel_sparkle(p, 46, 174, 7, ter)
        _draw_pixel_sparkle(p, 62, 224, 5, sec)
        layout["text_rect"] = bub.adjusted(10, 6, -10, -6)
        layout["mascot_x"] = 144.0
        layout["mascot_y"] = 224.0
        layout["mascot_scale"] = 0.90

    elif scene == "cyber_grid_horizon":
        _draw_stars(p, seq, pri, y_max=150.0, count=30)
        moon_g = QRadialGradient(150, 145, 58)
        moon_g.setColorAt(0.0, QColor(255, 42, 133, 210))
        moon_g.setColorAt(0.55, QColor(0, 240, 255, 110))
        moon_g.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(moon_g)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(150, 145), 58, 58)
        p.setBrush(QColor("#070618"))
        p.drawRect(QRectF(0, 172, w, h - 172))
        p.setPen(QPen(sec, 1.4))
        p.drawLine(QPointF(0, 172), QPointF(w, 172))
        for i in range(1, 9):
            gy = 172 + (i * i) * 2.0
            p.setPen(QPen(QColor(0, 240, 255, 70 + i * 18), 1.2))
            p.drawLine(QPointF(0, gy), QPointF(w, gy))
        for k in range(-6, 7):
            p.setPen(QPen(QColor(255, 42, 133, 120), 1.2))
            p.drawLine(QPointF(150 + k * 14, 172), QPointF(150 + k * 54, h))
        layout["mascot_y"] = 208.0
        layout["mascot_scale"] = 1.02

    elif scene == "cyber_desk_terminal":
        _draw_retro_window_frame(p, pri, sec, "SYS://TERM_01", cyber=True)
        p.setBrush(ter)
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(28, 124, 9, 18))
        p.drawRect(QRectF(40, 138, 12, 4))
        p.setBrush(QColor("#080c1c"))
        p.setPen(QPen(pri, 2.0))
        p.drawRect(QRectF(12, 232, w - 24, 54))
        _draw_steaming_mug(p, 26, 200, sec)
        _draw_book_stack(p, 224, 220, pri, sec)
        layout["text_rect"] = QRectF(24, 44, w - 48, 80)
        layout["mascot_y"] = 206.0
        layout["mascot_scale"] = 0.96
        layout["fg_desk"] = True

    elif scene == "cyber_holo_clouds":
        _draw_stars(p, seq, sec, y_max=170.0, count=28)
        for cx, cy, rx, ry, col in (
            (55, 228, 66, 28, pri), (150, 244, 88, 34, sec), (248, 226, 68, 28, pri),
            (85, 258, 72, 26, sec), (218, 260, 74, 26, ter),
        ):
            cg = QRadialGradient(cx, cy, rx)
            cg.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), 135))
            cg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
            p.setBrush(cg)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, cy), rx, ry)
        _draw_pixel_heart(p, 48, 152, 13, sec)
        _draw_pixel_sparkle(p, 248, 146, 8, pri)
        _draw_pixel_sparkle(p, 62, 194, 6, ter)
        layout["mascot_y"] = 204.0
        layout["mascot_scale"] = 1.04

    elif scene == "cyber_glitch_alert":
        p.setBrush(QColor("#0b0516"))
        p.drawRect(QRectF(0, 0, w, h))
        p.setPen(QPen(QColor(255, 42, 133, 190), 3.0))
        p.drawRect(QRectF(14, 14, w - 28, h - 28))
        p.setPen(QPen(QColor(0, 240, 255, 160), 2.0))
        p.drawRect(QRectF(10, 10, w - 28, h - 28))
        for k in range(8):
            gy = 24 + ((k * 37 + seq * 19) % 240)
            gw = 36 + ((k * 29) % 85)
            gx = 16 if k % 2 == 0 else w - gw - 16
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 42, 133, 60) if k % 2 else QColor(0, 240, 255, 55))
            p.drawRect(QRectF(gx, gy, gw, 5))
        p.setBrush(sec)
        p.drawRect(QRectF(18, 18, w - 36, 22))
        p.setPen(QColor("#ffffff"))
        p.setFont(QFont("Consolas", 9, QFont.Bold))
        p.drawText(QRectF(22, 18, w - 44, 22), Qt.AlignCenter, "⚠ CYBER ALERT // LUKE.SYS")
        layout["text_rect"] = QRectF(22, 46, w - 44, 82)
        layout["mascot_y"] = 212.0
        layout["mascot_scale"] = 1.0
        layout["cyber_glitch"] = True

    elif scene == "cyber_stasis_pod":
        _draw_stars(p, seq, pri, y_max=150.0, count=22)
        pod_g = QRadialGradient(150, 205, 96)
        pod_g.setColorAt(0.0, QColor(0, 240, 255, 90))
        pod_g.setColorAt(0.65, QColor(255, 42, 133, 40))
        pod_g.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(pod_g)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(150, 205), 96, 86)
        p.setPen(QPen(pri, 2.2))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(66, 126, 168, 148), 44, 44)
        p.setPen(QPen(sec, 1.6))
        p.drawLine(QPointF(24, 272), QPointF(w - 24, 272))
        layout["mascot_y"] = 218.0
        layout["mascot_scale"] = 0.90

    elif scene == "cyber_portal":
        _draw_stars(p, seq, pri, y_max=220.0, count=26)
        for rad, col, wid in ((88, sec, 3.0), (70, pri, 2.5), (52, ter, 2.0)):
            p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 175), wid))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(150, 206), rad, rad * 0.78)
        layout["mascot_y"] = 208.0
        layout["mascot_scale"] = 1.02

    elif scene in ("palacio_window_90s", "dokkie_ice_window", "delphy_blueprint_cad", "lupy_retro_player"):
        _draw_retro_window_frame(p, pri, sec, uni["os_tag"], cyber=False)
        if scene == "delphy_blueprint_cad":
            p.setPen(QPen(QColor(24, 216, 230, 38), 1.0))
            for gx in range(20, int(w - 16), 16):
                p.drawLine(QPointF(gx, 40), QPointF(gx, h - 26))
            for gy in range(44, int(h - 24), 16):
                p.drawLine(QPointF(16, gy), QPointF(w - 16, gy))
        elif scene == "lupy_retro_player":
            p.setPen(QPen(sec, 2.0))
            for i in range(18):
                bx = 24 + i * 14
                bh = 12 + ((i * 19 + seq * 13) % 36)
                p.setBrush(QColor(pri.red(), pri.green(), pri.blue(), 70) if i % 2 == 0 else QColor(sec.red(), sec.green(), sec.blue(), 70))
                p.drawRect(QRectF(bx, h - 30 - bh, 8, bh))
        bub = QRectF(26, 44, w - 52, 84)
        _draw_speech_bubble_box(p, bub, pri, QColor("#050908"), tail_x=170.0, cyber=False)
        _draw_pixel_heart(p, 242, 168, 14, sec if pet_id == "dokkie" else pri)
        _draw_pixel_heart(p, 258, 198, 11, ter)
        _draw_pixel_sparkle(p, 44, 174, 7, pri)
        _draw_pixel_sparkle(p, 58, 224, 6, sec)
        layout["text_rect"] = bub.adjusted(10, 6, -10, -6)
        layout["mascot_x"] = 146.0
        layout["mascot_y"] = 224.0
        layout["mascot_scale"] = 0.90

    elif scene in ("palacio_gamer_desk", "lupy_lofi_desk", "dokkie_cozy_cabin", "delphy_maker_desk"):
        _draw_retro_window_frame(p, pri, sec, uni["os_tag"], cyber=False)
        p.setBrush(pri)
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(28, 126, 9, 18))
        p.drawRect(QRectF(40, 140, 12, 4))
        p.setBrush(QColor("#0a1410") if pet_id == "palacio" else QColor("#0b131d"))
        p.setPen(QPen(pri, 2.0))
        p.drawRect(QRectF(12, 232, w - 24, 54))
        _draw_steaming_mug(p, 26, 200, sec if pet_id != "palacio" else pri)
        _draw_book_stack(p, 224, 220, pri, sec)
        layout["text_rect"] = QRectF(24, 44, w - 48, 80)
        layout["mascot_y"] = 206.0
        layout["mascot_scale"] = 0.96
        layout["fg_desk"] = True

    elif scene in ("palacio_star_island", "lupy_sound_island", "dokkie_frozen_lake", "delphy_terrace_night"):
        _draw_stars(p, seq, pri, y_max=165.0, count=28)
        p.setBrush(QColor(pri.red(), pri.green(), pri.blue(), 30))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(150, 236), 88, 24)
        p.setBrush(QColor("#0b1812") if pet_id == "palacio" else QColor("#0e1c28"))
        p.setPen(QPen(pri, 2.2))
        p.drawEllipse(QPointF(150, 246), 70, 20)
        p.setPen(QPen(QColor(pri.red(), pri.green(), pri.blue(), 130), 1.6))
        for ry in range(268, int(h - 4), 7):
            span = max(18, 92 - (ry - 266) * 2)
            p.drawLine(QPointF(150 - span, ry), QPointF(150 + span, ry))
        layout["mascot_y"] = 198.0
        layout["mascot_scale"] = 0.98

    elif scene == "palacio_tavern_dnd":
        _draw_stars(p, seq, sec, y_max=120.0, count=14)
        warm = QRadialGradient(150, 205, 115)
        warm.setColorAt(0.0, QColor(255, 179, 0, 95))
        warm.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(warm)
        p.drawEllipse(QPointF(150, 205), 115, 105)
        p.setBrush(QColor("#24150a"))
        p.setPen(QPen(sec, 2.0))
        p.drawRect(QRectF(0, 236, w, 64))
        d20 = QPolygonF([
            QPointF(48, 202), QPointF(68, 214), QPointF(64, 238), QPointF(32, 238), QPointF(28, 214),
        ])
        p.setBrush(QColor("#14361d"))
        p.setPen(QPen(pri, 2.0))
        p.drawPolygon(d20)
        p.setPen(QColor("#ffffff"))
        p.setFont(QFont("Consolas", 9, QFont.Bold))
        p.drawText(QRectF(28, 208, 40, 26), Qt.AlignCenter, "20")
        slice_p = QPolygonF([QPointF(236, 206), QPointF(274, 234), QPointF(224, 240)])
        p.setBrush(QColor("#ffd54f"))
        p.setPen(QPen(QColor("#d84315"), 2.0))
        p.drawPolygon(slice_p)
        p.setBrush(QColor("#e53935"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(244, 224), 4, 4)
        p.drawEllipse(QPointF(254, 231), 3.5, 3.5)
        layout["mascot_y"] = 202.0
        layout["mascot_scale"] = 1.0

    elif scene == "palacio_sunset_beach":
        sg = QLinearGradient(0, 0, 0, 210)
        sg.setColorAt(0.0, QColor("#12081c"))
        sg.setColorAt(0.55, QColor("#4a192c"))
        sg.setColorAt(1.0, QColor("#ff6e40"))
        p.setBrush(sg)
        p.drawRect(QRectF(0, 0, w, 215))
        _draw_stars(p, seq, sec, y_max=115.0, count=16)
        p.setBrush(QColor("#ffd54f"))
        p.drawEllipse(QPointF(150, 178), 48, 48)
        p.setBrush(QColor("#0a1929"))
        p.drawRect(QRectF(0, 210, w, 90))
        p.setPen(QPen(QColor("#ffab40"), 2.0))
        for ry in range(218, 290, 9):
            span = max(16, 72 - (ry - 218) * 0.7)
            p.drawLine(QPointF(150 - span, ry), QPointF(150 + span, ry))
        layout["mascot_y"] = 208.0
        layout["mascot_scale"] = 1.02

    elif scene == "palacio_arcade_crt":
        p.setPen(QPen(sec, 3.5))
        p.setBrush(QColor("#090f0c"))
        p.drawRoundedRect(QRectF(12, 12, w - 24, h - 24), 16, 16)
        p.setPen(QPen(pri, 2.0))
        p.drawRoundedRect(QRectF(18, 18, w - 36, h - 36), 12, 12)
        _draw_pixel_sparkle(p, 46, 170, 8, sec)
        _draw_pixel_sparkle(p, 254, 170, 8, pri)
        layout["mascot_y"] = 208.0
        layout["mascot_scale"] = 1.02

    elif scene in ("lupy_dj_booth", "lupy_laser_club"):
        _draw_stars(p, seq, pri, y_max=135.0, count=18)
        for bx in range(18, int(w - 18), 18):
            bh = 24 + ((bx * 7 + seq * 23) % 72)
            col = pri if (bx // 18) % 2 == 0 else sec
            p.setBrush(QColor(col.red(), col.green(), col.blue(), 110))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(bx, 240 - bh, 11, bh))
        p.setPen(QPen(QColor(255, 64, 129, 110), 2.0))
        p.drawLine(QPointF(0, 120), QPointF(150, 240))
        p.drawLine(QPointF(w, 120), QPointF(150, 240))
        p.setBrush(QColor("#0b1024"))
        p.setPen(QPen(pri, 2.2))
        p.drawRect(QRectF(12, 240, w - 24, 48))
        p.setBrush(QColor("#141a33"))
        p.drawEllipse(QPointF(56, 264), 16, 16)
        p.drawEllipse(QPointF(244, 264), 16, 16)
        layout["mascot_y"] = 200.0
        layout["mascot_scale"] = 1.0

    elif scene == "lupy_synth_highway":
        _draw_stars(p, seq, pri, y_max=150.0, count=24)
        sun_g = QLinearGradient(150, 112, 150, 184)
        sun_g.setColorAt(0.0, pri)
        sun_g.setColorAt(1.0, ter)
        p.setBrush(sun_g)
        p.drawEllipse(QPointF(150, 156), 46, 46)
        p.setBrush(QColor("#060918"))
        p.drawRect(QRectF(0, 180, w, h - 180))
        for i in range(1, 8):
            gy = 180 + i * i * 2.2
            p.setPen(QPen(QColor(0, 240, 255, 80 + i * 20), 1.3))
            p.drawLine(QPointF(0, gy), QPointF(w, gy))
        for k in range(-5, 6):
            p.setPen(QPen(QColor(156, 77, 255, 135), 1.3))
            p.drawLine(QPointF(150 + k * 14, 180), QPointF(150 + k * 54, h))
        layout["mascot_y"] = 208.0
        layout["mascot_scale"] = 1.02

    elif scene == "dokkie_aurora_sky":
        _draw_stars(p, seq, QColor("#ffffff"), y_max=160.0, count=26)
        for band_y, col in ((118, ter), (138, pri), (156, sec)):
            path = QPainterPath()
            path.moveTo(0, band_y)
            path.cubicTo(85, band_y - 26, 215, band_y + 24, w, band_y - 12)
            p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 115), 14.0, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e3f2fd"))
        p.drawEllipse(QPointF(150, 294), 210, 62)
        for tx in (34, 68, 232, 266):
            tree = QPolygonF([QPointF(tx, 198), QPointF(tx - 16, 252), QPointF(tx + 16, 252)])
            p.setBrush(QColor("#0d2838"))
            p.drawPolygon(tree)
        layout["mascot_y"] = 204.0
        layout["mascot_scale"] = 1.02

    elif scene in ("dokkie_star_park", "dokkie_snow_globe"):
        _draw_stars(p, seq, sec, y_max=165.0, count=24)
        p.setBrush(QColor("#0c2432"))
        p.drawEllipse(QPointF(150, 292), 200, 64)
        p.setBrush(QColor("#c6ff00"))
        p.setPen(QPen(QColor("#ffffff"), 1.6))
        p.drawEllipse(QPointF(248, 242), 12, 12)
        _draw_pixel_heart(p, 46, 178, 13, sec)
        _draw_pixel_sparkle(p, 252, 164, 7, pri)
        layout["mascot_y"] = 206.0
        layout["mascot_scale"] = 1.02

    elif scene == "delphy_3d_printer":
        p.setPen(QPen(QColor(24, 216, 230, 34), 1.0))
        for gx in range(0, int(w), 18):
            p.drawLine(QPointF(gx, 0), QPointF(gx, h))
        for gy in range(0, int(h), 18):
            p.drawLine(QPointF(0, gy), QPointF(w, gy))
        p.setPen(QPen(pri, 2.8))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(42, 132, 216, 146))
        p.setPen(QPen(sec, 2.2))
        p.drawLine(QPointF(42, 158), QPointF(258, 158))
        p.setBrush(QColor("#ffca28"))
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(206, 150, 18, 18))
        p.setBrush(QColor("#1c2b32"))
        p.setPen(QPen(ter, 2.2))
        p.drawRect(QRectF(56, 256, 188, 14))
        layout["mascot_y"] = 206.0
        layout["mascot_scale"] = 0.98

    elif scene == "delphy_patisserie":
        _draw_stars(p, seq, sec, y_max=115.0, count=14)
        p.setPen(QPen(sec, 1.5))
        p.drawLine(QPointF(10, 126), QPointF(w - 10, 126))
        for lx in range(28, int(w - 18), 34):
            p.setBrush(sec if (lx // 34) % 2 == 0 else ter)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(lx, 131), 4.5, 4.5)
        p.setBrush(QColor("#231914"))
        p.setPen(QPen(sec, 2.0))
        p.drawRect(QRectF(0, 238, w, 62))
        _draw_steaming_mug(p, 28, 204, sec)
        p.setBrush(QColor("#f6ebd5"))
        p.setPen(QPen(ter, 2.0))
        p.drawRoundedRect(QRectF(224, 212, 48, 28), 6, 6)
        p.setBrush(QColor("#ff80ab"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(248, 209), 5, 5)
        layout["mascot_y"] = 204.0
        layout["mascot_scale"] = 1.0

    elif scene == "delphy_oven_alert":
        p.setPen(QPen(sec, 3.0))
        p.setBrush(QColor("#11171b"))
        p.drawRect(QRectF(12, 12, w - 24, h - 24))
        p.setBrush(ter)
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(16, 16, w - 32, 22))
        p.setPen(QColor("#11171b"))
        p.setFont(QFont("Consolas", 9, QFont.Bold))
        p.drawText(QRectF(20, 16, w - 40, 22), Qt.AlignCenter, "▲ ALERTA BANCADA 3D / FORNO ▲")
        layout["text_rect"] = QRectF(22, 44, w - 44, 82)
        layout["mascot_y"] = 212.0
        layout["mascot_scale"] = 1.0

    return layout


def _draw_mascot_in_scene(
    p: QPainter,
    pet_id: str,
    parts: dict,
    fallback_pm,
    folder: str,
    seq: int,
    cx: float,
    cy: float,
    scale: float,
):
    emo, anim, blush, star_eyes = _FOLDER_EMOTION_MAP.get(folder, ("feliz", "wave_hello", 0.3, False))
    uni = _UNIVERSES[pet_id]
    glow_c = QColor(uni["glow"])

    glow = QRadialGradient(cx, cy - 6.0, 74.0 * scale)
    glow.setColorAt(0.0, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 110))
    glow.setColorAt(0.65, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 28))
    glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(cx, cy - 6.0), 74.0 * scale, 74.0 * scale)

    t_phase = (seq % 10) * 0.42
    gaze = (0.28 if seq % 3 == 0 else (-0.28 if seq % 3 == 1 else 0.0), -0.08 if folder != "triste" else 0.22)
    pose = compute_fullbody_pose(
        now=t_phase,
        walk_vx=0.0,
        walk_phase=0.0,
        grounded=True,
        emotion=emo,
        anim=anim,
        anim_prog=0.45,
        dancing=(folder == "empolgado" and seq % 2 == 0),
        gaze=gaze,
        carinho=(folder == "feliz" and seq % 2 == 0),
        speaking=(folder in ("travesso", "empolgado", "sarcastico") and seq % 3 == 0),
        sitting=(folder in ("dormindo", "triste", "trabalho")),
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
        carinho=(folder == "feliz" and seq % 2 == 0),
        wink_side=(1 if folder == "travesso" and seq % 2 == 0 else 0),
        blush=blush,
        star_eyes=star_eyes,
        speaking=(folder in ("travesso", "empolgado", "sarcastico") and seq % 3 == 0),
        speech_phase=0.65,
    )
    if folder == "triste":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e0f7fa"))
        p.drawRect(QRectF(11.0, -25.0, 2.8, 12.0))
        p.drawRect(QRectF(11.0, -10.0, 2.8, 3.5))
    elif folder == "dormindo":
        p.setPen(QColor(uni["primary"]))
        p.setFont(QFont("Consolas", 11, QFont.Bold))
        p.drawText(QRectF(30, -68, 42, 24), Qt.AlignCenter, "zZ")
    p.restore()


def _draw_impact_caption(p: QPainter, rect: QRectF, text: str, col: QColor, glitch_col: QColor | None = None):
    clean = " ".join(str(text or "").split()).upper()
    if not clean:
        return
    p.save()
    flags = Qt.AlignCenter | Qt.TextWordWrap
    r = rect.toRect()
    chosen_font = QFont("Consolas", 11, QFont.Black)
    for sz in (16, 15, 14, 13, 12, 11, 10, 9):
        f = QFont("Consolas", sz, QFont.Black)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 0.4)
        br = QFontMetrics(f).boundingRect(r, flags, clean)
        if br.height() <= r.height() and br.width() <= r.width() + 2:
            chosen_font = f
            break
    p.setFont(chosen_font)
    if glitch_col is not None:
        p.setPen(QColor(glitch_col.red(), glitch_col.green(), glitch_col.blue(), 190))
        p.drawText(rect.translated(2.0, 0.0), flags, clean)
        p.setPen(QColor(0, 240, 255, 190))
        p.drawText(rect.translated(-2.0, 0.0), flags, clean)
    p.setPen(QColor(0, 0, 0, 235))
    for ox, oy in ((-1.5, 0), (1.5, 0), (0, -1.5), (0, 2.0), (2.0, 2.0)):
        p.drawText(rect.translated(ox, oy), flags, clean)
    p.setPen(col)
    p.drawText(rect, flags, clean)
    p.restore()


def _draw_scanlines_and_frame(p: QPainter, pet_id: str):
    uni = _UNIVERSES[pet_id]
    pri = QColor(uni["primary"])
    sec = QColor(uni["secondary"])
    p.save()
    p.setPen(QPen(QColor(0, 0, 0, 34), 1.0))
    for y in range(0, CARD_H, 3):
        p.drawLine(0, y, CARD_W, y)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(pri.red(), pri.green(), pri.blue(), 220), 2.6))
    p.drawRect(QRectF(1.3, 1.3, CARD_W - 2.6, CARD_H - 2.6))
    if pet_id == "luke":
        p.setPen(QPen(sec, 2.2))
        p.drawLine(QPointF(2, 2), QPointF(26, 2))
        p.drawLine(QPointF(2, 2), QPointF(2, 26))
        p.drawLine(QPointF(CARD_W - 2, CARD_H - 2), QPointF(CARD_W - 26, CARD_H - 2))
        p.drawLine(QPointF(CARD_W - 2, CARD_H - 2), QPointF(CARD_W - 2, CARD_H - 26))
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

    uni = _UNIVERSES[pet_id]
    meme = entry["meme"]
    folder = entry["folder"]
    seq = int(entry["seq"])
    scene = _pick_scene(pet_id, folder, seq)

    top = _clean_text(meme.get("top", ""))
    bottom = _clean_text(meme.get("bottom", ""))
    title = _clean_text(meme.get("title", ""))
    if top and bottom:
        if len(top) + len(bottom) <= 74:
            caption = f"{top}\n{bottom}"
        else:
            caption = top if seq % 2 == 0 else bottom
    else:
        caption = top or bottom or title or uni["name"]

    layout = _draw_scene_bg(p, pet_id, scene, seq)
    _draw_mascot_in_scene(
        p,
        pet_id,
        parts,
        fallback_pm,
        folder,
        seq,
        layout["mascot_x"],
        layout["mascot_y"],
        layout["mascot_scale"],
    )
    if layout.get("fg_desk"):
        pri = QColor(uni["primary"])
        p.save()
        p.setPen(QPen(pri, 2.0))
        p.setBrush(QColor(8, 14, 18, 210))
        p.drawRect(QRectF(12, 258, CARD_W - 24, 28))
        p.restore()

    glitch_col = QColor(uni["secondary"]) if (pet_id == "luke" and (layout.get("cyber_glitch") or seq % 3 == 0)) else None
    _draw_impact_caption(p, layout["text_rect"], caption, QColor("#f5fbff"), glitch_col=glitch_col)
    _draw_scanlines_and_frame(p, pet_id)
    p.end()
    return img


def _ensure_fonts_loaded():
    win_fonts = Path("C:/Windows/Fonts")
    if win_fonts.is_dir():
        for fname in ("consolab.ttf", "consola.ttf", "ariblk.ttf", "segoeuib.ttf", "segoeui.ttf"):
            fp = win_fonts / fname
            if fp.is_file():
                QFontDatabase.addApplicationFont(str(fp))


def generate_all(clean: bool = True) -> dict[str, int]:
    app = QApplication.instance() or QApplication(["pawmind-gen-memes"])
    _ = app
    _ensure_fonts_loaded()
    art_dir = DESKTOP_DIR / "assets" / "art"
    android_pets_root = ROOT / "android" / "pets"
    counts: dict[str, int] = {}

    for pet_id in BUILTIN_CHARACTER_IDS:
        parts = load_rig_parts(pet_id, art_dir=art_dir)
        fallback_pm = load_pet_art(pet_id, art_dir=art_dir, size=256)
        plan = character_image_plan(pet_id)

        pet_memes_dir = DESKTOP_DIR / "pets" / pet_id / "memes"
        android_pet_dir = android_pets_root / pet_id / "memes"
        pet_memes_dir.mkdir(parents=True, exist_ok=True)
        android_pet_dir.mkdir(parents=True, exist_ok=True)
        expected_rel = {f"{e['folder']}/{e['filename']}" for e in plan}
        if clean:
            for base_d in (pet_memes_dir, android_pet_dir):
                for stale in list(base_d.rglob("*")):
                    if stale.is_file():
                        rel_key = stale.relative_to(base_d).as_posix()
                        if rel_key not in expected_rel:
                            try:
                                stale.unlink()
                            except OSError:
                                pass

        written = 0
        for entry in plan:
            rel_out = pet_memes_dir / entry["folder"] / entry["filename"]
            rel_out.parent.mkdir(parents=True, exist_ok=True)
            img = render_meme_card_image(pet_id, entry, parts, fallback_pm)
            ok = img.save(str(rel_out), "WEBP", 86)
            if not ok:
                raise RuntimeError(f"Falha ao salvar {rel_out}")
            and_out = android_pet_dir / entry["folder"] / entry["filename"]
            and_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rel_out, and_out)
            written += 1
        counts[pet_id] = written
    return counts


def main() -> int:
    counts = generate_all(clean=True)
    total = sum(counts.values())
    print(f"Generated {total} character meme images: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
