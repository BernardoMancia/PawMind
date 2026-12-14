import math
import re
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

from ..ajustes import ZZZ_PERIODO as ZZZ_PERIOD, ZZZ_QUANTIDADE as ZZZ_COUNT

from .furry_face import (
    FULLBODY_RECT,
    compute_fullbody_pose,
    draw_organic_fullbody_pet,
    draw_organic_furry_vector,
    rig_for_pet,
)
from .pet_art import load_pet_art, load_rig_parts, load_sprite_pack_frame, resolve_art_id

BODY_W, BODY_H = 112, 134
FRAME = QColor("#63e56f")
SHELL = QColor("#101512")
SCREEN = QColor("#171e19")
EYE = QColor("#3ee877")
SHINE = QColor("#c8ffd8")

ACESSORIOS = (
    "oculos",
    "gravata",
    "aura_neon",
    "faixa",
    "barba",
    "laco",
    "oculos_escuros",
    "elmo_viking",
    "coroa",
    "chapeu_mago",
    "fone_gamer",
    "capa",
    "asas",
    "bigode",
    "cartola",
    "pirata",
    "jetpack",
    "halo_sinaptico",
    "oculos_neural",
    "coroa_quantica",
    "asas_fotonicas",
    "visor_holografico",
    "colar_runico",
    "aura_singularidade",
    "antena_cosmica",
    "colar_pizza",
    "juba_neon",
    "coleira_goodboy",
    "chapeu_chef",
    "chifres_dragao",
)
COR_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
COR_PADRAO_ACESSORIO = {
    "aura_neon": "#00e5ff",
    "faixa": "#188b4b",
    "gravata": "#b3261e",
    "barba": "#e8e9e6",
    "laco": "#e76caa",
    "oculos": "#e8e8e8",
    "oculos_escuros": "#263238",
    "elmo_viking": "#77929c",
    "coroa": "#ffd54f",
    "chapeu_mago": "#7e57c2",
    "fone_gamer": "#4fc3f7",
    "capa": "#e53935",
    "asas": "#80deea",
    "bigode": "#5d4037",
    "cartola": "#26222e",
    "pirata": "#1e272e",
    "jetpack": "#546e7a",
    "halo_sinaptico": "#00f5d4",
    "oculos_neural": "#7c4dff",
    "coroa_quantica": "#00e5ff",
    "asas_fotonicas": "#ff6ec7",
    "visor_holografico": "#18ffff",
    "colar_runico": "#ffd740",
    "aura_singularidade": "#b388ff",
    "antena_cosmica": "#69f0ae",
    "colar_pizza": "#ffb300",
    "juba_neon": "#00f0ff",
    "coleira_goodboy": "#29b6f6",
    "chapeu_chef": "#f5f4ec",
    "chifres_dragao": "#d4eefc",
}


@dataclass(frozen=True)
class Aparencia:
    moldura: QColor = field(default_factory=lambda: QColor(FRAME))
    casca: QColor = field(default_factory=lambda: QColor(SHELL))
    tela: QColor = field(default_factory=lambda: QColor(SCREEN))
    olho: QColor = field(default_factory=lambda: QColor(EYE))
    brilho: QColor = field(default_factory=lambda: QColor(SHINE))
    acessorios: tuple = ()


CAMPOS_DE_COR = ("moldura", "casca", "tela", "olho", "brilho")


def aparencia_de(dados):
    if not isinstance(dados, dict):
        return Aparencia()
    cores = {
        k: QColor(dados[k])
        for k in CAMPOS_DE_COR
        if isinstance(dados.get(k), str) and COR_HEX.match(dados[k])
    }
    pedidos = dados.get("acessorios")
    acessorios = []
    if isinstance(pedidos, dict):
        for nome in ACESSORIOS:
            if nome in pedidos:
                cor = pedidos[nome]
                cor = cor if isinstance(cor, str) and COR_HEX.match(cor) else COR_PADRAO_ACESSORIO[nome]
                acessorios.append((nome, QColor(cor)))
    return Aparencia(**cores, acessorios=tuple(acessorios))


def aparencia_para_dict(ap: Aparencia) -> dict:
    return {
        "moldura": ap.moldura.name(),
        "casca": ap.casca.name(),
        "tela": ap.tela.name(),
        "olho": ap.olho.name(),
        "brilho": ap.brilho.name(),
        "acessorios": {nome: cor.name() for nome, cor in ap.acessorios},
    }


PADRAO = Aparencia()


def lerp_shape(current, target, k):
    return {key: current[key] + (target[key] - current[key]) * k for key in target}


