from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainterPath, QPen, QRadialGradient

FURRY_RIGS: dict[str, dict] = {
    "palacio": {
        "lx": -15.5,
        "rx": 15.5,
        "ey": -16.0,
        "ew": 17.5,
        "eh": 19.5,
        "brow_y": -28.0,
        "mouth_x": 0.0,
        "mouth_y": 6.6,
        "mouth_w": 11.4,
        "mouth_max_open": 6.2,
        "mask_y0": 1.4,
        "mask_mid_y": 3.3,
        "mask_y1": 13.0,
        "mask_rx_top": 16.6,
        "mask_rx_bot": 10.0,
        "philtrum_y0": 2.8,
        "muzzle_color": "#ece8dd",
        "has_open_base": False,
        "snout_top_y": None,
        "cheek_x": 28.0,
        "cheek_y": -3.0,
        "lid_color": "#58534e",
        "lid_ink": "#161412",
        "hat_y": -62.0,
        "glasses_y": -16.0,
        "collar_y": 28.0,
    },
    "lupy": {
        "lx": -14.5,
        "rx": 14.5,
        "ey": -12.0,
        "ew": 15.5,
        "eh": 17.5,
        "brow_y": -24.5,
        "mouth_x": 0.0,
        "mouth_y": 9.0,
        "mouth_w": 10.8,
        "mouth_max_open": 6.6,
        "mask_y0": 3.0,
        "mask_mid_y": 6.3,
        "mask_y1": 17.4,
        "mask_rx_top": 16.4,
        "mask_rx_bot": 8.6,
        "philtrum_y0": 5.8,
        "muzzle_color": "#ece9da",
        "has_open_base": True,
        "snout_top_y": None,
        "cheek_x": 26.5,
        "cheek_y": 2.0,
        "lid_color": "#b9bec1",
        "lid_ink": "#202830",
        "hat_y": -64.0,
        "glasses_y": -12.0,
        "collar_y": 31.0,
    },
    "dokkie": {
        "lx": -15.5,
        "rx": 15.5,
        "ey": -13.0,
        "ew": 16.5,
        "eh": 18.0,
        "brow_y": -25.5,
        "mouth_x": 0.0,
        "mouth_y": 13.4,
        "mouth_w": 13.4,
        "mouth_max_open": 9.4,
        "mask_y0": 4.2,
        "mask_mid_y": 9.6,
        "mask_y1": 26.8,
        "mask_rx_top": 21.4,
        "mask_rx_bot": 11.4,
        "philtrum_y0": 9.0,
        "muzzle_color": "#f8f7f2",
        "has_open_base": True,
        "snout_top_y": None,
        "cheek_x": 28.0,
        "cheek_y": 1.0,
        "lid_color": "#f7f6f0",
        "lid_ink": "#1d2733",
        "hat_y": -64.0,
        "glasses_y": -13.0,
        "collar_y": 34.0,
    },
    "delphy": {
        "lx": -15.5,
        "rx": 15.5,
        "ey": 1.0,
        "ew": 15.5,
        "eh": 16.0,
        "brow_y": -10.5,
        "mouth_x": 0.0,
        "mouth_y": 21.6,
        "mouth_w": 10.0,
        "mouth_max_open": 5.2,
        "mask_y0": 17.2,
        "mask_mid_y": 19.5,
        "mask_y1": 27.2,
        "mask_rx_top": 15.0,
        "mask_rx_bot": 8.6,
        "philtrum_y0": 19.0,
        "muzzle_color": "#f5ebd4",
        "has_open_base": False,
        "snout_top_y": None,
        "cheek_x": 27.5,
        "cheek_y": 11.5,
        "lid_color": "#60656b",
        "lid_ink": "#1c1f24",
        "hat_y": -68.0,
        "glasses_y": 1.0,
        "collar_y": 37.0,
    },
    "luke": {
        "lx": -14.5,
        "rx": 14.5,
        "ey": -14.0,
        "ew": 17.5,
        "eh": 19.5,
        "brow_y": -26.5,
        "mouth_x": 0.0,
        "mouth_y": 9.4,
        "mouth_w": 9.0,
        "mouth_max_open": 5.3,
        "mask_y0": 8.6,
        "mask_y1": 16.0,
        "mask_rx_top": 8.4,
        "mask_rx_bot": 7.2,
        "philtrum_y0": None,
        "muzzle_color": "#e9f6fc",
        "has_open_base": True,
        "snout_top_y": 8.6,
        "snout_color": "#39b8f2",
        "cheek_x": 27.0,
        "cheek_y": -1.0,
        "lid_color": "#39b9f3",
        "lid_ink": "#173042",
        "hat_y": -65.0,
        "glasses_y": -14.0,
        "collar_y": 29.0,
    },
}

