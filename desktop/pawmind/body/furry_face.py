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
        "mouth_y": 8.5,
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
        "mouth_y": 13.0,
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
        "mouth_y": 16.0,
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
        "mouth_y": 21.5,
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
        "mouth_y": 12.5,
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
    "mouth_y": 13.0,
    "cheek_x": 28.0,
    "cheek_y": 3.0,
    "lid_color": "#7b8a82",
    "lid_ink": "#1c2420",
    "hat_y": -62.0,
    "glasses_y": -10.0,
    "collar_y": 32.0,
}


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


def _draw_live_mouth(p, mx: float, my: float, emotion: str, speaking: bool, speech_phase: float, yawn: float, ink: QColor):
    if yawn > 0.08:
        p.save()
        p.setPen(QPen(ink, 2.0))
        p.setBrush(QColor("#5b1e2c"))
        ry = 4.0 + 5.5 * yawn
        rx = 5.0 + 3.5 * yawn
        p.drawEllipse(QPointF(mx, my + 2.0), rx, ry)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ff7b9c"))
        p.drawEllipse(QPointF(mx, my + 2.0 + ry * 0.42), rx * 0.62, ry * 0.36)
        p.restore()
        return

    if speaking:
        open_amt = 0.28 + 0.72 * abs(math.sin(speech_phase * 15.5))
        p.save()
        p.setPen(QPen(ink, 1.9))
        p.setBrush(QColor("#5c1f2e"))
        rx = 6.2 + 2.2 * open_amt
        ry = 2.4 + 5.2 * open_amt
        p.drawEllipse(QPointF(mx, my + 1.5), rx, ry)
        if open_amt > 0.42:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#ff84a2"))
            p.drawEllipse(QPointF(mx, my + 1.5 + ry * 0.40), rx * 0.60, ry * 0.38)
        p.restore()
        return

    if emotion in ("travesso", "empolgado"):
        p.save()
        p.setPen(QPen(ink, 1.5))
        p.setBrush(QColor("#ff7b9c"))
        blep = QPainterPath()
        blep.moveTo(mx - 4.5, my + 1.0)
        blep.quadTo(mx - 4.5, my + 8.5, mx, my + 8.5)
        blep.quadTo(mx + 4.5, my + 8.5, mx + 4.5, my + 1.0)
        blep.closeSubpath()
        p.drawPath(blep)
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
        rig["mouth_x"],
        rig["mouth_y"],
        emo,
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