def draw_face(
    p,
    shape,
    gaze=(0.0, 0.0),
    blink=1.0,
    emotion="observando",
    carinho=False,
    aparencia=PADRAO,
    pet_id=None,
    hd_art=False,
    art_dir=None,
    jetpack_thrust=0.0,
    jetpack_phase=0.0,
    jetpack_boost=0.0,
    jetpack_fuel=1.0,
    jetpack_flare=False,
    wink_side=0,
    blush=0.0,
    star_eyes=False,
    purr_glow=0.0,
    yawn=0.0,
    speaking=False,
    speech_phase=0.0,
    sprites_dir=None,
    walk_vx=0.0,
    walk_vy=0.0,
    walk_phase=0.0,
    walk_blend=None,
    grounded=True,
    flying=False,
    held=False,
    dancing=False,
    waiting_user=False,
    sitting=False,
    anim="",
    anim_prog=0.0,
    anim_dir=1.0,
    audio_groove=0.0,
    audio_beat=0.0,
    now_t=None,
    tail_phase=None,
):
    a = aparencia
    ac_map = dict(a.acessorios)
    art_pm = None
    rig_parts: dict = {}
    sprite_pm = None
    baked: set[str] = set()
    art_id = ""
    if sprites_dir is not None:
        sprite_pm = load_sprite_pack_frame(
            sprites_dir,
            emotion=emotion,
            blink=blink,
            speaking=speaking,
        )
    if sprite_pm is None and hd_art:
        art_id, baked = resolve_art_id(pet_id, a.acessorios)
        if art_id:
            rig_parts = load_rig_parts(art_id, art_dir=art_dir)
            if not rig_parts:
                art_pm = load_pet_art(art_id, a.moldura, art_dir=art_dir)

    has_art = bool(rig_parts or art_pm is not None)
    rig = rig_for_pet(art_id if has_art else "")
    t_anim = float(jetpack_phase if now_t is None else now_t)
    pose = compute_fullbody_pose(
        now=t_anim,
        emotion=emotion,
        walk_vx=float(walk_vx),
        walk_vy=float(walk_vy),
        walk_phase=float(walk_phase),
        walk_blend=walk_blend,
        grounded=bool(grounded),
        flying=bool(flying),
        jetpack_thrust=float(jetpack_thrust),
        jetpack_boost=float(jetpack_boost),
        held=bool(held),
        dancing=bool(dancing),
        waiting_user=bool(waiting_user),
        sitting=bool(sitting),
        speaking=bool(speaking),
        carinho=bool(carinho),
        anim=str(anim or ""),
        anim_prog=float(anim_prog),
        anim_dir=float(anim_dir),
        audio_groove=float(audio_groove),
        audio_beat=float(audio_beat),
        gaze=gaze,
        tail_phase=tail_phase,
    )

    if purr_glow > 0.02:
        p.save()
        glow_col = QColor("#ff80ab")
        glow_col.setAlpha(int(min(130, 45 + 75 * purr_glow)))
        p.setPen(Qt.NoPen)
        p.setBrush(glow_col)
        rad = 70.0 + 8.0 * purr_glow
        p.drawEllipse(QPointF(0, -4), rad, rad * 1.04)
        p.restore()

    if "aura_neon" in ac_map:
        _aura_neon(p, ac_map["aura_neon"])
    if "aura_singularidade" in ac_map:
        _aura_singularidade(p, ac_map["aura_singularidade"])

    def _draw_back_accessories():
        if "capa" in ac_map:
            p.save()
            p.translate(0.0, 4.0)
            p.scale(0.84, 0.90)
            _capa(p, ac_map["capa"])
            p.restore()
        if "asas" in ac_map and "asas" not in baked:
            p.save()
            p.translate(0.0, -2.0)
            p.scale(0.84, 0.84)
            _asas(p, ac_map["asas"])
            p.restore()
        if "asas_fotonicas" in ac_map:
            p.save()
            p.translate(0.0, -2.0)
            p.scale(0.84, 0.84)
            _asas_fotonicas(p, ac_map["asas_fotonicas"])
            p.restore()
        if "jetpack" in ac_map:
            p.save()
            p.translate(0.0, 4.5)
            p.scale(0.84, 0.84)
            _jetpack(
                p,
                ac_map["jetpack"],
                thrust=jetpack_thrust,
                phase=jetpack_phase,
                vector_vx=float(walk_vx),
                boost=float(jetpack_boost),
                fuel=float(jetpack_fuel),
                flare=bool(jetpack_flare),
            )
            p.restore()

    def _draw_collar_accessories():
        has_collar = any(k in ac_map and k not in baked for k in ("faixa", "gravata", "colar_runico", "colar_pizza", "coleira_goodboy"))
        has_jp = "jetpack" in ac_map
        if not has_collar and not has_jp:
            return
        p.save()
        p.translate(0.0, rig["collar_y"])
        p.scale(0.82, 0.82)
        if has_jp:
            _jetpack_harness(
                p,
                ac_map["jetpack"],
                thrust=jetpack_thrust,
                boost=float(jetpack_boost),
                phase=jetpack_phase,
            )
        if "faixa" in ac_map and "faixa" not in baked:
            _faixa(p, ac_map["faixa"])
        if "gravata" in ac_map and "gravata" not in baked:
            _gravata(p, ac_map["gravata"])
        if "colar_runico" in ac_map:
            _colar_runico(p, ac_map["colar_runico"])
        if "colar_pizza" in ac_map and "colar_pizza" not in baked:
            _colar_pizza(p, ac_map["colar_pizza"])
        if "coleira_goodboy" in ac_map and "coleira_goodboy" not in baked:
            _coleira_goodboy(p, ac_map["coleira_goodboy"])
        p.restore()

    def _draw_head_front_accessories():
        if any(k in ac_map and k not in baked for k in ("oculos", "oculos_escuros", "oculos_neural", "visor_holografico")):
            p.save()
            p.translate(0.0, rig["glasses_y"])
            p.scale(0.74, 0.74)
            if "oculos" in ac_map:
                _oculos(p, ac_map["oculos"])
            if "oculos_escuros" in ac_map:
                _oculos_escuros(p, ac_map["oculos_escuros"])
            if "oculos_neural" in ac_map:
                _oculos_neural(p, ac_map["oculos_neural"])
            if "visor_holografico" in ac_map:
                _visor_holografico(p, ac_map["visor_holografico"])
            p.restore()
        if any(k in ac_map and k not in baked for k in ("barba", "bigode")):
            p.save()
            p.translate(0.0, rig["mouth_y"])
            p.scale(0.74, 0.74)
            if "barba" in ac_map and "barba" not in baked:
                _barba(p, ac_map["barba"])
            if "bigode" in ac_map:
                _bigode(p, ac_map["bigode"])
            p.restore()
        if "fone_gamer" in ac_map and "fone_gamer" not in baked:
            _fone_gamer(p, ac_map["fone_gamer"], rig=rig)
        if "juba_neon" in ac_map and "juba_neon" not in baked:
            _juba_neon_fones(p, ac_map["juba_neon"], rig=rig)
        if "halo_sinaptico" in ac_map:
            p.save()
            p.translate(0.0, rig["hat_y"] + 34.0)
            p.scale(0.76, 0.76)
            _halo_sinaptico(p, ac_map["halo_sinaptico"])
            p.restore()
        if any(k in ac_map and k not in baked for k in ("laco", "elmo_viking", "coroa", "coroa_quantica", "antena_cosmica", "chapeu_mago", "cartola", "pirata", "juba_neon", "chapeu_chef", "chifres_dragao")):
            p.save()
            p.translate(0.0, rig["hat_y"] + 44.0)
            p.scale(0.76, 0.76)
            if "laco" in ac_map and "laco" not in baked:
                _laco(p, ac_map["laco"])
            if "elmo_viking" in ac_map and "elmo_viking" not in baked:
                _elmo_viking(p, ac_map["elmo_viking"])
            if "coroa" in ac_map:
                _coroa(p, ac_map["coroa"])
            if "coroa_quantica" in ac_map:
                _coroa_quantica(p, ac_map["coroa_quantica"])
            if "antena_cosmica" in ac_map:
                _antena_cosmica(p, ac_map["antena_cosmica"])
            if "chapeu_mago" in ac_map:
                _chapeu_mago(p, ac_map["chapeu_mago"])
            if "cartola" in ac_map:
                _cartola(p, ac_map["cartola"])
            if "pirata" in ac_map:
                _pirata(p, ac_map["pirata"])
            if "juba_neon" in ac_map and "juba_neon" not in baked:
                _juba_neon(p, ac_map["juba_neon"])
            if "chapeu_chef" in ac_map and "chapeu_chef" not in baked:
                _chapeu_chef(p, ac_map["chapeu_chef"])
            if "chifres_dragao" in ac_map and "chifres_dragao" not in baked:
                _chifres_dragao(p, ac_map["chifres_dragao"])
            p.restore()

    if sprite_pm is not None:
        p.save()
        p.translate(pose["body_dx"], pose["body_dy"])
        p.rotate(pose["torso_rot"])
        p.scale(pose["torso_sx"], pose["torso_sy"])
        _draw_back_accessories()
        p.setRenderHint(p.RenderHint.SmoothPixmapTransform, True)
        p.drawPixmap(FULLBODY_RECT, sprite_pm, QRectF(sprite_pm.rect()))
        _draw_collar_accessories()
        _draw_head_front_accessories()
        p.restore()
    elif has_art:
        draw_organic_fullbody_pet(
            p,
            art_id,
            rig_parts,
            fallback_pm=art_pm,
            pose=pose,
            gaze=gaze,
            blink=blink,
            emotion=emotion,
            carinho=carinho,
            wink_side=wink_side,
            blush=blush,
            star_eyes=bool(star_eyes),
            yawn=yawn,
            speaking=speaking,
            speech_phase=speech_phase,
            back_draw_fn=_draw_back_accessories,
            collar_draw_fn=_draw_collar_accessories,
            head_front_draw_fn=_draw_head_front_accessories,
        )
    else:
        draw_organic_furry_vector(
            p,
            a,
            gaze=gaze,
            blink=blink,
            emotion=emotion,
            carinho=carinho,
            wink_side=wink_side,
            blush=blush,
            star_eyes=bool(star_eyes),
            yawn=yawn,
            speaking=speaking,
            speech_phase=speech_phase,
            pose=pose,
            back_draw_fn=_draw_back_accessories,
            collar_draw_fn=_draw_collar_accessories,
            head_front_draw_fn=_draw_head_front_accessories,
        )