DEFAULT_FURRY_RIG: dict = {
    "lx": -16.0,
    "rx": 16.0,
    "ey": -10.0,
    "ew": 16.0,
    "eh": 17.5,
    "brow_y": -22.5,
    "mouth_x": 0.0,
    "mouth_y": 13.5,
    "mouth_w": 10.2,
    "mouth_max_open": 6.4,
    "mask_y0": 10.5,
    "mask_y1": 22.5,
    "mask_rx_top": 13.0,
    "mask_rx_bot": 9.5,
    "muzzle_color": "#f5efe6",
    "has_open_base": False,
    "snout_top_y": None,
    "cheek_x": 28.0,
    "cheek_y": 3.0,
    "lid_color": "#7b8a82",
    "lid_ink": "#1c2420",
    "hat_y": -62.0,
    "glasses_y": -10.0,
    "collar_y": 32.0,
}

_NEUTRAL_BASE_EMOTIONS = frozenset({
    "observando",
    "curioso",
    "feliz",
    "contente",
    "apaixonado",
    "orgulhoso",
    "inspirado",
})


def rig_for_pet(art_id: str | None) -> dict:
    return FURRY_RIGS.get(str(art_id or "").strip().lower(), DEFAULT_FURRY_RIG)


def _draw_heart(p, cx: float, cy: float, size: float, fill: QColor):
    p.save()
    p.translate(cx, cy)
    p.scale(size / 10.0, size / 10.0)
    hp = QPainterPath()
    hp.moveTo(0, 7)
    hp.cubicTo(-10, 0, -10, -8, -4.5, -8)
    hp.cubicTo(-1.5, -8, 0, -5, 0, -3)
    hp.cubicTo(0, -5, 1.5, -8, 4.5, -8)
    hp.cubicTo(10, -8, 10, 0, 0, 7)
    p.setPen(QPen(QColor("#ffffff"), 1.0))
    p.setBrush(fill)
    p.drawPath(hp)
    p.restore()


def _draw_four_star(p, cx: float, cy: float, r: float, fill: QColor):
    p.save()
    p.translate(cx, cy)
    sp = QPainterPath()
    sp.moveTo(0, -r)
    sp.quadTo(r * 0.16, -r * 0.16, r, 0)
    sp.quadTo(r * 0.16, r * 0.16, 0, r)
    sp.quadTo(-r * 0.16, r * 0.16, -r, 0)
    sp.quadTo(-r * 0.16, -r * 0.16, 0, -r)
    sp.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(fill)
    p.drawPath(sp)
    p.restore()


def _draw_anger_vein(p, cx: float, cy: float):
    p.save()
    p.translate(cx, cy)
    p.setPen(QPen(QColor("#ff4757"), 2.4, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    for sx in (-1, 1):
        for sy in (-1, 1):
            vp = QPainterPath()
            vp.moveTo(sx * 2.2, sy * 7.0)
            vp.quadTo(sx * 2.4, sy * 2.4, sx * 7.0, sy * 2.2)
            p.drawPath(vp)
    p.restore()


def _draw_sweat_drop(p, cx: float, cy: float):
    p.save()
    p.setPen(QPen(QColor("#ffffff"), 1.2))
    p.setBrush(QColor("#69d2ff"))
    dp = QPainterPath()
    dp.moveTo(cx, cy - 8.5)
    dp.quadTo(cx + 6.2, cy + 1.5, cx, cy + 5.5)
    dp.quadTo(cx - 6.2, cy + 1.5, cx, cy - 8.5)
    p.drawPath(dp)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 210))
    p.drawEllipse(QPointF(cx - 1.5, cy + 0.5), 1.3, 2.2)
    p.restore()