def _olhos(p, shape, gaze, blink, emotion, a, w_mul=1.0, h_mul=1.0, dy_off=0.0, eye_sep=24.0, wink_side=0, star_eyes=False):
    gx, gy = gaze
    for side in (-1, 1):
        cx = side * eye_sep + gx * (3.5 if w_mul < 0.95 else 4.0)
        cy = shape["dy"] + dy_off + gy * (2.5 if w_mul < 0.95 else 3.0)
        if wink_side == side:
            p.save()
            p.setPen(QPen(a.olho, 4.5, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(cx - 12, cy - 6, 24, 16), 0, 180 * 16)
            p.restore()
            continue
        w = shape["w"] * w_mul
        h = shape["h"] * blink * h_mul
        if emotion == "curioso" and side == 1:
            h *= 1.15
        elif emotion == "confuso" and side == -1:
            h *= 0.72
            w *= 0.85
        elif emotion == "sarcastico":
            cx += 3.5
            if side == 1:
                h *= 0.78
        h = max(h, 3.0)
        top = cy - h / 2

        eye = QPainterPath()
        eye.addRoundedRect(QRectF(cx - w / 2, top, w, h), min(w, h) * 0.38, min(w, h) * 0.38)

        if blink > 0.5:
            outer_x = cx + side * w / 2
            inner_x = cx - side * w / 2
            lid = QPainterPath()
            lid.addPolygon(QPolygonF([
                QPointF(outer_x + side * 4, top - 40),
                QPointF(inner_x - side * 4, top - 40),
                QPointF(inner_x - side * 4, top + shape["inner"] * h),
                QPointF(outer_x + side * 4, top + shape["outer"] * h),
            ]))
            eye = eye.subtracted(lid)
            if shape["smile"] > 0.02:
                cut = QPainterPath()
                ch = h * shape["smile"] * 1.6
                cut.addEllipse(QRectF(cx - w * 0.75, top + h - ch * 0.45, w * 1.5, ch))
                eye = eye.subtracted(cut)

        egrad = QLinearGradient(0, top, 0, top + h)
        egrad.setColorAt(0.0, a.olho.lighter(122))
        egrad.setColorAt(1.0, a.olho.darker(110))
        p.setBrush(egrad)
        p.drawPath(eye)

        if blink > 0.5 and h >= 8:
            p.save()
            if star_eyes:
                p.setClipPath(eye)
                p.setPen(QPen(QColor("#fff59d"), 2.2, Qt.SolidLine, Qt.RoundCap))
                sx, sy = cx, top + h * 0.45
                p.drawLine(QPointF(sx - 6, sy), QPointF(sx + 6, sy))
                p.drawLine(QPointF(sx, sy - 6), QPointF(sx, sy + 6))
                p.drawLine(QPointF(sx - 4, sy - 4), QPointF(sx + 4, sy + 4))
                p.drawLine(QPointF(sx - 4, sy + 4), QPointF(sx + 4, sy - 4))
                p.setPen(Qt.NoPen)
                p.restore()
                continue
            p.setClipPath(eye)
            p.setBrush(a.brilho)
            sx = cx - w * 0.18 + gx * 3
            sy = top + h * (0.24 + max(shape["inner"], shape["outer"]) * 0.6) + gy * 2
            p.drawEllipse(QPointF(sx, sy), 3.4, 3.4)
            p.restore()


def _aura_neon(p, cor):
    p.save()
    p.setBrush(Qt.NoBrush)
    for expand, alpha, width in ((12, 55, 6), (8, 95, 4), (4, 155, 2.5)):
        c = QColor(cor)
        c.setAlpha(alpha)
        p.setPen(QPen(c, width))
        p.drawEllipse(QPointF(0, -6), BODY_W * 0.50 + expand, BODY_H * 0.56 + expand)
    p.restore()


def _oculos(p, cor):
    p.save()
    p.setBrush(Qt.NoBrush)
    for side in (-1, 1):
        lente = QRectF(side * 19 - 14, -11, 28, 22)
        vidro = QColor(cor)
        vidro.setAlpha(28)
        p.setPen(Qt.NoPen)
        p.setBrush(vidro)
        p.drawRoundedRect(lente, 8, 8)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(cor, 2.2))
        p.drawRoundedRect(lente, 8, 8)
        p.setPen(QPen(cor, 3.6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(lente.left() + 4, lente.top()), QPointF(lente.right() - 4, lente.top()))
    p.setPen(QPen(cor, 2.6, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(-5, -2), QPointF(5, -2))
    p.restore()


def _oculos_escuros(p, cor):
    p.save()
    lente_cor = QColor(cor)
    lente_cor.setAlpha(218)
    for side in (-1, 1):
        rect = QRectF(side * 19 - 15, -11, 30, 22)
        p.setPen(QPen(QColor("#cfd8dc"), 2.0))
        p.setBrush(lente_cor)
        p.drawRoundedRect(rect, 7, 7)
        p.setPen(QPen(QColor(255, 255, 255, 95), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(rect.left() + 5, rect.top() + 5), QPointF(rect.left() + 14, rect.top() + 14))
    p.setPen(QPen(QColor("#cfd8dc"), 2.8))
    p.drawLine(QPointF(-4, -3), QPointF(4, -3))
    p.restore()


def _oculos_neural(p, cor):
    p.save()
    visor = QRectF(-36, -12, 72, 24)
    fill = QColor(cor)
    fill.setAlpha(115)
    p.setPen(QPen(cor.lighter(135), 2.2))
    p.setBrush(fill)
    p.drawRoundedRect(visor, 10, 10)
    scan = QColor("#00f5d4")
    scan.setAlpha(210)
    p.setPen(QPen(scan, 1.9, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(-29, 0), QPointF(-8, 0))
    p.drawLine(QPointF(8, 0), QPointF(29, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(scan)
    for sx in (-34, 34):
        p.drawEllipse(QPointF(sx, 0), 3.0, 3.0)
    p.restore()


def _halo_sinaptico(p, cor):
    p.save()
    glow = QColor(cor)
    glow.setAlpha(75)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(glow, 8.0))
    p.drawEllipse(QRectF(-38, -72, 76, 18))
    p.setPen(QPen(cor.lighter(130), 2.8))
    p.drawEllipse(QRectF(-38, -72, 76, 18))
    p.setPen(Qt.NoPen)
    node_col = QColor("#ffffff")
    for nx, ny in ((-34, -63), (-16, -71), (0, -56), (16, -71), (34, -63)):
        p.setBrush(cor)
        p.drawEllipse(QPointF(nx, ny), 4.2, 4.2)
        p.setBrush(node_col)
        p.drawEllipse(QPointF(nx, ny), 1.8, 1.8)
    p.restore()


def _gravata(p, cor):
    p.save()
    topo = 0.0
    escura = cor.darker(145)
    grad = QLinearGradient(0, topo, 0, topo + 25)
    grad.setColorAt(0.0, cor.lighter(120))
    grad.setColorAt(1.0, cor.darker(120))
    p.setPen(QPen(escura, 1.3))
    p.setBrush(grad)
    p.drawPolygon(QPolygonF([QPointF(-4.5, topo), QPointF(4.5, topo), QPointF(3.5, topo + 6), QPointF(-3.5, topo + 6)]))
    p.drawPolygon(QPolygonF([QPointF(-3.5, topo + 5), QPointF(3.5, topo + 5), QPointF(6.2, topo + 19),
                             QPointF(0, topo + 25), QPointF(-6.2, topo + 19)]))
    p.setPen(QPen(QColor(255, 255, 255, 75), 1.2))
    p.drawLine(QPointF(-2.5, topo + 11), QPointF(2.5, topo + 9))
    p.restore()


def _faixa(p, cor):
    p.save()
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(-25, -2, 50, 52), 12, 12)
    p.setClipPath(clip)
    p.setPen(Qt.NoPen)
    p.setBrush(cor)
    p.drawPolygon(QPolygonF([QPointF(-28, -4), QPointF(-14, -4), QPointF(28, 34), QPointF(28, 48)]))
    p.setBrush(QColor("#efcd58"))
    p.drawPolygon(QPolygonF([QPointF(-24, -4), QPointF(-19, -4), QPointF(28, 39), QPointF(28, 44)]))
    p.drawEllipse(QPointF(3, 19), 5.6, 5.6)
    p.setBrush(QColor("#194c92"))
    p.drawEllipse(QPointF(3, 19), 3.3, 3.3)
    p.restore()


def _barba(p, cor):
    p.save()
    grad = QLinearGradient(0, 4, 0, 26)
    grad.setColorAt(0.0, cor.lighter(112))
    grad.setColorAt(1.0, cor.darker(118))
    p.setPen(QPen(cor.darker(145), 1.4))
    p.setBrush(grad)
    path = QPainterPath()
    path.moveTo(-22, 4)
    path.quadTo(-18, 25, 0, 27)
    path.quadTo(18, 25, 22, 4)
    path.quadTo(10, 12, 0, 9)
    path.quadTo(-10, 12, -22, 4)
    path.closeSubpath()
    p.drawPath(path)
    p.restore()


def _laco(p, cor):
    p.save()
    grad = QLinearGradient(-46, -48, -16, -28)
    grad.setColorAt(0.0, cor.lighter(128))
    grad.setColorAt(1.0, cor.darker(120))
    p.setPen(QPen(cor.darker(145), 1.5))
    p.setBrush(grad)
    p.drawPolygon(QPolygonF([QPointF(-28, -36), QPointF(-44, -45), QPointF(-44, -27)]))
    p.drawPolygon(QPolygonF([QPointF(-28, -36), QPointF(-12, -45), QPointF(-12, -27)]))
    p.drawEllipse(QPointF(-28, -36), 4.6, 4.6)
    p.restore()


def _elmo_viking(p, cor):
    p.save()
    ivory = QColor("#eadfc3")
    brass = QColor("#d3b47d")
    outline = QColor("#303f44")
    for side in (1, -1):
        p.save()
        p.scale(side, 1)
        horn = QPainterPath()
        horn.moveTo(-32, -38)
        horn.cubicTo(-46, -35, -58, -45, -51, -60)
        horn.cubicTo(-50, -50, -43, -45, -33, -47)
        horn.closeSubpath()
        p.setBrush(ivory)
        p.setPen(QPen(outline, 1.5))
        p.drawPath(horn)
        p.restore()
    cap = QPainterPath()
    cap.moveTo(-36, -34)
    cap.cubicTo(-34, -50, -20, -61, 0, -60)
    cap.cubicTo(20, -61, 34, -50, 36, -34)
    cap.lineTo(36, -29)
    cap.lineTo(-36, -29)
    cap.closeSubpath()
    p.setBrush(cor)
    p.setPen(QPen(outline, 1.8))
    p.drawPath(cap)
    p.setBrush(brass)
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(-38, -37, 76, 7), 3, 3)
    p.drawRoundedRect(QRectF(-3.5, -60, 7, 31), 2, 2)
    p.restore()


def _coroa(p, cor):
    p.save()
    grad = QLinearGradient(0, -68, 0, -40)
    grad.setColorAt(0.0, cor.lighter(125))
    grad.setColorAt(1.0, cor.darker(115))
    p.setBrush(grad)
    p.setPen(QPen(cor.darker(160), 1.6))
    poly = QPolygonF([
        QPointF(-24, -44),
        QPointF(-28, -64),
        QPointF(-11, -52),
        QPointF(0, -68),
        QPointF(11, -52),
        QPointF(28, -64),
        QPointF(24, -44),
    ])
    p.drawPolygon(poly)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#e53935"))
    p.drawEllipse(QPointF(0, -51), 3.2, 3.2)
    p.setBrush(QColor("#29b6f6"))
    p.drawEllipse(QPointF(-14, -49), 2.3, 2.3)
    p.drawEllipse(QPointF(14, -49), 2.3, 2.3)
    p.restore()


def _chapeu_mago(p, cor):
    p.save()
    grad = QLinearGradient(-30, -84, 28, -40)
    grad.setColorAt(0.0, cor.lighter(128))
    grad.setColorAt(1.0, cor.darker(125))
    p.setBrush(grad)
    p.setPen(QPen(cor.darker(160), 1.6))
    p.drawEllipse(QRectF(-46, -50, 92, 14))
    cone = QPolygonF([QPointF(-30, -44), QPointF(4, -84), QPointF(28, -44)])
    p.drawPolygon(cone)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ffd54f"))
    p.drawRoundedRect(QRectF(-28, -49, 56, 6), 2, 2)
    p.drawEllipse(QPointF(0, -64), 3.4, 3.4)
    p.restore()


def _fone_gamer(p, cor, rig=None):
    er = rig if isinstance(rig, dict) and "ear_x" in rig else rig_for_pet("")
    ex = float(er.get("ear_x", 25.8))
    ey = float(er.get("ear_y", -58.2))
    ang = float(er.get("ear_angle", 22.0))
    ew = float(er.get("ear_w", 13.8))
    eh = float(er.get("ear_h", 19.4))
    by = float(er.get("band_y", -69.8))

    def _cup_pt(side, lx, ly):
        rad = math.radians(side * ang)
        ca, sa = math.cos(rad), math.sin(rad)
        return QPointF(side * ex + lx * ca - ly * sa, ey + lx * sa + ly * ca)

    p.save()
    l_hinge = _cup_pt(-1, ew * 0.24, -eh * 0.26)
    r_hinge = _cup_pt(1, -ew * 0.24, -eh * 0.26)
    mid_y = (l_hinge.y() + r_hinge.y()) * 0.5
    ctrl_y = by - max(2.2, (mid_y - by) * 0.42)

    band = QPainterPath()
    band.moveTo(l_hinge)
    band.cubicTo(
        QPointF(l_hinge.x() * 0.62, ctrl_y),
        QPointF(r_hinge.x() * 0.62, ctrl_y),
        r_hinge,
    )
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#11171b"), 6.2, Qt.SolidLine, Qt.RoundCap))
    p.drawPath(band)
    p.setPen(QPen(QColor("#263238"), 4.2, Qt.SolidLine, Qt.RoundCap))
    p.drawPath(band)
    p.setPen(QPen(cor, 1.9, Qt.SolidLine, Qt.RoundCap))
    p.drawPath(band)

    pad = QPainterPath()
    pad_y = by + 1.5
    pad.moveTo(QPointF(-ex * 0.34, pad_y + 1.3))
    pad.quadTo(QPointF(0.0, pad_y - 0.9), QPointF(ex * 0.34, pad_y + 1.3))
    p.setPen(QPen(QColor("#151d23"), 2.8, Qt.SolidLine, Qt.RoundCap))
    p.drawPath(pad)

    for side in (-1, 1):
        p.save()
        p.translate(side * ex, ey)
        p.rotate(side * ang)

        yoke_x = -ew * 0.30 if side > 0 else ew * 0.30
        p.setPen(QPen(QColor("#10161a"), 1.3))
        p.setBrush(QColor("#455a64"))
        p.drawRoundedRect(QRectF(yoke_x - 2.2, -eh * 0.40, 4.4, 6.2), 1.8, 1.8)

        cush_x = -ew * 0.60 if side > 0 else -ew * 0.34
        cushion = QRectF(cush_x, -eh * 0.50, ew * 0.94, eh)
        p.setPen(QPen(QColor("#0e1418"), 1.8))
        p.setBrush(QColor("#161e24"))
        p.drawRoundedRect(cushion, ew * 0.44, ew * 0.44)

        shell_x = -ew * 0.28 if side > 0 else -ew * 0.56
        shell = QRectF(shell_x, -eh * 0.45, ew * 0.84, eh * 0.90)
        sg = QLinearGradient(shell.left(), shell.top(), shell.right(), shell.bottom())
        sg.setColorAt(0.0, QColor("#3d4f58"))
        sg.setColorAt(0.48, QColor("#263238"))
        sg.setColorAt(1.0, QColor("#161f24"))
        p.setBrush(sg)
        p.setPen(QPen(QColor("#10161a"), 1.4))
        p.drawRoundedRect(shell, ew * 0.38, ew * 0.38)

        ring = shell.adjusted(1.3, 1.3, -1.3, -1.3)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(cor, 1.8))
        p.drawRoundedRect(ring, ew * 0.32, ew * 0.32)

        led_x = shell.center().x() + side * 0.7
        glow = QColor(cor)
        glow.setAlpha(95)
        p.setPen(QPen(glow, 3.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(led_x, -eh * 0.16), QPointF(led_x, eh * 0.16))
        p.setPen(QPen(cor.lighter(130), 1.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(led_x, -eh * 0.16), QPointF(led_x, eh * 0.16))

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 120))
        p.drawEllipse(QPointF(shell.center().x() - side * 1.1, -eh * 0.24), 1.3, 2.0)

        p.restore()
    p.restore()


def _juba_neon_fones(p, cor, rig=None):
    er = rig if isinstance(rig, dict) and "ear_x" in rig else rig_for_pet("")
    ex = float(er.get("ear_x", 25.8))
    ey = float(er.get("ear_y", -58.2))
    ang = float(er.get("ear_angle", 22.0))
    ew = float(er.get("ear_w", 13.8)) * 0.72
    eh = float(er.get("ear_h", 19.4)) * 0.78
    p.save()
    for side in (-1, 1):
        p.save()
        p.translate(side * ex, ey)
        p.rotate(side * ang)
        p.setBrush(QColor("#263238"))
        p.setPen(QPen(cor, 1.8))
        p.drawRoundedRect(QRectF(-ew * 0.5, -eh * 0.5, ew, eh), ew * 0.36, ew * 0.36)
        p.restore()
    p.restore()


def _capa(p, cor):
    p.save()
    grad = QLinearGradient(0, -14, 0, 54)
    grad.setColorAt(0.0, cor.lighter(120))
    grad.setColorAt(1.0, cor.darker(135))
    p.setBrush(grad)
    p.setPen(QPen(cor.darker(160), 2))
    poly = QPolygonF([
        QPointF(-24, -14),
        QPointF(-54, 54),
        QPointF(0, 46),
        QPointF(54, 54),
        QPointF(24, -14),
    ])
    p.drawPolygon(poly)
    p.restore()


def _asas(p, cor):
    p.save()
    grad = QLinearGradient(0, -28, 0, 20)
    grad.setColorAt(0.0, cor.lighter(135))
    grad.setColorAt(1.0, cor.darker(118))
    p.setBrush(grad)
    p.setPen(QPen(cor.darker(155), 1.8))
    for side in (-1, 1):
        wing = QPolygonF([
            QPointF(side * 18, -8),
            QPointF(side * 66, -28),
            QPointF(side * 58, 2),
            QPointF(side * 64, 16),
            QPointF(side * 20, 18),
        ])
        p.drawPolygon(wing)
    p.restore()


def _bigode(p, cor):
    p.save()
    p.setBrush(cor)
    p.setPen(QPen(cor.darker(140), 1.2))
    for side in (-1, 1):
        path = QPainterPath()
        path.moveTo(0, -6)
        path.cubicTo(side * 9, -11, side * 20, 0, side * 24, -7)
        path.cubicTo(side * 18, 5, side * 6, 2, 0, -2)
        path.closeSubpath()
        p.drawPath(path)
    p.restore()


def _cartola(p, cor):
    p.save()
    p.setBrush(cor)
    p.setPen(QPen(QColor("#111111"), 1.6))
    p.drawRoundedRect(QRectF(-44, -50, 88, 9), 4, 4)
    p.drawRoundedRect(QRectF(-26, -84, 52, 36), 4, 4)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#e53935"))
    p.drawRect(QRectF(-25, -56, 50, 6))
    p.restore()


def _pirata(p, cor):
    p.save()
    p.setBrush(cor)
    p.setPen(QPen(QColor("#cfd8dc"), 1.5))
    hat = QPainterPath()
    hat.moveTo(-50, -40)
    hat.cubicTo(-36, -74, 36, -74, 50, -40)
    hat.closeSubpath()
    p.drawPath(hat)
    p.setBrush(QColor("#ffffff"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(0, -56), 6, 5)
    p.setPen(QPen(QColor("#ffffff"), 2))
    p.drawLine(QPointF(-8, -48), QPointF(8, -54))
    p.drawLine(QPointF(-8, -54), QPointF(8, -48))
    p.restore()


def _jetpack_harness(p, cor, thrust=0.0, boost=0.0, phase=0.0):
    t = max(0.0, min(1.0, float(thrust)))
    b = max(0.0, min(1.0, float(boost)))
    p.save()
    strap_col = QColor("#263238")
    strap_hi = cor.lighter(135)
    for side in (-1, 1):
        strap = QPainterPath()
        strap.moveTo(side * 21.0, 2.0)
        strap.quadTo(side * 15.5, 14.0, side * 5.2, 22.0)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#11171b"), 5.6, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(strap)
        p.setPen(QPen(strap_col, 4.0, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(strap)
        p.setPen(QPen(strap_hi, 1.0, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(strap)

    clasp = QRectF(-6.8, 17.8, 13.6, 8.6)
    cg = QLinearGradient(-6.8, 17.8, 6.8, 26.4)
    cg.setColorAt(0.0, cor.lighter(155))
    cg.setColorAt(0.5, cor)
    cg.setColorAt(1.0, cor.darker(165))
    p.setBrush(cg)
    p.setPen(QPen(QColor("#141b1f"), 1.3))
    p.drawRoundedRect(clasp, 3.4, 3.4)

    pulse = 0.5 + 0.5 * math.sin(phase * (14.0 if b > 0.25 else 8.0))
    if b > 0.30:
        led_col = QColor(180, 248, 255, int(215 + 40 * pulse))
    elif t > 0.05:
        led_col = QColor(0, 229, 255, int(195 + 55 * pulse))
    else:
        led_col = QColor(77, 208, 225, 165)
    p.setPen(Qt.NoPen)
    if t > 0.05:
        p.setBrush(QColor(0, 229, 255, int(55 + 65 * max(t, b))))
        p.drawEllipse(QPointF(0.0, 22.1), 5.8 + 2.2 * b, 4.2 + 1.4 * b)
    p.setBrush(led_col)
    p.drawEllipse(QPointF(0.0, 22.1), 2.6 + 0.6 * b, 2.2 + 0.5 * b)
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QPointF(-0.5, 21.6), 0.95, 0.85)
    p.restore()


def _jetpack(p, cor, thrust=0.0, phase=0.0, vector_vx=0.0, boost=0.0, fuel=1.0, flare=False):
    p.save()
    t = max(0.0, min(1.0, float(thrust)))
    b = max(0.0, min(1.0, float(boost)))
    f_lvl = max(0.0, min(1.0, float(fuel)))
    vec_ang = max(-16.0, min(16.0, -float(vector_vx) * 0.044)) if t > 0.05 else 0.0

    chassis_g = QLinearGradient(-30.0, -24.0, 30.0, 22.0)
    chassis_g.setColorAt(0.0, cor.lighter(150))
    chassis_g.setColorAt(0.45, cor.darker(110))
    chassis_g.setColorAt(1.0, cor.darker(175))
    p.setBrush(chassis_g)
    p.setPen(QPen(cor.darker(210), 1.6))
    p.drawRoundedRect(QRectF(-29.0, -21.0, 58.0, 40.0), 11.0, 11.0)

    p.setPen(QPen(QColor("#1c262b"), 1.3))
    p.setBrush(QColor("#263238"))
    p.drawRoundedRect(QRectF(-22.0, -15.0, 44.0, 28.0), 7.0, 7.0)

    p.setPen(QPen(QColor("#37474f"), 3.2, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(-21.0, -22.0), QPointF(-10.0, -6.0))
    p.drawLine(QPointF(21.0, -22.0), QPointF(10.0, -6.0))

    p.setPen(Qt.NoPen)
    core_pulse = 0.5 + 0.5 * math.sin(phase * (15.0 if b > 0.25 else 9.0))
    if t > 0.05:
        glow_r = 12.5 + 5.0 * max(t, b)
        rg = QRadialGradient(QPointF(0.0, -1.0), glow_r)
        rg.setColorAt(0.0, QColor(200, 252, 255, int(190 + 60 * core_pulse)))
        rg.setColorAt(0.5, QColor(0, 229, 255, int(125 + 60 * b)))
        rg.setColorAt(1.0, QColor(0, 176, 255, 0))
        p.setBrush(rg)
        p.drawEllipse(QPointF(0.0, -1.0), glow_r, glow_r)
    reactor_col = QColor(0, 229, 255, int(195 + 55 * core_pulse)) if t > 0.05 else QColor(77, 208, 225, 165)
    p.setBrush(reactor_col)
    p.drawEllipse(QPointF(0.0, -1.0), 6.8 + 1.8 * t, 6.8 + 1.8 * t)
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QPointF(0.0, -1.0), 3.3 + 0.7 * b, 3.3 + 0.7 * b)

    for side in (-1, 1):
        cx = side * 37.0
        splay = (side * 6.5) if flare else 0.0
        p.save()
        p.translate(cx, 0.0)
        p.rotate(vec_ang * 0.52 + splay)

        p.setPen(QPen(cor.darker(190), 1.4))
        p.setBrush(cor.darker(140))
        strut_x = -8.5 if side > 0 else -9.5
        p.drawRoundedRect(QRectF(strut_x, -12.0, 18.0, 18.0), 4.0, 4.0)

        wing = QPainterPath()
        wing.moveTo(side * 8.5, -21.0)
        wing.quadTo(side * 24.5, -8.0, side * 25.5, 10.5)
        wing.lineTo(side * 21.0, 21.5)
        wing.quadTo(side * 14.0, 19.0, side * 8.5, 16.5)
        wing.closeSubpath()
        fin_g = QLinearGradient(0.0, -21.0, side * 25.5, 21.5)
        if b > 0.30:
            fin_g.setColorAt(0.0, QColor("#ffab40"))
            fin_g.setColorAt(0.55, QColor("#ff7043"))
            fin_g.setColorAt(1.0, QColor("#00e5ff"))
        else:
            fin_g.setColorAt(0.0, QColor("#ff9e66"))
            fin_g.setColorAt(0.6, QColor("#ff7043"))
            fin_g.setColorAt(1.0, QColor("#c63c12"))
        p.setBrush(fin_g)
        p.setPen(QPen(QColor("#78200a"), 1.35))
        p.drawPath(wing)

        p.setPen(QPen(QColor(255, 255, 255, 155), 1.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(side * 10.5, -16.5), QPointF(side * 22.0, 7.0))

        pod_g = QLinearGradient(-12.0, -32.0, 12.0, 28.0)
        pod_g.setColorAt(0.0, cor.lighter(185))
        pod_g.setColorAt(0.32, cor.lighter(120))
        pod_g.setColorAt(0.68, cor.darker(120))
        pod_g.setColorAt(1.0, cor.darker(180))
        p.setBrush(pod_g)
        p.setPen(QPen(cor.darker(215), 1.65))
        p.drawRoundedRect(QRectF(-11.5, -32.0, 23.0, 58.0), 10.5, 10.5)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1c262b"))
        p.drawRoundedRect(QRectF(-7.5, -30.0, 15.0, 5.5), 2.5, 2.5)
        p.setPen(QPen(QColor("#546e7a"), 1.0))
        p.drawLine(QPointF(-5.5, -27.2), QPointF(5.5, -27.2))

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 155))
        p.drawRoundedRect(QRectF(-7.2, -22.5, 3.8, 34.0), 1.9, 1.9)
        p.setBrush(QColor("#ff7043"))
        p.drawRect(QRectF(-10.5, -15.5, 21.0, 4.8))

        bar_x = side * 3.0 - 2.0
        p.setBrush(QColor(12, 18, 22, 220))
        p.drawRoundedRect(QRectF(bar_x, -6.5, 4.0, 21.0), 1.8, 1.8)
        fill_h = max(2.0, 18.6 * f_lvl)
        if f_lvl > 0.50:
            led_bar_col = QColor("#00e5ff" if t > 0.05 else "#4dd0e1")
        elif f_lvl > 0.22:
            led_bar_col = QColor("#ffd54f")
        else:
            led_bar_col = QColor("#ff5252" if (int(phase * 10.0) % 2 == 0) else "#ff8a80")
        p.setBrush(led_bar_col)
        p.drawRoundedRect(QRectF(bar_x + 0.6, 13.5 - fill_h, 2.8, fill_h), 1.2, 1.2)

        nozzle_g = QLinearGradient(-11.0, 25.0, 11.0, 36.5)
        nozzle_g.setColorAt(0.0, QColor("#37474f"))
        nozzle_g.setColorAt(0.5, QColor("#263238"))
        nozzle_g.setColorAt(1.0, QColor("#10171b"))
        nozzle_w = 12.2 if flare else 11.2
        nozzle = QPolygonF([
            QPointF(-8.5, 25.0),
            QPointF(8.5, 25.0),
            QPointF(nozzle_w, 36.5),
            QPointF(-nozzle_w, 36.5),
        ])
        p.setBrush(nozzle_g)
        p.setPen(QPen(QColor("#0c1114"), 1.4))
        p.drawPolygon(nozzle)
        p.setPen(QPen(QColor("#546e7a"), 1.0))
        p.drawLine(QPointF(-9.2, 30.5), QPointF(9.2, 30.5))

        if t > 0.05:
            rim_col = QColor(180, 248, 255, int(205 + 50 * b)) if b > 0.35 else QColor(255, 196, 88, int(195 + 60 * t))
            p.setPen(QPen(rim_col, 2.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(-(nozzle_w - 2.0), 35.4), QPointF(nozzle_w - 2.0, 35.4))

            p.save()
            p.translate(0.0, 36.2)
            p.rotate(vec_ang * 0.45)
            flicker = 1.0 + 0.14 * math.sin(phase * 34.0 + side * 1.6) + 0.07 * math.cos(phase * 53.0)
            outer_len = (24.0 + 32.0 * t + 12.0 * b) * flicker
            mid_len = outer_len * (0.74 + 0.08 * b)
            inner_len = outer_len * (0.48 + 0.08 * b)
            w_scale = 1.15 if flare else (1.0 + 0.14 * b)

            halo_r_x = (14.5 + 6.5 * max(t, b)) * w_scale
            halo_r_y = outer_len * 0.56
            hg = QRadialGradient(QPointF(0.0, outer_len * 0.30), max(halo_r_x, halo_r_y))
            if b > 0.30:
                hg.setColorAt(0.0, QColor(180, 252, 255, int(95 + 75 * b)))
                hg.setColorAt(0.55, QColor(0, 212, 255, int(58 + 42 * b)))
                hg.setColorAt(1.0, QColor(0, 176, 255, 0))
            else:
                hg.setColorAt(0.0, QColor(255, 224, 130, int(85 + 55 * t)))
                hg.setColorAt(0.55, QColor(255, 138, 61, int(48 + 38 * t)))
                hg.setColorAt(1.0, QColor(255, 87, 34, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(hg)
            p.drawEllipse(QPointF(0.0, outer_len * 0.32), halo_r_x, halo_r_y)

            ow = 10.2 * w_scale
            outer_path = QPainterPath()
            outer_path.moveTo(-ow, 0.0)
            outer_path.cubicTo(-ow * 1.08, outer_len * 0.34, -ow * 0.45, outer_len * 0.78, 0.0, outer_len)
            outer_path.cubicTo(ow * 0.45, outer_len * 0.78, ow * 1.08, outer_len * 0.34, ow, 0.0)
            outer_path.closeSubpath()
            fg = QLinearGradient(0.0, 0.0, 0.0, outer_len)
            fg.setColorAt(0.0, QColor(255, 245, 157, 252))
            fg.setColorAt(0.38, QColor(255, 138, 61, 242))
            fg.setColorAt(0.76, QColor(255, 82, 34, 185))
            fg.setColorAt(1.0, QColor(255, 61, 0, 15))
            p.setBrush(fg)
            p.drawPath(outer_path)

            mw = 6.8 * w_scale
            mid_path = QPainterPath()
            mid_path.moveTo(-mw, 0.0)
            mid_path.cubicTo(-mw * 1.02, mid_len * 0.35, -mw * 0.38, mid_len * 0.78, 0.0, mid_len)
            mid_path.cubicTo(mw * 0.38, mid_len * 0.78, mw * 1.02, mid_len * 0.35, mw, 0.0)
            mid_path.closeSubpath()
            mg = QLinearGradient(0.0, 0.0, 0.0, mid_len)
            mg.setColorAt(0.0, QColor(235, 252, 255, 250))
            mg.setColorAt(0.55, QColor(0, 229, 255, int(200 + 48 * b)))
            mg.setColorAt(1.0, QColor(0, 176, 255, 25))
            p.setBrush(mg)
            p.drawPath(mid_path)

            iw = 3.6 * w_scale
            inner_path = QPainterPath()
            inner_path.moveTo(-iw, 0.0)
            inner_path.quadTo(-iw * 0.7, inner_len * 0.55, 0.0, inner_len)
            inner_path.quadTo(iw * 0.7, inner_len * 0.55, iw, 0.0)
            inner_path.closeSubpath()
            p.setBrush(QColor(255, 255, 255, 250))
            p.drawPath(inner_path)

            diamond_cnt = 3 if b > 0.30 else 2
            for k in range(1, diamond_cnt + 1):
                dy = inner_len * (0.48 + 0.36 * k)
                if dy < outer_len * 0.88:
                    dw = max(1.8, (5.4 - k * 1.1 + 1.2 * b) * (0.85 + 0.22 * math.sin(phase * 42.0 + k)))
                    p.setBrush(QColor(232, 252, 255, int(195 + 50 * b)))
                    diamond = QPolygonF([
                        QPointF(0.0, dy - dw),
                        QPointF(dw * 0.85, dy),
                        QPointF(0.0, dy + dw),
                        QPointF(-dw * 0.85, dy),
                    ])
                    p.drawPolygon(diamond)

            if b > 0.35:
                ring_y = outer_len * (0.26 + 0.22 * ((phase * 3.5) % 1.0))
                ring_w = 8.5 + 5.0 * b
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(180, 248, 255, int(130 * b)), 1.5))
                p.drawEllipse(QPointF(0.0, ring_y), ring_w, 2.8)
            p.restore()
        p.restore()
    p.restore()


def _draw_heart_eyes(p, eye_sep, cy):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ff4081"))
    for side in (-1, 1):
        cx = side * eye_sep
        heart = QPainterPath()
        heart.moveTo(cx, cy + 12)
        heart.cubicTo(cx - 17, cy + 1, cx - 16, cy - 14, cx, cy - 5)
        heart.cubicTo(cx + 16, cy - 14, cx + 17, cy + 1, cx, cy + 12)
        p.drawPath(heart)
        p.setBrush(QColor("#ff80ab"))
        p.drawEllipse(QPointF(cx - 5, cy - 4), 2.8, 2.2)
        p.setBrush(QColor("#ff4081"))
    p.restore()


def _coroa_quantica(p, cor):
    p.save()
    p.setBrush(cor)
    p.setPen(QPen(QColor("#e0f7fa"), 1.6))
    poly = QPolygonF([
        QPointF(-26, -46),
        QPointF(-30, -68),
        QPointF(-14, -56),
        QPointF(0, -76),
        QPointF(14, -56),
        QPointF(30, -68),
        QPointF(26, -46),
    ])
    p.drawPolygon(poly)
    p.setBrush(QColor("#ffffff"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(0, -60), 4.0, 4.0)
    p.restore()


def _asas_fotonicas(p, cor):
    p.save()
    c1 = QColor(cor)
    c1.setAlpha(185)
    p.setBrush(c1)
    p.setPen(QPen(QColor("#ffffff"), 1.5))
    for side in (-1, 1):
        w1 = QPolygonF([
            QPointF(side * 18, -10),
            QPointF(side * 72, -32),
            QPointF(side * 62, -2),
            QPointF(side * 70, 14),
            QPointF(side * 20, 18),
        ])
        p.drawPolygon(w1)
    p.restore()


def _visor_holografico(p, cor):
    p.save()
    fill = QColor(cor)
    fill.setAlpha(95)
    p.setBrush(fill)
    p.setPen(QPen(cor.lighter(140), 2.0))
    p.drawRoundedRect(QRectF(-38, -12, 76, 24), 9, 9)
    p.setPen(QPen(QColor("#ffffff"), 1.4))
    p.drawLine(QPointF(-30, -3), QPointF(30, -3))
    p.drawLine(QPointF(-18, 4), QPointF(18, 4))
    p.restore()


def _colar_runico(p, cor):
    p.save()
    p.setPen(QPen(cor, 2.2))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-24, -10, 48, 22), 200 * 16, 140 * 16)
    p.setBrush(QColor("#00e5ff"))
    p.setPen(QPen(cor, 1.4))
    p.drawPolygon(QPolygonF([QPointF(0, 8), QPointF(5.5, 15.5), QPointF(0, 23), QPointF(-5.5, 15.5)]))
    p.restore()


def _aura_singularidade(p, cor):
    p.save()
    p.setBrush(Qt.NoBrush)
    for expand, alpha, width in ((16, 48, 7), (10, 95, 4), (5, 165, 2.5)):
        c = QColor(cor)
        c.setAlpha(alpha)
        p.setPen(QPen(c, width, Qt.DashLine if expand == 16 else Qt.SolidLine))
        p.drawEllipse(QPointF(0, -6), BODY_W * 0.56 + expand, BODY_H * 0.60 + expand)
    p.restore()


def _antena_cosmica(p, cor):
    p.save()
    p.setPen(QPen(cor, 3.0, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -38), QPointF(0, -66))
    p.setBrush(QColor("#ffffff"))
    p.setPen(QPen(cor, 2.2))
    p.drawEllipse(QPointF(0, -69), 5.6, 5.6)
    p.restore()


def _colar_pizza(p, cor):
    p.save()
    p.setPen(QPen(QColor("#c62828"), 2.2, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-24, -10, 48, 22), 200 * 16, 140 * 16)
    p.setPen(QPen(QColor("#8d4e15"), 1.5))
    p.setBrush(cor)
    slice_poly = QPolygonF([QPointF(-8, 10), QPointF(8, 10), QPointF(0, 27)])
    p.drawPolygon(slice_poly)
    p.setPen(QPen(QColor("#d9822b"), 2.6, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(-8, 10), QPointF(8, 10))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#d32f2f"))
    p.drawEllipse(QPointF(-2.2, 15.5), 1.8, 1.8)
    p.drawEllipse(QPointF(2.5, 17.0), 1.6, 1.6)
    p.drawEllipse(QPointF(0.0, 21.5), 1.5, 1.5)
    p.restore()


def _juba_neon(p, cor):
    p.save()
    glow = QColor(cor)
    glow.setAlpha(95)
    p.setPen(QPen(glow, 4.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(cor)
    tuft = QPolygonF([
        QPointF(-24, -40),
        QPointF(-15, -62),
        QPointF(-4, -52),
        QPointF(6, -68),
        QPointF(15, -52),
        QPointF(26, -60),
        QPointF(22, -38),
    ])
    p.drawPolygon(tuft)
    p.setPen(QPen(cor.darker(150), 1.8))
    p.drawPolygon(tuft)
    p.restore()


def _coleira_goodboy(p, cor):
    p.save()
    p.setPen(QPen(cor.darker(145), 1.6))
    p.setBrush(cor)
    p.drawRoundedRect(QRectF(-25, -2, 50, 9), 4.5, 4.5)
    p.setBrush(QColor("#ffd54f"))
    p.setPen(QPen(QColor("#b28704"), 1.5))
    p.drawEllipse(QPointF(0, 11.5), 6.5, 6.5)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#8d5b00"))
    p.drawEllipse(QPointF(0, 12.8), 2.4, 1.9)
    for ox, oy in ((-2.6, 9.2), (0.0, 8.2), (2.6, 9.2)):
        p.drawEllipse(QPointF(ox, oy), 1.0, 1.0)
    p.restore()


def _chapeu_chef(p, cor):
    p.save()
    p.translate(-6, -44)
    p.rotate(-10)
    p.setPen(QPen(QColor("#455a64"), 1.8))
    p.setBrush(cor)
    p.drawEllipse(QPointF(-14, -16), 11, 10)
    p.drawEllipse(QPointF(0, -21), 13, 12)
    p.drawEllipse(QPointF(14, -16), 11, 10)
    p.drawRoundedRect(QRectF(-18, -14, 36, 15), 4, 4)
    p.setBrush(QColor("#14b8a6"))
    p.setPen(QPen(QColor("#0f766e"), 1.4))
    p.drawRoundedRect(QRectF(-18, -3, 36, 6), 2, 2)
    p.restore()


def _chifres_dragao(p, cor):
    p.save()
    p.setPen(QPen(cor.darker(140), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(cor)
    for side in (-1, 1):
        horn = QPolygonF([
            QPointF(side * 22, -43),
            QPointF(side * 36, -68),
            QPointF(side * 29, -56),
            QPointF(side * 12, -45),
        ])
        p.drawPolygon(horn)
    p.setPen(QPen(QColor("#d4eefc"), 2.6, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(-8, -38), QPointF(0, -45))
    p.drawLine(QPointF(0, -45), QPointF(8, -38))
    p.restore()


def draw_zzz(p, cx, cy, now, cor=EYE):
    for i in range(ZZZ_COUNT):
        t = ((now / ZZZ_PERIOD) + i / ZZZ_COUNT) % 1.0
        x = cx + BODY_W * 0.32 + 34 * t + 5 * math.sin(t * math.tau * 1.5)
        y = cy - BODY_H * 0.42 - 44 * t
        size = 8 + 9 * t
        alpha = int(255 * min(1.0, t * 5) * (1.0 - t) ** 0.6)
        color = QColor(cor)
        color.setAlpha(alpha)
        p.save()
        p.translate(x, y)
        p.rotate(-12 + 10 * math.sin(t * math.tau))
        p.setPen(color)
        p.setFont(QFont("Consolas", int(size), QFont.Bold))
        p.drawText(QRectF(-20, -20, 40, 40), Qt.AlignCenter, "Z")
        p.restore()