def _draw_lid_cover(p, cx: float, cy: float, ew: float, eh: float, lid_color: QColor, lid_ink: QColor, mode: str):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(lid_color)
    p.drawEllipse(QPointF(cx, cy), ew * 0.64, eh * 0.65)
    p.setPen(QPen(lid_ink, 2.8, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    if mode == "happy":
        p.drawArc(QRectF(cx - ew * 0.48, cy - eh * 0.25, ew * 0.96, eh * 0.65), 15 * 16, 150 * 16)
    elif mode == "sleep":
        p.drawArc(QRectF(cx - ew * 0.46, cy - eh * 0.20, ew * 0.92, eh * 0.54), 195 * 16, 150 * 16)
    elif mode == "blink":
        p.drawArc(QRectF(cx - ew * 0.46, cy - eh * 0.14, ew * 0.92, eh * 0.42), 195 * 16, 150 * 16)
    elif mode == "drama_x":
        r = ew * 0.34
        p.setPen(QPen(lid_ink, 3.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx - r, cy - r), QPointF(cx + r, cy + r))
        p.drawLine(QPointF(cx - r, cy + r), QPointF(cx + r, cy - r))
    p.restore()


def _draw_half_lid(p, cx: float, cy: float, ew: float, eh: float, lid_color: QColor, lid_ink: QColor, inner_drop: float, outer_drop: float, side: int):
    p.save()
    clip = QPainterPath()
    clip.addEllipse(QPointF(cx, cy), ew * 0.58, eh * 0.58)
    p.setClipPath(clip)
    top = cy - eh * 0.60
    h = eh * 1.15
    y_l = top + (outer_drop if side < 0 else inner_drop) * h
    y_r = top + (inner_drop if side < 0 else outer_drop) * h
    lid = QPainterPath()
    lid.moveTo(cx - ew * 0.70, top - 6.0)
    lid.lineTo(cx + ew * 0.70, top - 6.0)
    lid.lineTo(cx + ew * 0.70, y_r)
    lid.lineTo(cx - ew * 0.70, y_l)
    lid.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(lid_color)
    p.drawPath(lid)
    p.setPen(QPen(lid_ink, 2.2, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(cx - ew * 0.62, y_l), QPointF(cx + ew * 0.62, y_r))
    p.restore()


def _draw_brows(p, rig: dict, emotion: str, lid_ink: QColor):
    lx, rx = rig["lx"], rig["rx"]
    by = rig["brow_y"]
    p.save()
    p.setPen(QPen(lid_ink, 3.0, Qt.SolidLine, Qt.RoundCap))
    if emotion == "bravo":
        p.drawLine(QPointF(lx - 8.5, by - 2.0), QPointF(lx + 6.5, by + 5.0))
        p.drawLine(QPointF(rx + 8.5, by - 2.0), QPointF(rx - 6.5, by + 5.0))
    elif emotion == "triste":
        p.drawLine(QPointF(lx - 8.5, by + 4.5), QPointF(lx + 6.0, by - 2.0))
        p.drawLine(QPointF(rx + 8.5, by + 4.5), QPointF(rx - 6.0, by - 2.0))
    elif emotion == "assustado":
        p.drawArc(QRectF(lx - 8.0, by - 7.0, 16.0, 9.0), 20 * 16, 140 * 16)
        p.drawArc(QRectF(rx - 8.0, by - 7.0, 16.0, 9.0), 20 * 16, 140 * 16)
    elif emotion == "confuso":
        p.drawLine(QPointF(lx - 8.0, by + 2.5), QPointF(lx + 6.0, by + 1.0))
        p.drawArc(QRectF(rx - 7.5, by - 6.5, 15.0, 8.5), 20 * 16, 140 * 16)
    elif emotion == "travesso":
        p.drawLine(QPointF(lx - 8.0, by + 1.0), QPointF(lx + 6.5, by + 4.0))
        p.drawArc(QRectF(rx - 7.5, by - 4.5, 15.0, 8.0), 15 * 16, 150 * 16)
    p.restore()


def _mask_baked_mouth(p, rig: dict, hide_corners: bool = True):
    mx = float(rig["mouth_x"])
    y0 = float(rig["mask_y0"])
    y1 = float(rig["mask_y1"])
    rxt = float(rig["mask_rx_top"])
    rxb = float(rig["mask_rx_bot"])
    ym = y0 + (y1 - y0) * 0.45
    muzzle = QColor(rig["muzzle_color"])

    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(muzzle)

    snout_top = rig.get("snout_top_y")
    if snout_top is not None:
        patch = QPainterPath()
        patch.moveTo(mx - rxt, y0 + 1.1)
        patch.quadTo(mx, y0 - 0.5, mx + rxt, y0 + 1.1)
        patch.cubicTo(mx + rxt * 0.88, y1 - 1.3, mx + rxb * 0.56, y1 + 0.4, mx, y1 + 0.4)
        patch.cubicTo(mx - rxb * 0.56, y1 + 0.4, mx - rxt * 0.88, y1 - 1.3, mx - rxt, y0 + 1.1)
        patch.closeSubpath()
        p.drawPath(patch)
        p.restore()
        return

    mid_y = float(rig.get("mask_mid_y", y0))
    patch = QPainterPath()
    patch.moveTo(mx - rxt, y0)
    patch.cubicTo(mx - rxt * 0.56, y0 + 0.4, mx - rxt * 0.36, mid_y, mx, mid_y)
    patch.cubicTo(mx + rxt * 0.36, mid_y, mx + rxt * 0.56, y0 + 0.4, mx + rxt, y0)
    patch.cubicTo(mx + rxt * 0.96, ym + 1.5, mx + rxb * 1.06, y1 - 1.5, mx + rxb * 0.72, y1)
    patch.quadTo(mx, y1 + 1.0, mx - rxb * 0.72, y1)
    patch.cubicTo(mx - rxb * 1.06, y1 - 1.5, mx - rxt * 0.96, ym + 1.5, mx - rxt, y0)
    patch.closeSubpath()
    p.drawPath(patch)
    p.restore()


def _draw_philtrum(p, rig: dict, ink: QColor, lip_center_y: float):
    py0 = rig.get("philtrum_y0")
    if py0 is None or lip_center_y <= float(py0) + 0.6:
        return
    p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(float(rig["mouth_x"]), float(py0)), QPointF(float(rig["mouth_x"]), lip_center_y))


def _draw_upper_cat_lip(p, mx: float, my: float, mw: float, ink: QColor, lift: float = 0.0, width_scale: float = 1.0):
    w = mw * width_scale
    lip = QPainterPath()
    lip.moveTo(mx - w, my - 1.2 - lift)
    lip.quadTo(mx - w * 0.45, my + 2.2 - lift * 0.3, mx, my - 0.4)
    lip.quadTo(mx + w * 0.45, my + 2.2 - lift * 0.3, mx + w, my - 1.2 - lift)
    p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(lip)


def _draw_open_furry_smile(
    p,
    mx: float,
    my: float,
    mw: float,
    depth: float,
    ink: QColor,
    *,
    show_fangs: bool = False,
    tongue_scale: float = 1.0,
    use_snout_lip: bool = False,
):
    jaw_w = mw * 0.84
    top_y = my - 0.2
    bot_y = my + depth

    cavity = QPainterPath()
    if use_snout_lip:
        cavity.moveTo(mx - jaw_w, top_y - 0.2)
        cavity.quadTo(mx, top_y - 1.5, mx + jaw_w, top_y - 0.2)
    else:
        cavity.moveTo(mx - jaw_w, top_y - 0.6)
        cavity.quadTo(mx - jaw_w * 0.44, top_y + 1.8, mx, top_y - 0.5)
        cavity.quadTo(mx + jaw_w * 0.44, top_y + 1.8, mx + jaw_w, top_y - 0.6)
    cavity.cubicTo(
        mx + jaw_w * 0.86,
        bot_y - depth * 0.14,
        mx + jaw_w * 0.42,
        bot_y + 0.8,
        mx,
        bot_y + 0.8,
    )
    cavity.cubicTo(
        mx - jaw_w * 0.42,
        bot_y + 0.8,
        mx - jaw_w * 0.86,
        bot_y - depth * 0.14,
        mx - jaw_w,
        top_y - 0.2 if use_snout_lip else top_y - 0.6,
    )
    cavity.closeSubpath()

    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#57232e"))
    p.drawPath(cavity)

    p.save()
    p.setClipPath(cavity)
    if depth >= 2.8:
        tx_r = jaw_w * 0.68 * tongue_scale
        ty_r = max(1.8, depth * 0.52 * tongue_scale)
        ty_c = bot_y - ty_r * 0.32
        p.setBrush(QColor("#ef8c90"))
        p.drawEllipse(QPointF(mx, ty_c), tx_r, ty_r)
        p.setBrush(QColor("#f9b7b9"))
        p.drawEllipse(QPointF(mx, ty_c - ty_r * 0.25), tx_r * 0.58, ty_r * 0.36)
    if show_fangs and depth >= 4.2:
        p.setBrush(QColor("#fffdf8"))
        for side in (-1, 1):
            fx = mx + side * (jaw_w * 0.56)
            fang = QPainterPath()
            fang.moveTo(fx - 1.5, top_y + 0.2)
            fang.lineTo(fx + 1.5, top_y + 0.2)
            fang.lineTo(fx, top_y + 2.5)
            fang.closeSubpath()
            p.drawPath(fang)
    p.restore()

    p.setPen(QPen(ink, 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(cavity)
    if not use_snout_lip:
        _draw_upper_cat_lip(p, mx, my, mw, ink, lift=0.5, width_scale=0.96)
    p.restore()


def _draw_live_mouth(
    p,
    rig: dict,
    emotion: str,
    carinho: bool,
    speaking: bool,
    speech_phase: float,
    yawn: float,
    ink: QColor,
):
    mx = float(rig["mouth_x"])
    my = float(rig["mouth_y"])
    mw = float(rig["mouth_w"])
    max_open = float(rig["mouth_max_open"])
    has_open_base = bool(rig.get("has_open_base", False))
    use_snout_lip = rig.get("snout_top_y") is not None

    if yawn > 0.08:
        _mask_baked_mouth(p, rig, hide_corners=True)
        rx = min(mw * 0.52, 3.4 + 2.2 * yawn)
        ry = min(max_open * 0.72, 2.4 + 3.4 * yawn)
        cy = my + ry * 0.65 + 0.6
        oval = QPainterPath()
        oval.addEllipse(QPointF(mx, cy), rx, ry)
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#57232e"))
        p.drawPath(oval)
        p.save()
        p.setClipPath(oval)
        p.setBrush(QColor("#ef8c90"))
        p.drawEllipse(QPointF(mx, cy + ry * 0.45), rx * 0.72, ry * 0.50)
        p.restore()
        p.setPen(QPen(ink, 1.9, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(oval)
        p.restore()
        return

    if speaking:
        wave = abs(math.sin(speech_phase * 14.0))
        _mask_baked_mouth(p, rig, hide_corners=True)
        if wave < 0.20:
            p.save()
            _draw_philtrum(p, rig, ink, my + 0.2)
            _draw_upper_cat_lip(p, mx, my + 0.6, mw, ink, lift=0.2, width_scale=0.88)
            p.restore()
        else:
            norm = (wave - 0.20) / 0.80
            depth = 2.6 + norm * max_open
            _draw_open_furry_smile(
                p,
                mx,
                my,
                mw * (0.86 + 0.14 * norm),
                depth,
                ink,
                show_fangs=norm > 0.52,
                use_snout_lip=use_snout_lip,
            )
            p.save()
            _draw_philtrum(p, rig, ink, my - 0.4)
            p.restore()
        return

    if carinho:
        return

    if emotion in _NEUTRAL_BASE_EMOTIONS:
        return

    if emotion == "empolgado":
        if has_open_base:
            return
        _mask_baked_mouth(p, rig, hide_corners=False)
        _draw_open_furry_smile(
            p,
            mx,
            my,
            mw * 0.96,
            max_open * 0.88,
            ink,
            show_fangs=True,
            use_snout_lip=use_snout_lip,
        )
        return

    if emotion == "dormindo":
        if not has_open_base:
            return
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        if use_snout_lip:
            shut = QPainterPath()
            shut.moveTo(mx - mw * 0.82, my - 0.1)
            shut.quadTo(mx, my + 0.8, mx + mw * 0.82, my - 0.1)
            p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(shut)
        else:
            _draw_philtrum(p, rig, ink, my + 0.6)
            _draw_upper_cat_lip(p, mx, my + 1.0, mw, ink, lift=0.0, width_scale=0.68)
        p.restore()
        return

    if emotion == "bravo":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        fw = mw * 0.66
        fy = my + 2.4
        frown = QPainterPath()
        frown.moveTo(mx - fw, fy + 2.4)
        frown.quadTo(mx, fy - 2.6, mx + fw, fy + 2.4)
        fang = QPainterPath()
        fx = mx + fw * 0.42
        fang.moveTo(fx - 1.5, fy + 0.2)
        fang.lineTo(fx + 1.5, fy + 0.9)
        fang.lineTo(fx - 0.1, fy + 3.4)
        fang.closeSubpath()
        p.setPen(QPen(ink, 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor("#fffdf8"))
        p.drawPath(fang)
        p.setPen(QPen(ink, 2.1, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(frown)
        p.restore()
        return

    if emotion == "triste":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        sw = mw * 0.62
        sy = my + 2.2
        pout = QPainterPath()
        pout.moveTo(mx - sw, sy + 2.6)
        pout.quadTo(mx, sy - 2.2, mx + sw, sy + 2.6)
        p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(pout)
        p.setPen(QPen(QColor(ink.red(), ink.green(), ink.blue(), 110), 1.3, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(mx - sw * 0.35, sy + 2.8, sw * 0.70, 2.4), 200 * 16, 140 * 16)
        p.restore()
        return

    if emotion == "assustado":
        _mask_baked_mouth(p, rig, hide_corners=True)
        rx = min(mw * 0.38, 3.8)
        ry = min(max_open * 0.62, 4.2)
        cy = my + ry * 0.72 + 0.6
        oval = QPainterPath()
        oval.addEllipse(QPointF(mx, cy), rx, ry)
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#57232e"))
        p.drawPath(oval)
        p.save()
        p.setClipPath(oval)
        p.setBrush(QColor("#ef8c90"))
        p.drawEllipse(QPointF(mx, cy + ry * 0.48), rx * 0.72, ry * 0.44)
        p.restore()
        p.setPen(QPen(ink, 1.9, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(oval)
        p.restore()
        return

    if emotion in ("dramatico", "drama_morto"):
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        ww = mw * 0.68
        wy = my + 2.2
        if emotion == "drama_morto":
            blep = QPainterPath()
            blep.moveTo(mx + 1.2, wy + 0.4)
            blep.quadTo(mx + 1.2, wy + 5.6, mx + 4.4, wy + 5.2)
            blep.quadTo(mx + 6.8, wy + 4.8, mx + 6.2, wy + 0.4)
            blep.closeSubpath()
            p.setPen(QPen(ink, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(QColor("#ef8c90"))
            p.drawPath(blep)
        wave_p = QPainterPath()
        wave_p.moveTo(mx - ww, wy + 1.0)
        wave_p.quadTo(mx - ww * 0.5, wy - 2.0, mx, wy + 0.8)
        wave_p.quadTo(mx + ww * 0.5, wy + 3.2, mx + ww, wy + 0.2)
        p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(wave_p)
        p.restore()
        return

    if emotion == "travesso":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        bw = min(3.8, mw * 0.36)
        bh = min(4.6, max_open * 0.72)
        by0 = my + 0.8
        blep = QPainterPath()
        blep.moveTo(mx - bw, by0)
        blep.quadTo(mx - bw, by0 + bh, mx, by0 + bh)
        blep.quadTo(mx + bw, by0 + bh, mx + bw, by0)
        blep.closeSubpath()
        p.setPen(QPen(ink, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor("#ef8c90"))
        p.drawPath(blep)
        p.setPen(QPen(QColor("#d1656b"), 1.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(mx, by0 + 0.6), QPointF(mx, by0 + bh * 0.62))
        _draw_philtrum(p, rig, ink, my - 0.2)
        _draw_upper_cat_lip(p, mx, my + 0.2, mw, ink, lift=0.8, width_scale=0.92)
        p.restore()
        return

    if emotion == "sarcastico":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        sw = mw * 0.68
        sy = my + 1.8
        smirk = QPainterPath()
        smirk.moveTo(mx - sw * 0.78, sy + 1.2)
        smirk.quadTo(mx + sw * 0.2, sy + 1.6, mx + sw, sy - 1.6)
        p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(smirk)
        p.restore()
        return

    if emotion == "entediado":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        bw = mw * 0.58
        by = my + 2.0
        p.setPen(QPen(ink, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(mx - bw, by), QPointF(mx + bw, by + 0.4))
        p.restore()
        return

    if emotion in ("confuso", "envergonhado"):
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        cw = mw * 0.56
        cy = my + 2.0
        wavy = QPainterPath()
        wavy.moveTo(mx - cw, cy + 0.6)
        wavy.quadTo(mx - cw * 0.42, cy - 1.6, mx, cy + 0.6)
        wavy.quadTo(mx + cw * 0.42, cy + 2.4, mx + cw, cy - 0.2)
        p.setPen(QPen(ink, 1.9, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(wavy)
        p.restore()


def draw_organic_furry_overlay(
    p,
    art_id: str,
    gaze=(0.0, 0.0),
    blink: float = 1.0,
    emotion: str = "observando",
    carinho: bool = False,
    wink_side: int = 0,
    blush: float = 0.0,
    star_eyes: bool = False,
    yawn: float = 0.0,
    speaking: bool = False,
    speech_phase: float = 0.0,
):
    rig = rig_for_pet(art_id)
    lx, rx, ey = rig["lx"], rig["rx"], rig["ey"]
    ew, eh = rig["ew"], rig["eh"]
    lid_color = QColor(rig["lid_color"])
    lid_ink = QColor(rig["lid_ink"])
    gx, gy = float(gaze[0]), float(gaze[1])
    emo = str(emotion or "observando").lower()

    if emo == "drama_morto":
        _draw_lid_cover(p, lx, ey, ew, eh, lid_color, lid_ink, "drama_x")
        _draw_lid_cover(p, rx, ey, ew, eh, lid_color, lid_ink, "drama_x")
    elif emo == "dormindo":
        _draw_lid_cover(p, lx, ey, ew, eh, lid_color, lid_ink, "sleep")
        _draw_lid_cover(p, rx, ey, ew, eh, lid_color, lid_ink, "sleep")
    elif carinho or emo == "orgulhoso":
        _draw_lid_cover(p, lx, ey, ew, eh, lid_color, lid_ink, "happy")
        _draw_lid_cover(p, rx, ey, ew, eh, lid_color, lid_ink, "happy")
    elif blink < 0.5:
        _draw_lid_cover(p, lx, ey, ew, eh, lid_color, lid_ink, "blink")
        _draw_lid_cover(p, rx, ey, ew, eh, lid_color, lid_ink, "blink")
    else:
        for side, cx in ((-1, lx), (1, rx)):
            if wink_side == side:
                _draw_lid_cover(p, cx, ey, ew, eh, lid_color, lid_ink, "happy")
                continue
            if emo == "apaixonado":
                _draw_heart(p, cx + gx * 1.4, ey + gy * 1.1, 6.2, QColor("#ff4d88"))
            elif star_eyes or emo in ("empolgado", "inspirado"):
                _draw_four_star(p, cx + gx * 1.5, ey - 1.0 + gy * 1.2, 5.2, QColor("#fff59d"))
            else:
                p.save()
                p.setPen(Qt.NoPen)
                glint = QColor(255, 255, 255, 195)
                p.setBrush(glint)
                p.drawEllipse(QPointF(cx - 2.2 + gx * 2.6, ey - 3.2 + gy * 2.0), 2.3, 2.3)
                p.restore()
            if emo == "bravo":
                _draw_half_lid(p, cx, ey, ew, eh, lid_color, lid_ink, 0.44, 0.14, side)
            elif emo == "triste":
                _draw_half_lid(p, cx, ey, ew, eh, lid_color, lid_ink, 0.12, 0.36, side)
            elif emo in ("sarcastico", "entediado"):
                _draw_half_lid(p, cx, ey, ew, eh, lid_color, lid_ink, 0.44, 0.44, side)
            elif emo == "travesso":
                _draw_half_lid(p, cx, ey, ew, eh, lid_color, lid_ink, 0.34, 0.16, side)

    _draw_brows(p, rig, emo, lid_ink)

    eff_blush = max(
        float(blush),
        0.95 if emo == "envergonhado" else (0.85 if emo == "apaixonado" else (0.55 if carinho else 0.0)),
    )
    if eff_blush > 0.02:
        p.save()
        bc = QColor(255, 118, 156, int(min(185, 145 * eff_blush)))
        p.setPen(Qt.NoPen)
        p.setBrush(bc)
        for side in (-1, 1):
            p.drawEllipse(QPointF(side * rig["cheek_x"], rig["cheek_y"]), 8.5, 4.8)
        p.restore()

    if emo == "triste":
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(96, 206, 255, 225))
        for side, cx in ((-1, lx), (1, rx)):
            tx = cx + side * 4.5
            ty = ey + 9.5
            tear = QPainterPath()
            tear.moveTo(tx, ty - 4.0)
            tear.quadTo(tx + 3.8, ty + 2.5, tx, ty + 5.0)
            tear.quadTo(tx - 3.8, ty + 2.5, tx, ty - 4.0)
            p.drawPath(tear)
        p.restore()
    elif emo == "bravo":
        _draw_anger_vein(p, 35.0, rig["brow_y"] - 8.0)
    elif emo in ("envergonhado", "assustado", "dramatico"):
        _draw_sweat_drop(p, 36.0, rig["ey"] - 10.0)
    elif emo == "confuso":
        p.save()
        p.setPen(QColor("#ffd54f"))
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.drawText(QRectF(26, -64, 24, 24), Qt.AlignCenter, "?")
        p.restore()
    elif emo == "inspirado":
        p.save()
        p.setPen(QPen(QColor("#fff59d"), 2.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, -68), QPointF(0, -56))
        p.drawLine(QPointF(-10, -64), QPointF(-4, -56))
        p.drawLine(QPointF(10, -64), QPointF(4, -56))
        p.restore()

    _draw_live_mouth(
        p,
        rig,
        emo,
        carinho=carinho,
        speaking=speaking,
        speech_phase=speech_phase,
        yawn=yawn,
        ink=lid_ink,
    )


def draw_organic_furry_vector(
    p,
    aparencia,
    gaze=(0.0, 0.0),
    blink: float = 1.0,
    emotion: str = "observando",
    carinho: bool = False,
    wink_side: int = 0,
    blush: float = 0.0,
    star_eyes: bool = False,
    yawn: float = 0.0,
    speaking: bool = False,
    speech_phase: float = 0.0,
):
    fur = QColor(aparencia.moldura)
    fur_light = fur.lighter(126)
    fur_dark = fur.darker(145)
    cream = QColor(aparencia.brilho).lighter(115)
    if cream.lightness() < 185:
        cream = QColor("#f5efe6")
    outline = QColor(aparencia.casca)
    if outline.lightness() > 80:
        outline = QColor("#1f242c")
    iris = QColor(aparencia.olho)

    p.save()
    for side in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(side * 16.0, -34.0)
        ear.quadTo(side * 44.0, -68.0, side * 46.0, -54.0)
        ear.quadTo(side * 48.0, -28.0, side * 38.0, -10.0)
        ear.closeSubpath()
        p.setPen(QPen(outline, 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fur)
        p.drawPath(ear)

        inner = QPainterPath()
        inner.moveTo(side * 22.0, -33.0)
        inner.quadTo(side * 39.0, -56.0, side * 40.5, -47.0)
        inner.quadTo(side * 41.0, -30.0, side * 34.0, -18.0)
        inner.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#f4a4be"))
        p.drawPath(inner)

    chest = QPainterPath()
    chest.moveTo(-36.0, 32.0)
    chest.quadTo(-40.0, 56.0, 0.0, 60.0)
    chest.quadTo(40.0, 56.0, 36.0, 32.0)
    chest.closeSubpath()
    p.setPen(QPen(outline, 3.0))
    p.setBrush(fur_dark)
    p.drawPath(chest)

    fluff_chest = QPainterPath()
    fluff_chest.moveTo(-16.0, 34.0)
    fluff_chest.quadTo(0.0, 56.0, 16.0, 34.0)
    fluff_chest.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(cream)
    p.drawPath(fluff_chest)

    head = QPainterPath()
    head.moveTo(0.0, -44.0)
    head.cubicTo(24.0, -44.0, 42.0, -28.0, 44.0, -8.0)
    head.lineTo(54.0, 1.0)
    head.quadTo(44.0, 8.0, 47.0, 15.0)
    head.quadTo(35.0, 26.0, 22.0, 34.0)
    head.quadTo(0.0, 43.0, -22.0, 34.0)
    head.quadTo(-35.0, 26.0, -47.0, 15.0)
    head.quadTo(-44.0, 8.0, -54.0, 1.0)
    head.lineTo(-44.0, -8.0)
    head.cubicTo(-42.0, -28.0, -24.0, -44.0, 0.0, -44.0)
    head.closeSubpath()

    hg = QLinearGradient(0, -46, 0, 42)
    hg.setColorAt(0.0, fur_light)
    hg.setColorAt(0.55, fur)
    hg.setColorAt(1.0, fur_dark)
    p.setPen(QPen(outline, 3.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(hg)
    p.drawPath(head)

    tuft = QPainterPath()
    tuft.moveTo(-10.0, -42.0)
    tuft.quadTo(-2.0, -55.0, 2.0, -45.0)
    tuft.quadTo(9.0, -53.0, 13.0, -41.0)
    p.setPen(QPen(outline, 2.6, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(fur_light)
    p.drawPath(tuft)

    muzzle = QPainterPath()
    muzzle.addEllipse(QPointF(0.0, 12.0), 25.0, 17.5)
    p.setPen(Qt.NoPen)
    p.setBrush(cream)
    p.drawPath(muzzle)

    gx, gy = float(gaze[0]), float(gaze[1])
    for side in (-1, 1):
        cx, cy = side * 16.0, -10.0
        p.setPen(QPen(outline, 2.2))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx, cy), 9.0, 10.5)
        ig = QRadialGradient(cx + gx * 2.5, cy + gy * 2.0, 7.2)
        ig.setColorAt(0.0, iris.lighter(135))
        ig.setColorAt(0.65, iris)
        ig.setColorAt(1.0, iris.darker(155))
        p.setPen(Qt.NoPen)
        p.setBrush(ig)
        p.drawEllipse(QPointF(cx + gx * 2.5, cy + gy * 2.0), 6.2, 7.6)
        p.setBrush(QColor("#141820"))
        p.drawEllipse(QPointF(cx + gx * 2.8, cy + gy * 2.2), 3.1, 4.1)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx - 2.3 + gx * 1.8, cy - 3.2 + gy * 1.4), 2.2, 2.2)

    nose = QPainterPath()
    nose.moveTo(-5.5, 2.0)
    nose.quadTo(0.0, -0.5, 5.5, 2.0)
    nose.quadTo(0.0, 9.5, -5.5, 2.0)
    nose.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(outline)
    p.drawPath(nose)

    p.setPen(QPen(outline, 2.2, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    smile = QPainterPath()
    smile.moveTo(-9.5, 13.5)
    smile.quadTo(-4.5, 19.0, 0.0, 13.5)
    smile.quadTo(4.5, 19.0, 9.5, 13.5)
    p.drawPath(smile)
    p.restore()

    custom_rig = dict(DEFAULT_FURRY_RIG)
    custom_rig["lid_color"] = fur.name()
    custom_rig["lid_ink"] = outline.name()
    custom_rig["muzzle_color"] = cream.name()
    saved = FURRY_RIGS.get("_vector_tmp")
    FURRY_RIGS["_vector_tmp"] = custom_rig
    try:
        draw_organic_furry_overlay(
            p,
            "_vector_tmp",
            gaze=gaze,
            blink=blink,
            emotion=emotion,
            carinho=carinho,
            wink_side=wink_side,
            blush=blush,
            star_eyes=star_eyes,
            yawn=yawn,
            speaking=speaking,
            speech_phase=speech_phase,
        )
    finally:
        if saved is None:
            FURRY_RIGS.pop("_vector_tmp", None)
        else:
            FURRY_RIGS["_vector_tmp"] = saved
