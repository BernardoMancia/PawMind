from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainterPath, QPen, QRadialGradient

FULLBODY_RECT = QRectF(-80.0, -86.0, 160.0, 160.0)

FURRY_RIGS: dict[str, dict] = {
    "palacio": {
        "lx": -13.8,
        "rx": 13.8,
        "ey": -36.5,
        "ew": 14.8,
        "eh": 16.0,
        "brow_y": -47.5,
        "mouth_x": 0.0,
        "mouth_y": -16.2,
        "mouth_w": 9.6,
        "mouth_max_open": 5.2,
        "mask_y0": -21.0,
        "mask_mid_y": -19.4,
        "mask_y1": -10.0,
        "mask_rx_top": 15.0,
        "mask_rx_bot": 9.0,
        "philtrum_y0": -20.0,
        "muzzle_color": "#ece9dd",
        "has_open_base": False,
        "snout_top_y": None,
        "cheek_x": 25.0,
        "cheek_y": -26.0,
        "lid_color": "#534f4a",
        "lid_ink": "#161412",
        "hat_y": -79.0,
        "glasses_y": -36.5,
        "collar_y": -4.0,
        "ear_x": 27.2,
        "ear_y": -62.2,
        "ear_angle": 27.0,
        "ear_w": 14.2,
        "ear_h": 20.0,
        "band_y": -74.2,
        "tail_style": "raccoon",
        "tail_base": "#6f6d6c",
        "tail_accent": "#2d2a2a",
        "rects": {
            "head": (-43.12, -80.38, 86.25, 75.47),
            "torso": (-26.56, -12.41, 52.97, 59.06),
            "larm": (-48.91, -5.84, 31.56, 38.12),
            "rarm": (17.50, -5.69, 31.41, 37.19),
            "lleg": (-26.25, 34.47, 26.56, 33.91),
            "rleg": (-0.31, 34.47, 26.56, 33.91),
        },
        "pivots": {
            "neck": (0.0, -7.56),
            "larm": (-23.12, 1.19),
            "rarm": (23.12, 1.19),
            "lleg": (-12.81, 41.81),
            "rleg": (12.81, 41.81),
            "tail": (9.38, 35.09),
        },
    },
    "lupy": {
        "lx": -11.2,
        "rx": 11.2,
        "ey": -42.5,
        "ew": 12.8,
        "eh": 14.5,
        "brow_y": -53.0,
        "mouth_x": 0.0,
        "mouth_y": -26.0,
        "mouth_w": 8.6,
        "mouth_max_open": 5.4,
        "mask_y0": -32.2,
        "mask_mid_y": -28.6,
        "mask_y1": -19.0,
        "mask_rx_top": 13.6,
        "mask_rx_bot": 7.4,
        "philtrum_y0": -29.2,
        "muzzle_color": "#ece9da",
        "has_open_base": True,
        "snout_top_y": None,
        "cheek_x": 21.5,
        "cheek_y": -33.0,
        "lid_color": "#b8bec2",
        "lid_ink": "#202830",
        "hat_y": -80.0,
        "glasses_y": -42.5,
        "collar_y": -6.0,
        "ear_x": 22.5,
        "ear_y": -66.5,
        "ear_angle": 15.0,
        "ear_w": 13.0,
        "ear_h": 18.6,
        "band_y": -76.5,
        "tail_style": "wolf_neon",
        "tail_base": "#8e969e",
        "tail_accent": "#22f0ff",
        "rects": {
            "head": (-37.03, -80.38, 73.91, 80.47),
            "torso": (-22.66, -10.06, 45.47, 55.47),
            "larm": (-37.03, -10.22, 23.44, 50.00),
            "rarm": (13.75, -10.06, 23.12, 49.84),
            "lleg": (-26.72, 33.22, 25.62, 35.16),
            "rleg": (0.94, 33.22, 25.62, 35.16),
        },
        "pivots": {
            "neck": (0.0, -13.81),
            "larm": (-19.38, -4.75),
            "rarm": (19.38, -4.75),
            "lleg": (-11.56, 40.56),
            "rleg": (11.56, 40.56),
            "tail": (9.69, 34.31),
        },
    },
    "dokkie": {
        "lx": -12.5,
        "rx": 12.5,
        "ey": -42.0,
        "ew": 13.8,
        "eh": 15.0,
        "brow_y": -52.5,
        "mouth_x": 0.0,
        "mouth_y": -23.2,
        "mouth_w": 10.2,
        "mouth_max_open": 7.2,
        "mask_y0": -31.5,
        "mask_mid_y": -26.5,
        "mask_y1": -12.6,
        "mask_rx_top": 15.6,
        "mask_rx_bot": 8.8,
        "philtrum_y0": -27.2,
        "muzzle_color": "#f8f8f3",
        "has_open_base": True,
        "snout_top_y": None,
        "cheek_x": 23.5,
        "cheek_y": -31.0,
        "lid_color": "#f7f7f2",
        "lid_ink": "#1d2733",
        "hat_y": -80.0,
        "glasses_y": -42.0,
        "collar_y": -9.0,
        "ear_x": 22.8,
        "ear_y": -65.2,
        "ear_angle": 15.0,
        "ear_w": 13.0,
        "ear_h": 18.6,
        "band_y": -76.0,
        "tail_style": "husky",
        "tail_base": "#66b5f5",
        "tail_accent": "#f8f9fc",
        "rects": {
            "head": (-33.28, -80.38, 66.41, 70.47),
            "torso": (-23.59, -16.47, 47.34, 58.91),
            "larm": (-46.56, -10.69, 32.19, 44.22),
            "rarm": (14.53, -10.69, 31.88, 44.22),
            "lleg": (-26.25, 27.28, 26.88, 41.09),
            "rleg": (-0.62, 27.28, 26.56, 41.09),
        },
        "pivots": {
            "neck": (0.0, -11.94),
            "larm": (-20.00, -1.62),
            "rarm": (20.00, -1.62),
            "lleg": (-12.50, 35.56),
            "rleg": (12.50, 35.56),
            "tail": (10.00, 32.44),
        },
    },
    "delphy": {
        "lx": -12.0,
        "rx": 12.0,
        "ey": -30.5,
        "ew": 13.2,
        "eh": 13.8,
        "brow_y": -41.0,
        "mouth_x": 0.0,
        "mouth_y": -13.4,
        "mouth_w": 8.4,
        "mouth_max_open": 4.4,
        "mask_y0": -18.5,
        "mask_mid_y": -15.6,
        "mask_y1": -8.8,
        "mask_rx_top": 13.4,
        "mask_rx_bot": 7.5,
        "philtrum_y0": -16.2,
        "muzzle_color": "#f6ebd5",
        "has_open_base": False,
        "snout_top_y": None,
        "cheek_x": 23.0,
        "cheek_y": -21.0,
        "lid_color": "#5e646a",
        "lid_ink": "#1c1f24",
        "hat_y": -82.0,
        "glasses_y": -30.5,
        "collar_y": -5.0,
        "ear_x": 24.6,
        "ear_y": -59.5,
        "ear_angle": 21.0,
        "ear_w": 13.0,
        "ear_h": 18.6,
        "band_y": -70.2,
        "tail_style": "fox_chef",
        "tail_base": "#4c5158",
        "tail_accent": "#f6ebd5",
        "rects": {
            "head": (-34.84, -80.38, 69.38, 74.84),
            "torso": (-22.97, -11.31, 46.09, 59.84),
            "larm": (-45.47, -3.34, 31.41, 36.88),
            "rarm": (14.22, -3.34, 31.09, 36.88),
            "lleg": (-26.09, 35.09, 26.72, 33.28),
            "rleg": (-0.62, 35.09, 26.41, 33.28),
        },
        "pivots": {
            "neck": (0.0, -8.19),
            "larm": (-19.69, 1.19),
            "rarm": (19.69, 1.19),
            "lleg": (-11.25, 42.44),
            "rleg": (11.25, 42.44),
            "tail": (9.69, 36.66),
        },
    },
    "luke": {
        "lx": -11.6,
        "rx": 11.6,
        "ey": -38.0,
        "ew": 14.0,
        "eh": 15.8,
        "brow_y": -49.0,
        "mouth_x": 0.0,
        "mouth_y": -21.0,
        "mouth_w": 7.6,
        "mouth_max_open": 4.6,
        "mask_y0": -21.8,
        "mask_mid_y": -21.8,
        "mask_y1": -15.4,
        "mask_rx_top": 7.2,
        "mask_rx_bot": 6.4,
        "philtrum_y0": None,
        "muzzle_color": "#e9f6fc",
        "has_open_base": True,
        "snout_top_y": -21.8,
        "snout_color": "#39b8f2",
        "cheek_x": 22.5,
        "cheek_y": -28.0,
        "lid_color": "#39b9f4",
        "lid_ink": "#173042",
        "hat_y": -80.0,
        "glasses_y": -38.0,
        "collar_y": -10.0,
        "ear_x": 29.0,
        "ear_y": -59.0,
        "ear_angle": 31.0,
        "ear_w": 13.6,
        "ear_h": 19.4,
        "band_y": -70.6,
        "tail_style": "dragon",
        "tail_base": "#36b6f4",
        "tail_accent": "#f1f9fe",
        "rects": {
            "head": (-38.91, -80.38, 77.81, 68.28),
            "torso": (-22.03, -18.19, 44.22, 60.62),
            "larm": (-47.50, 0.41, 34.38, 35.47),
            "rarm": (13.28, 0.41, 34.22, 35.47),
            "lleg": (-27.34, 27.59, 27.97, 40.78),
            "rleg": (-0.62, 27.59, 27.81, 40.78),
            "lwing": (-50.94, -22.41, 38.28, 36.09),
            "rwing": (12.81, -22.41, 38.12, 36.09),
        },
        "pivots": {
            "neck": (0.0, -14.12),
            "larm": (-18.44, 6.81),
            "rarm": (18.44, 6.81),
            "lleg": (-12.50, 35.88),
            "rleg": (12.50, 35.88),
            "tail": (10.00, 32.12),
            "lwing": (-19.06, -3.81),
            "rwing": (19.06, -3.81),
        },
    },
}

DEFAULT_FURRY_RIG: dict = {
    "lx": -12.5,
    "rx": 12.5,
    "ey": -36.0,
    "ew": 13.5,
    "eh": 14.5,
    "brow_y": -46.5,
    "mouth_x": 0.0,
    "mouth_y": -18.0,
    "mouth_w": 8.6,
    "mouth_max_open": 5.2,
    "mask_y0": -21.0,
    "mask_mid_y": -20.0,
    "mask_y1": -11.0,
    "mask_rx_top": 11.5,
    "mask_rx_bot": 8.2,
    "philtrum_y0": -20.5,
    "muzzle_color": "#f5efe6",
    "has_open_base": False,
    "snout_top_y": None,
    "cheek_x": 22.0,
    "cheek_y": -26.0,
    "lid_color": "#7b8a82",
    "lid_ink": "#1c2420",
    "hat_y": -76.0,
    "glasses_y": -36.0,
    "collar_y": -6.0,
    "ear_x": 25.8,
    "ear_y": -58.2,
    "ear_angle": 22.0,
    "ear_w": 13.8,
    "ear_h": 19.4,
    "band_y": -69.8,
    "tail_style": "fox_chef",
    "tail_base": "#63e56f",
    "tail_accent": "#f5efe6",
    "pivots": {
        "neck": (0.0, -8.0),
        "larm": (-18.0, 2.0),
        "rarm": (18.0, 2.0),
        "lleg": (-11.0, 38.0),
        "rleg": (11.0, 38.0),
        "tail": (10.0, 34.0),
    },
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


def compute_fullbody_pose(
    *,
    now: float = 0.0,
    emotion: str = "observando",
    walk_vx: float = 0.0,
    walk_vy: float = 0.0,
    walk_phase: float = 0.0,
    walk_blend: float | None = None,
    grounded: bool = True,
    flying: bool = False,
    jetpack_thrust: float = 0.0,
    jetpack_boost: float = 0.0,
    held: bool = False,
    dancing: bool = False,
    waiting_user: bool = False,
    sitting: bool = False,
    speaking: bool = False,
    carinho: bool = False,
    anim: str = "",
    anim_prog: float = 0.0,
    anim_dir: float = 1.0,
    audio_groove: float = 0.0,
    audio_beat: float = 0.0,
    gaze=(0.0, 0.0),
    tail_phase: float | None = None,
) -> dict:
    emo = str(emotion or "observando").lower()
    gx = max(-1.0, min(1.0, float(gaze[0])))
    gy = max(-1.0, min(1.0, float(gaze[1])))

    breath = math.sin(now * (1.45 if emo == "dormindo" else 2.25))
    body_dx = 0.0
    body_dy = 0.9 * breath
    torso_rot = 0.0
    torso_sx = 1.0 - 0.015 * breath
    torso_sy = 1.0 + 0.018 * breath
    head_rot = gx * 4.5 + math.sin(now * 1.1) * 1.4
    head_dy = -0.7 * breath
    larm_rot = 3.0 * breath
    rarm_rot = -3.0 * breath
    lleg_rot = 0.0
    rleg_rot = 0.0
    lleg_dy = 0.0
    rleg_dy = 0.0
    tail_speed = 3.2
    tail_amp = 11.0
    tail_bias = 0.0
    wing_flap = math.sin(now * 2.6) * 5.0
    shadow_scale = 1.0
    shadow_alpha = 68

    can_walk = grounded and not flying and not held and not waiting_user and not sitting
    if walk_blend is None:
        raw_blend = min(1.0, max(0.0, (abs(walk_vx) - 4.0) / 36.0)) if can_walk else 0.0
    else:
        raw_blend = min(1.0, max(0.0, float(walk_blend))) if can_walk else 0.0
    w_blend = raw_blend * raw_blend * (3.0 - 2.0 * raw_blend)
    walking = w_blend > 0.015
    walk_spd = min(1.0, abs(walk_vx) / 175.0) * w_blend
    walk_dir = 1.0 if walk_vx >= 0.0 else -1.0

    if emo == "dormindo":
        body_dy = 12.0 + 1.4 * breath
        head_rot = 9.0 + 2.5 * breath
        head_dy = 3.2 + 0.8 * breath
        larm_rot = -14.0 + 1.8 * breath
        rarm_rot = 14.0 - 1.8 * breath
        lleg_rot = 38.0
        rleg_rot = -38.0
        lleg_dy = -5.5
        rleg_dy = -5.5
        tail_speed = 1.2
        tail_amp = 4.5
        tail_bias = -18.0
        wing_flap = -8.0 + 2.0 * breath
        shadow_scale = 1.12
    elif flying:
        t_lvl = max(0.0, min(1.0, float(jetpack_thrust)))
        b_lvl = max(0.0, min(1.0, float(jetpack_boost)))
        climb = max(-1.0, min(1.0, -float(walk_vy) / 260.0))
        hover = math.sin(now * (7.2 + 2.8 * b_lvl))
        body_dy = hover * (3.2 - 1.4 * b_lvl) - 2.2 * max(0.0, climb)
        torso_rot = max(-18.0, min(18.0, walk_vx * (0.044 + 0.012 * b_lvl)))
        torso_sx = 1.0 - 0.028 * b_lvl
        torso_sy = 1.0 + 0.036 * b_lvl
        head_rot = -torso_rot * 0.42 + gx * 4.5 + max(-6.0, min(6.0, walk_vx * 0.015))
        head_dy = -1.2 * b_lvl - 0.8 * max(0.0, climb)
        sweep = 16.0 * b_lvl + 10.0 * max(0.0, climb)
        larm_rot = 22.0 + sweep + math.sin(now * 8.5) * (7.5 - 3.5 * b_lvl)
        rarm_rot = -22.0 - sweep - math.sin(now * 8.5) * (7.5 - 3.5 * b_lvl)
        trail = max(-22.0, min(22.0, -walk_vx * 0.056))
        tuck = 8.0 * b_lvl + 6.0 * max(0.0, climb)
        lleg_rot = 12.0 + trail + tuck + math.sin(now * 9.5) * (8.5 - 4.0 * b_lvl)
        rleg_rot = -12.0 + trail - tuck - math.sin(now * 9.5) * (8.5 - 4.0 * b_lvl)
        lleg_dy = -2.2 - 1.8 * b_lvl
        rleg_dy = -2.2 - 1.8 * b_lvl
        tail_speed = 9.5 + 4.5 * b_lvl
        tail_amp = 14.0 + 4.0 * t_lvl
        tail_bias = max(-24.0, min(24.0, -walk_vx * 0.06))
        wing_flap = math.sin(now * (16.0 + 6.0 * b_lvl)) * (26.0 + 6.0 * b_lvl)
        shadow_scale = max(0.32, 0.56 - 0.14 * t_lvl)
        shadow_alpha = int(max(12, 26 - 10 * t_lvl))
    elif held:
        swing = math.sin(now * 7.0)
        larm_rot = 48.0 + swing * 12.0
        rarm_rot = -48.0 + swing * 12.0
        lleg_rot = 10.0 + swing * 14.0
        rleg_rot = -10.0 - swing * 14.0
        tail_speed = 7.5
        tail_amp = 14.0
        wing_flap = math.sin(now * 12.0) * 18.0
        shadow_scale = 0.45
        shadow_alpha = 20
    elif not grounded:
        larm_rot = 42.0
        rarm_rot = -42.0
        lleg_rot = 18.0
        rleg_rot = -18.0
        lleg_dy = -4.0
        rleg_dy = -4.0
        wing_flap = math.sin(now * 14.0) * 22.0
        shadow_scale = 0.65
        shadow_alpha = 32
    elif dancing:
        beat = math.sin(now * 10.5)
        hop = abs(math.sin(now * 10.5))
        body_dy = -hop * 9.5
        torso_rot = beat * 9.0
        head_rot = -beat * 7.5
        larm_rot = 48.0 + beat * 42.0
        rarm_rot = -48.0 + beat * 42.0
        lleg_rot = beat * 16.0
        rleg_rot = -beat * 16.0
        lleg_dy = -max(0.0, beat) * 5.0
        rleg_dy = -max(0.0, -beat) * 5.0
        tail_speed = 11.0
        tail_amp = 22.0
        wing_flap = beat * 20.0
        shadow_scale = 1.0 - 0.14 * hop
    elif walking:
        s = math.sin(walk_phase)
        c2 = math.cos(2.0 * walk_phase)
        s_lag = math.sin(walk_phase - 0.52)
        c_lag = math.cos(walk_phase - 0.45)
        smooth_bob = 0.5 - 0.5 * c2
        stride_scale = 0.45 + 0.55 * walk_spd
        body_dx = s * 1.6 * w_blend
        body_dy = (0.9 * breath) * (1.0 - w_blend) - smooth_bob * (4.4 * stride_scale) * w_blend
        torso_sx *= 1.0 - 0.020 * c2 * w_blend
        torso_sy *= 1.0 + 0.024 * c2 * w_blend
        torso_rot = (walk_dir * (2.6 + 3.2 * walk_spd) + s * 2.6 * stride_scale) * w_blend
        head_rot = gx * 4.2 + (-torso_rot * 0.36 + c_lag * 2.4 * stride_scale) * w_blend
        head_dy = (-0.7 * breath) * (1.0 - w_blend) - (0.5 - 0.5 * math.cos(2.0 * (walk_phase - 0.35))) * 1.6 * w_blend
        leg_amp = (12.5 + 7.5 * walk_spd) * w_blend
        l_lift = (max(0.0, s) ** 1.35) * w_blend
        r_lift = (max(0.0, -s) ** 1.35) * w_blend
        lleg_rot = -walk_dir * s * leg_amp - walk_dir * l_lift * 4.5
        rleg_rot = walk_dir * s * leg_amp - walk_dir * r_lift * 4.5
        lleg_dy = -l_lift * (6.2 + 2.4 * walk_spd)
        rleg_dy = -r_lift * (6.2 + 2.4 * walk_spd)
        arm_amp = (14.0 + 10.5 * walk_spd) * w_blend
        larm_rot = (3.0 * breath) * (1.0 - w_blend) + walk_dir * s * arm_amp
        rarm_rot = (-3.0 * breath) * (1.0 - w_blend) - walk_dir * s * arm_amp
        tail_speed = 3.2 + (5.2 + 2.6 * walk_spd) * w_blend
        tail_amp = 11.0 + (7.0 + 5.0 * walk_spd) * w_blend
        wing_flap = s_lag * 11.5 * w_blend + math.sin(now * 2.6) * 4.0 * (1.0 - w_blend)
        shadow_scale = 1.0 - 0.09 * smooth_bob * w_blend
    elif waiting_user:
        body_dy = 9.0 + 0.8 * breath
        head_rot = 6.0 + gx * 5.5 + math.sin(now * 1.8) * 1.5
        head_dy = -0.5 + 0.4 * breath
        larm_rot = -16.0 + 2.0 * breath
        rarm_rot = -32.0 + math.sin(now * 2.4) * 5.0
        lleg_rot = 36.0
        rleg_rot = -36.0
        lleg_dy = -4.5
        rleg_dy = -4.5
        tail_speed = 3.8
        tail_amp = 12.0
        wing_flap = math.sin(now * 3.0) * 6.0
        shadow_scale = 1.08
    elif sitting:
        body_dy = 10.0 + 0.9 * breath
        head_rot = gx * 5.0 + math.sin(now * 1.0) * 1.8
        larm_rot = -12.0 + 2.0 * breath
        rarm_rot = 12.0 - 2.0 * breath
        lleg_rot = 38.0
        rleg_rot = -38.0
        lleg_dy = -5.0
        rleg_dy = -5.0
        tail_speed = 2.4
        tail_amp = 9.0
        shadow_scale = 1.08

    if anim and 0.0 <= anim_prog <= 1.0:
        bell = math.sin(anim_prog * math.pi)
        if anim == "wave_hello":
            wave = math.sin(anim_prog * math.tau * 3.5)
            rarm_rot = -82.0 * bell + wave * 20.0 * bell
            larm_rot = -10.0 * bell
            head_rot += 7.0 * bell
            body_dy -= abs(wave) * 3.0 * bell
            tail_speed = 10.0
            tail_amp = 22.0
            wing_flap = 16.0 * bell + wave * 10.0
        elif anim == "celebrate":
            larm_rot = 112.0 * bell
            rarm_rot = -112.0 * bell
            lleg_rot = 16.0 * bell
            rleg_rot = -16.0 * bell
            body_dy -= bell * 10.0
            tail_speed = 12.0
            tail_amp = 25.0
            wing_flap = math.sin(anim_prog * math.tau * 4.0) * 24.0
        elif anim == "joy_bounce":
            hop = abs(math.sin(anim_prog * math.tau * 1.5))
            body_dy -= hop * 11.0
            larm_rot = 72.0 * hop
            rarm_rot = -72.0 * hop
            tail_speed = 11.0
            tail_amp = 22.0
            wing_flap = hop * 22.0
        elif anim == "stretch_yawn":
            larm_rot = 88.0 * bell
            rarm_rot = -88.0 * bell
            torso_sx *= 1.0 - 0.06 * bell
            torso_sy *= 1.0 + 0.08 * bell
            head_rot -= 6.0 * bell
        elif anim == "curious_tilt":
            head_rot += 15.0 * anim_dir * bell
            rarm_rot -= 22.0 * bell
        elif anim == "wiggle_excite":
            w = math.sin(anim_prog * math.tau * 5.0)
            torso_rot += w * 7.0 * bell
            larm_rot += w * 28.0 * bell
            rarm_rot += w * 28.0 * bell
            tail_speed = 13.0
            tail_amp = 26.0
        elif anim == "nod_off":
            nod = math.sin(anim_prog * math.tau * 2.0)
            head_rot += nod * 10.0
            head_dy += max(0.0, nod) * 4.0

    if (audio_groove >= 0.12 or audio_beat >= 0.16) and grounded and emo != "dormindo" and not dancing:
        g_int = min(1.0, max(float(audio_groove), float(audio_beat) * 0.85))
        b_int = min(1.0, float(audio_beat))
        gb = math.sin(now * 7.6)
        gb2 = 0.5 - 0.5 * math.cos(now * 15.2)
        damp = 0.55 if (walking or sitting or waiting_user) else 1.0
        body_dy -= (b_int * 6.4 + g_int * gb2 * 3.6) * damp
        torso_rot += gb * (5.2 * g_int + 2.4 * b_int) * damp
        torso_sx *= 1.0 + 0.022 * b_int * damp
        torso_sy *= 1.0 - 0.020 * b_int * damp
        head_rot += gb * (6.8 * g_int + 4.2 * b_int)
        head_dy -= (b_int * 2.2 + g_int * gb2 * 1.4) * damp
        if not walking:
            larm_rot += (10.0 + gb * 22.0) * g_int * damp
            rarm_rot += (-10.0 + gb * 22.0) * g_int * damp
            if not sitting and not waiting_user:
                lleg_dy -= max(0.0, gb) * 2.6 * g_int
                rleg_dy -= max(0.0, -gb) * 2.6 * g_int
        tail_speed = max(tail_speed, 7.5 + 4.0 * g_int)
        tail_amp = max(tail_amp, 16.0 + 9.0 * g_int)
        wing_flap += gb * (12.0 * g_int + 8.0 * b_int) * damp

    if speaking and emo != "dormindo":
        sp = math.sin(now * 9.5)
        head_rot += sp * 3.0
        head_dy += abs(sp) * -1.2
        if not dancing and anim != "wave_hello":
            rarm_rot -= 16.0 + abs(sp) * 16.0
            larm_rot += 8.0 + abs(math.cos(now * 7.5)) * 10.0

    if carinho:
        tail_speed = max(tail_speed, 10.5)
        tail_amp = max(tail_amp, 23.0)
        head_rot += math.sin(now * 5.0) * 5.0
        wing_flap = max(wing_flap, math.sin(now * 9.0) * 14.0)
    elif emo in ("feliz", "empolgado", "apaixonado", "orgulhoso", "inspirado"):
        tail_speed = max(tail_speed, 7.2)
        tail_amp = max(tail_amp, 18.0)
    elif emo in ("triste", "envergonhado"):
        head_rot += 5.5
        head_dy += 2.0
        larm_rot = min(larm_rot, -12.0)
        rarm_rot = max(rarm_rot, 12.0)
        tail_speed = 1.5
        tail_amp = 4.0
        tail_bias = -24.0
    elif emo == "bravo":
        larm_rot = 26.0 + math.sin(now * 22.0) * 2.5
        rarm_rot = -26.0 - math.sin(now * 22.0) * 2.5
        tail_speed = 9.0
        tail_amp = 10.0
        tail_bias = 12.0
    elif emo == "assustado":
        larm_rot = 58.0
        rarm_rot = -58.0
        tail_speed = 14.0
        tail_amp = 5.0
        tail_bias = -28.0

    eff_tail_phase = float(tail_phase) if tail_phase is not None else (now * tail_speed)
    tail_rot = tail_bias + math.sin(eff_tail_phase) * tail_amp

    return {
        "body_dx": body_dx,
        "body_dy": body_dy,
        "torso_rot": torso_rot,
        "torso_sx": torso_sx,
        "torso_sy": torso_sy,
        "head_rot": head_rot,
        "head_dy": head_dy + gy * 1.5,
        "larm_rot": larm_rot,
        "rarm_rot": rarm_rot,
        "lleg_rot": lleg_rot,
        "rleg_rot": rleg_rot,
        "lleg_dy": lleg_dy,
        "rleg_dy": rleg_dy,
        "tail_rot": tail_rot,
        "tail_speed": tail_speed,
        "wing_flap": wing_flap,
        "shadow_scale": shadow_scale,
        "shadow_alpha": shadow_alpha,
    }


def draw_furry_tail(p, rig: dict, tail_rot: float):
    pivots = rig.get("pivots") or DEFAULT_FURRY_RIG["pivots"]
    tx, ty = pivots.get("tail", (10.0, 34.0))
    style = str(rig.get("tail_style", "fox_chef"))
    base_col = QColor(rig.get("tail_base", "#6f6d6c"))
    acc_col = QColor(rig.get("tail_accent", "#f5efe6"))
    ink = QColor(rig.get("lid_ink", "#1c2420"))

    p.save()
    p.translate(tx, ty)
    p.rotate(tail_rot)

    if style == "raccoon":
        tail = QPainterPath()
        tail.moveTo(-2.0, 4.0)
        tail.cubicTo(16.0, 6.0, 38.0, -4.0, 46.0, -24.0)
        tail.cubicTo(50.0, -34.0, 38.0, -44.0, 29.0, -34.0)
        tail.cubicTo(20.0, -20.0, 14.0, -10.0, -2.0, -8.0)
        tail.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(base_col)
        p.drawPath(tail)
        p.save()
        p.setClipPath(tail)
        p.setBrush(acc_col)
        for sx, sy, w, h, ang in (
            (14.0, -3.0, 8.0, 22.0, 28.0),
            (27.0, -13.0, 8.5, 24.0, 38.0),
            (38.0, -28.0, 12.0, 24.0, 48.0),
        ):
            p.save()
            p.translate(sx, sy)
            p.rotate(ang)
            p.drawRoundedRect(QRectF(-w * 0.5, -h * 0.5, w, h), 3.0, 3.0)
            p.restore()
        p.restore()
        p.setPen(QPen(ink, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(tail)
    elif style == "wolf_neon":
        tail = QPainterPath()
        tail.moveTo(-2.0, 4.0)
        tail.cubicTo(18.0, 8.0, 38.0, -2.0, 48.0, -24.0)
        tail.quadTo(44.0, -38.0, 33.0, -34.0)
        tail.lineTo(36.0, -26.0)
        tail.quadTo(22.0, -18.0, -2.0, -8.0)
        tail.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(base_col)
        p.drawPath(tail)
        p.save()
        p.setClipPath(tail)
        tip = QPainterPath()
        tip.moveTo(22.0, -14.0)
        tip.lineTo(54.0, -44.0)
        tip.lineTo(54.0, -4.0)
        tip.closeSubpath()
        p.setBrush(acc_col)
        p.drawPath(tip)
        p.restore()
        p.setPen(QPen(ink, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(tail)
    elif style == "husky":
        tail = QPainterPath()
        tail.moveTo(-2.0, 5.0)
        tail.cubicTo(20.0, 8.0, 42.0, -6.0, 42.0, -26.0)
        tail.cubicTo(42.0, -40.0, 26.0, -46.0, 20.0, -34.0)
        tail.cubicTo(24.0, -22.0, 14.0, -10.0, -2.0, -8.0)
        tail.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(base_col)
        p.drawPath(tail)
        p.save()
        p.setClipPath(tail)
        p.setBrush(acc_col)
        p.drawEllipse(QPointF(30.0, -18.0), 18.0, 22.0)
        p.restore()
        p.setPen(QPen(ink, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(tail)
    elif style == "dragon":
        tail = QPainterPath()
        tail.moveTo(-2.0, 5.0)
        tail.cubicTo(18.0, 9.0, 36.0, 0.0, 46.0, -18.0)
        tail.cubicTo(40.0, -22.0, 30.0, -12.0, 24.0, -8.0)
        tail.cubicTo(14.0, -4.0, 6.0, -5.0, -2.0, -6.0)
        tail.closeSubpath()
        p.setPen(QPen(ink, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(base_col)
        p.drawPath(tail)
        tuft = QPainterPath()
        tuft.moveTo(39.0, -16.0)
        tuft.quadTo(44.0, -32.0, 52.0, -28.0)
        tuft.quadTo(53.0, -16.0, 44.0, -11.0)
        tuft.closeSubpath()
        p.setBrush(acc_col)
        p.drawPath(tuft)
    else:
        tail = QPainterPath()
        tail.moveTo(-2.0, 5.0)
        tail.cubicTo(18.0, 8.0, 40.0, -4.0, 46.0, -24.0)
        tail.cubicTo(46.0, -36.0, 32.0, -40.0, 26.0, -28.0)
        tail.cubicTo(18.0, -16.0, 12.0, -10.0, -2.0, -7.0)
        tail.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(base_col)
        p.drawPath(tail)
        p.save()
        p.setClipPath(tail)
        p.setBrush(acc_col)
        p.drawEllipse(QPointF(40.0, -28.0), 13.0, 14.0)
        p.restore()
        p.setPen(QPen(ink, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(tail)

    p.restore()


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
    p.setPen(QPen(QColor("#ff4757"), 2.2, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    for sx in (-1, 1):
        for sy in (-1, 1):
            vp = QPainterPath()
            vp.moveTo(sx * 1.9, sy * 6.0)
            vp.quadTo(sx * 2.1, sy * 2.1, sx * 6.0, sy * 1.9)
            p.drawPath(vp)
    p.restore()


def _draw_sweat_drop(p, cx: float, cy: float):
    p.save()
    p.setPen(QPen(QColor("#ffffff"), 1.1))
    p.setBrush(QColor("#69d2ff"))
    dp = QPainterPath()
    dp.moveTo(cx, cy - 7.5)
    dp.quadTo(cx + 5.4, cy + 1.3, cx, cy + 4.8)
    dp.quadTo(cx - 5.4, cy + 1.3, cx, cy - 7.5)
    p.drawPath(dp)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 210))
    p.drawEllipse(QPointF(cx - 1.3, cy + 0.4), 1.1, 1.9)
    p.restore()


def _draw_lid_cover(p, cx: float, cy: float, ew: float, eh: float, lid_color: QColor, lid_ink: QColor, mode: str):
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(lid_color)
    p.drawEllipse(QPointF(cx, cy), ew * 0.64, eh * 0.65)
    p.setPen(QPen(lid_ink, 2.5, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    if mode == "happy":
        p.drawArc(QRectF(cx - ew * 0.48, cy - eh * 0.25, ew * 0.96, eh * 0.65), 15 * 16, 150 * 16)
    elif mode == "sleep":
        p.drawArc(QRectF(cx - ew * 0.46, cy - eh * 0.20, ew * 0.92, eh * 0.54), 195 * 16, 150 * 16)
    elif mode == "blink":
        p.drawArc(QRectF(cx - ew * 0.46, cy - eh * 0.14, ew * 0.92, eh * 0.42), 195 * 16, 150 * 16)
    elif mode == "drama_x":
        r = ew * 0.34
        p.setPen(QPen(lid_ink, 2.8, Qt.SolidLine, Qt.RoundCap))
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
    p.setPen(QPen(lid_ink, 2.0, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(cx - ew * 0.62, y_l), QPointF(cx + ew * 0.62, y_r))
    p.restore()


def _draw_brows(p, rig: dict, emotion: str, lid_ink: QColor):
    lx, rx = rig["lx"], rig["rx"]
    by = rig["brow_y"]
    p.save()
    p.setPen(QPen(lid_ink, 2.6, Qt.SolidLine, Qt.RoundCap))
    if emotion == "bravo":
        p.drawLine(QPointF(lx - 7.5, by - 1.8), QPointF(lx + 5.5, by + 4.4))
        p.drawLine(QPointF(rx + 7.5, by - 1.8), QPointF(rx - 5.5, by + 4.4))
    elif emotion == "triste":
        p.drawLine(QPointF(lx - 7.5, by + 4.0), QPointF(lx + 5.2, by - 1.8))
        p.drawLine(QPointF(rx + 7.5, by + 4.0), QPointF(rx - 5.2, by - 1.8))
    elif emotion == "assustado":
        p.drawArc(QRectF(lx - 7.0, by - 6.0, 14.0, 8.0), 20 * 16, 140 * 16)
        p.drawArc(QRectF(rx - 7.0, by - 6.0, 14.0, 8.0), 20 * 16, 140 * 16)
    elif emotion == "confuso":
        p.drawLine(QPointF(lx - 7.0, by + 2.2), QPointF(lx + 5.2, by + 0.8))
        p.drawArc(QRectF(rx - 6.5, by - 5.8, 13.0, 7.5), 20 * 16, 140 * 16)
    elif emotion == "travesso":
        p.drawLine(QPointF(lx - 7.0, by + 0.8), QPointF(lx + 5.5, by + 3.5))
        p.drawArc(QRectF(rx - 6.5, by - 4.0, 13.0, 7.0), 15 * 16, 150 * 16)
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
        patch.moveTo(mx - rxt, y0 + 0.9)
        patch.quadTo(mx, y0 - 0.4, mx + rxt, y0 + 0.9)
        patch.cubicTo(mx + rxt * 0.88, y1 - 1.1, mx + rxb * 0.56, y1 + 0.35, mx, y1 + 0.35)
        patch.cubicTo(mx - rxb * 0.56, y1 + 0.35, mx - rxt * 0.88, y1 - 1.1, mx - rxt, y0 + 0.9)
        patch.closeSubpath()
        p.drawPath(patch)
        p.restore()
        return

    mid_y = float(rig.get("mask_mid_y", y0))
    patch = QPainterPath()
    patch.moveTo(mx - rxt, y0)
    patch.cubicTo(mx - rxt * 0.56, y0 + 0.35, mx - rxt * 0.36, mid_y, mx, mid_y)
    patch.cubicTo(mx + rxt * 0.36, mid_y, mx + rxt * 0.56, y0 + 0.35, mx + rxt, y0)
    patch.cubicTo(mx + rxt * 0.96, ym + 1.3, mx + rxb * 1.06, y1 - 1.3, mx + rxb * 0.72, y1)
    patch.quadTo(mx, y1 + 0.85, mx - rxb * 0.72, y1)
    patch.cubicTo(mx - rxb * 1.06, y1 - 1.3, mx - rxt * 0.96, ym + 1.3, mx - rxt, y0)
    patch.closeSubpath()
    p.drawPath(patch)
    p.restore()


def _draw_philtrum(p, rig: dict, ink: QColor, lip_center_y: float):
    py0 = rig.get("philtrum_y0")
    if py0 is None or lip_center_y <= float(py0) + 0.5:
        return
    p.setPen(QPen(ink, 1.5, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(float(rig["mouth_x"]), float(py0)), QPointF(float(rig["mouth_x"]), lip_center_y))


def _draw_upper_cat_lip(p, mx: float, my: float, mw: float, ink: QColor, lift: float = 0.0, width_scale: float = 1.0):
    w = mw * width_scale
    lip = QPainterPath()
    lip.moveTo(mx - w, my - 1.0 - lift)
    lip.quadTo(mx - w * 0.45, my + 1.9 - lift * 0.3, mx, my - 0.35)
    lip.quadTo(mx + w * 0.45, my + 1.9 - lift * 0.3, mx + w, my - 1.0 - lift)
    p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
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
    top_y = my - 0.18
    bot_y = my + depth

    cavity = QPainterPath()
    if use_snout_lip:
        cavity.moveTo(mx - jaw_w, top_y - 0.18)
        cavity.quadTo(mx, top_y - 1.25, mx + jaw_w, top_y - 0.18)
    else:
        cavity.moveTo(mx - jaw_w, top_y - 0.5)
        cavity.quadTo(mx - jaw_w * 0.44, top_y + 1.5, mx, top_y - 0.4)
        cavity.quadTo(mx + jaw_w * 0.44, top_y + 1.5, mx + jaw_w, top_y - 0.5)
    cavity.cubicTo(
        mx + jaw_w * 0.86,
        bot_y - depth * 0.14,
        mx + jaw_w * 0.42,
        bot_y + 0.7,
        mx,
        bot_y + 0.7,
    )
    cavity.cubicTo(
        mx - jaw_w * 0.42,
        bot_y + 0.7,
        mx - jaw_w * 0.86,
        bot_y - depth * 0.14,
        mx - jaw_w,
        top_y - 0.18 if use_snout_lip else top_y - 0.5,
    )
    cavity.closeSubpath()

    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#57232e"))
    p.drawPath(cavity)

    p.save()
    p.setClipPath(cavity)
    if depth >= 2.2:
        tx_r = jaw_w * 0.68 * tongue_scale
        ty_r = max(1.5, depth * 0.52 * tongue_scale)
        ty_c = bot_y - ty_r * 0.32
        p.setBrush(QColor("#ef8c90"))
        p.drawEllipse(QPointF(mx, ty_c), tx_r, ty_r)
        p.setBrush(QColor("#f9b7b9"))
        p.drawEllipse(QPointF(mx, ty_c - ty_r * 0.25), tx_r * 0.58, ty_r * 0.36)
    if show_fangs and depth >= 3.4:
        p.setBrush(QColor("#fffdf8"))
        for side in (-1, 1):
            fx = mx + side * (jaw_w * 0.56)
            fang = QPainterPath()
            fang.moveTo(fx - 1.3, top_y + 0.15)
            fang.lineTo(fx + 1.3, top_y + 0.15)
            fang.lineTo(fx, top_y + 2.1)
            fang.closeSubpath()
            p.drawPath(fang)
    p.restore()

    p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(cavity)
    if not use_snout_lip:
        _draw_upper_cat_lip(p, mx, my, mw, ink, lift=0.4, width_scale=0.96)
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
        rx = min(mw * 0.52, 2.9 + 1.9 * yawn)
        ry = min(max_open * 0.72, 2.0 + 2.9 * yawn)
        cy = my + ry * 0.65 + 0.5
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
        p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(oval)
        p.restore()
        return

    if speaking:
        wave = abs(math.sin(speech_phase * 14.0))
        _mask_baked_mouth(p, rig, hide_corners=True)
        if wave < 0.20:
            p.save()
            if use_snout_lip:
                shut = QPainterPath()
                shut.moveTo(mx - mw * 0.80, my - 0.1)
                shut.quadTo(mx, my + 0.65, mx + mw * 0.80, my - 0.1)
                p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
                p.setBrush(Qt.NoBrush)
                p.drawPath(shut)
            else:
                _draw_philtrum(p, rig, ink, my + 0.15)
                _draw_upper_cat_lip(p, mx, my + 0.5, mw, ink, lift=0.15, width_scale=0.88)
            p.restore()
        else:
            norm = (wave - 0.20) / 0.80
            depth = 2.2 + norm * max_open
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
            _draw_philtrum(p, rig, ink, my - 0.35)
            p.restore()
        return

    if carinho or emotion in _NEUTRAL_BASE_EMOTIONS:
        return

    if emotion == "empolgado":
        if has_open_base:
            return
        _mask_baked_mouth(p, rig, hide_corners=True)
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
        p.save()
        _draw_philtrum(p, rig, ink, my - 0.35)
        p.restore()
        return

    if emotion == "dormindo":
        if not has_open_base:
            return
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        if use_snout_lip:
            shut = QPainterPath()
            shut.moveTo(mx - mw * 0.82, my - 0.1)
            shut.quadTo(mx, my + 0.7, mx + mw * 0.82, my - 0.1)
            p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(shut)
        else:
            _draw_philtrum(p, rig, ink, my + 0.5)
            _draw_upper_cat_lip(p, mx, my + 0.85, mw, ink, lift=0.0, width_scale=0.68)
        p.restore()
        return

    if emotion == "bravo":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        fw = mw * 0.66
        fy = my + 2.0
        frown = QPainterPath()
        frown.moveTo(mx - fw, fy + 2.0)
        frown.quadTo(mx, fy - 2.2, mx + fw, fy + 2.0)
        fang = QPainterPath()
        fx = mx + fw * 0.42
        fang.moveTo(fx - 1.3, fy + 0.15)
        fang.lineTo(fx + 1.3, fy + 0.75)
        fang.lineTo(fx - 0.1, fy + 2.9)
        fang.closeSubpath()
        p.setPen(QPen(ink, 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor("#fffdf8"))
        p.drawPath(fang)
        p.setPen(QPen(ink, 1.9, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(frown)
        p.restore()
        return

    if emotion == "triste":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        sw = mw * 0.62
        sy = my + 1.9
        pout = QPainterPath()
        pout.moveTo(mx - sw, sy + 2.2)
        pout.quadTo(mx, sy - 1.9, mx + sw, sy + 2.2)
        p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(pout)
        p.setPen(QPen(QColor(ink.red(), ink.green(), ink.blue(), 110), 1.2, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(mx - sw * 0.35, sy + 2.4, sw * 0.70, 2.0), 200 * 16, 140 * 16)
        p.restore()
        return

    if emotion == "assustado":
        _mask_baked_mouth(p, rig, hide_corners=True)
        rx = min(mw * 0.38, 3.2)
        ry = min(max_open * 0.62, 3.6)
        cy = my + ry * 0.72 + 0.5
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
        p.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(oval)
        p.restore()
        return

    if emotion in ("dramatico", "drama_morto"):
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        ww = mw * 0.68
        wy = my + 1.9
        if emotion == "drama_morto":
            blep = QPainterPath()
            blep.moveTo(mx + 1.0, wy + 0.35)
            blep.quadTo(mx + 1.0, wy + 4.8, mx + 3.8, wy + 4.4)
            blep.quadTo(mx + 5.8, wy + 4.0, mx + 5.2, wy + 0.35)
            blep.closeSubpath()
            p.setPen(QPen(ink, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(QColor("#ef8c90"))
            p.drawPath(blep)
        wave_p = QPainterPath()
        wave_p.moveTo(mx - ww, wy + 0.85)
        wave_p.quadTo(mx - ww * 0.5, wy - 1.7, mx, wy + 0.7)
        wave_p.quadTo(mx + ww * 0.5, wy + 2.7, mx + ww, wy + 0.15)
        p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(wave_p)
        p.restore()
        return

    if emotion == "travesso":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        bw = min(3.3, mw * 0.36)
        bh = min(4.0, max_open * 0.72)
        by0 = my + 0.7
        blep = QPainterPath()
        blep.moveTo(mx - bw, by0)
        blep.quadTo(mx - bw, by0 + bh, mx, by0 + bh)
        blep.quadTo(mx + bw, by0 + bh, mx + bw, by0)
        blep.closeSubpath()
        p.setPen(QPen(ink, 1.45, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(QColor("#ef8c90"))
        p.drawPath(blep)
        p.setPen(QPen(QColor("#d1656b"), 0.9, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(mx, by0 + 0.5), QPointF(mx, by0 + bh * 0.62))
        _draw_philtrum(p, rig, ink, my - 0.15)
        _draw_upper_cat_lip(p, mx, my + 0.18, mw, ink, lift=0.65, width_scale=0.92)
        p.restore()
        return

    if emotion == "sarcastico":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        sw = mw * 0.68
        sy = my + 1.55
        smirk = QPainterPath()
        smirk.moveTo(mx - sw * 0.78, sy + 1.0)
        smirk.quadTo(mx + sw * 0.2, sy + 1.35, mx + sw, sy - 1.35)
        p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(smirk)
        p.restore()
        return

    if emotion == "entediado":
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        bw = mw * 0.58
        by = my + 1.75
        p.setPen(QPen(ink, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(mx - bw, by), QPointF(mx + bw, by + 0.35))
        p.restore()
        return

    if emotion in ("confuso", "envergonhado"):
        _mask_baked_mouth(p, rig, hide_corners=True)
        p.save()
        cw = mw * 0.56
        cy = my + 1.75
        wavy = QPainterPath()
        wavy.moveTo(mx - cw, cy + 0.5)
        wavy.quadTo(mx - cw * 0.42, cy - 1.4, mx, cy + 0.5)
        wavy.quadTo(mx + cw * 0.42, cy + 2.0, mx + cw, cy - 0.15)
        p.setPen(QPen(ink, 1.75, Qt.SolidLine, Qt.RoundCap))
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
    rig_override: dict | None = None,
):
    rig = rig_override if isinstance(rig_override, dict) else rig_for_pet(art_id)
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
                _draw_heart(p, cx + gx * 1.2, ey + gy * 1.0, 5.2, QColor("#ff4d88"))
            elif star_eyes or emo in ("empolgado", "inspirado"):
                _draw_four_star(p, cx + gx * 1.2, ey - 0.8 + gy * 1.0, 4.4, QColor("#fff59d"))
            else:
                p.save()
                p.setPen(Qt.NoPen)
                glint = QColor(255, 255, 255, 195)
                p.setBrush(glint)
                p.drawEllipse(QPointF(cx - 1.8 + gx * 2.2, ey - 2.6 + gy * 1.6), 1.9, 1.9)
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
            p.drawEllipse(QPointF(side * rig["cheek_x"], rig["cheek_y"]), 7.2, 4.0)
        p.restore()

    if emo == "triste":
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(96, 206, 255, 225))
        for side, cx in ((-1, lx), (1, rx)):
            tx = cx + side * 3.8
            ty = ey + 8.0
            tear = QPainterPath()
            tear.moveTo(tx, ty - 3.4)
            tear.quadTo(tx + 3.2, ty + 2.0, tx, ty + 4.2)
            tear.quadTo(tx - 3.2, ty + 2.0, tx, ty - 3.4)
            p.drawPath(tear)
        p.restore()
    elif emo == "bravo":
        _draw_anger_vein(p, 29.0, rig["brow_y"] - 6.0)
    elif emo in ("envergonhado", "assustado", "dramatico"):
        _draw_sweat_drop(p, 30.0, rig["ey"] - 8.0)
    elif emo == "confuso":
        p.save()
        p.setPen(QColor("#ffd54f"))
        p.setFont(QFont("Segoe UI", 13, QFont.Bold))
        p.drawText(QRectF(22, -82, 22, 22), Qt.AlignCenter, "?")
        p.restore()
    elif emo == "inspirado":
        p.save()
        p.setPen(QPen(QColor("#fff59d"), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, -86), QPointF(0, -76))
        p.drawLine(QPointF(-9, -82), QPointF(-4, -76))
        p.drawLine(QPointF(9, -82), QPointF(4, -76))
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


def _draw_part(p, pm, rect_t: tuple[float, float, float, float], pivot: tuple[float, float], angle_deg: float = 0.0, dx: float = 0.0, dy: float = 0.0):
    if pm is None or pm.isNull():
        return
    px, py = pivot
    p.save()
    p.translate(px + dx, py + dy)
    if angle_deg:
        p.rotate(angle_deg)
    p.translate(-px, -py)
    p.drawPixmap(QRectF(rect_t[0], rect_t[1], rect_t[2], rect_t[3]), pm, QRectF(pm.rect()))
    p.restore()


def draw_organic_fullbody_pet(
    p,
    art_id: str,
    parts: dict,
    fallback_pm=None,
    pose: dict | None = None,
    *,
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
    back_draw_fn=None,
    collar_draw_fn=None,
    head_front_draw_fn=None,
):
    rig = rig_for_pet(art_id)
    ps = pose or compute_fullbody_pose(emotion=emotion, gaze=gaze, carinho=carinho, speaking=speaking)
    rects = rig.get("rects") or {}
    pivots = rig.get("pivots") or DEFAULT_FURRY_RIG["pivots"]

    p.save()
    p.setPen(Qt.NoPen)
    sh_a = int(max(0, min(110, ps["shadow_alpha"])))
    p.setBrush(QColor(8, 12, 22, sh_a))
    sh_rx = 34.0 * ps["shadow_scale"]
    sh_ry = 7.2 * ps["shadow_scale"]
    p.drawEllipse(QPointF(0.0, 69.0), sh_rx, sh_ry)
    p.restore()

    p.save()
    p.translate(ps["body_dx"], ps["body_dy"])
    p.rotate(ps["torso_rot"])
    p.scale(ps["torso_sx"], ps["torso_sy"])
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform, True)

    draw_furry_tail(p, rig, ps["tail_rot"])

    if back_draw_fn is not None:
        back_draw_fn()

    has_rig = bool(parts and "head" in parts and "torso" in parts and rects)
    if has_rig:
        if "lwing" in parts and "lwing" in rects:
            _draw_part(p, parts["lwing"], rects["lwing"], pivots["lwing"], angle_deg=-ps["wing_flap"])
        if "rwing" in parts and "rwing" in rects:
            _draw_part(p, parts["rwing"], rects["rwing"], pivots["rwing"], angle_deg=ps["wing_flap"])

        if "lleg" in parts and "lleg" in rects:
            _draw_part(p, parts["lleg"], rects["lleg"], pivots["lleg"], angle_deg=ps["lleg_rot"], dy=ps["lleg_dy"])
        if "rleg" in parts and "rleg" in rects:
            _draw_part(p, parts["rleg"], rects["rleg"], pivots["rleg"], angle_deg=ps["rleg_rot"], dy=ps["rleg_dy"])

        if "larm" in parts and "larm" in rects:
            _draw_part(p, parts["larm"], rects["larm"], pivots["larm"], angle_deg=ps["larm_rot"])
        if "rarm" in parts and "rarm" in rects:
            _draw_part(p, parts["rarm"], rects["rarm"], pivots["rarm"], angle_deg=ps["rarm_rot"])

        p.drawPixmap(QRectF(*rects["torso"]), parts["torso"], QRectF(parts["torso"].rect()))
        if collar_draw_fn is not None:
            collar_draw_fn()

        nx, ny = pivots["neck"]
        p.save()
        p.translate(nx, ny + ps["head_dy"])
        p.rotate(ps["head_rot"])
        p.translate(-nx, -ny)
        p.drawPixmap(QRectF(*rects["head"]), parts["head"], QRectF(parts["head"].rect()))
        draw_organic_furry_overlay(
            p,
            art_id,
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
        if head_front_draw_fn is not None:
            head_front_draw_fn()
        p.restore()
    elif fallback_pm is not None:
        p.drawPixmap(FULLBODY_RECT, fallback_pm, QRectF(fallback_pm.rect()))
        if collar_draw_fn is not None:
            collar_draw_fn()
        draw_organic_furry_overlay(
            p,
            art_id,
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
        if head_front_draw_fn is not None:
            head_front_draw_fn()

    p.restore()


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
    pose: dict | None = None,
    back_draw_fn=None,
    collar_draw_fn=None,
    head_front_draw_fn=None,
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

    ps = pose or compute_fullbody_pose(emotion=emotion, gaze=gaze, carinho=carinho, speaking=speaking)

    custom_rig = dict(DEFAULT_FURRY_RIG)
    custom_rig["lid_color"] = fur.name()
    custom_rig["lid_ink"] = outline.name()
    custom_rig["muzzle_color"] = cream.name()
    custom_rig["tail_base"] = fur.name()
    custom_rig["tail_accent"] = cream.name()

    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(8, 12, 22, int(max(0, min(110, ps["shadow_alpha"])))))
    p.drawEllipse(QPointF(0.0, 69.0), 32.0 * ps["shadow_scale"], 7.0 * ps["shadow_scale"])
    p.restore()

    p.save()
    p.translate(ps["body_dx"], ps["body_dy"])
    p.rotate(ps["torso_rot"])
    p.scale(ps["torso_sx"], ps["torso_sy"])

    draw_furry_tail(p, custom_rig, ps["tail_rot"])
    if back_draw_fn is not None:
        back_draw_fn()

    for side, lrot, ldy in ((-1, ps["lleg_rot"], ps["lleg_dy"]), (1, ps["rleg_rot"], ps["rleg_dy"])):
        p.save()
        px, py = side * 11.0, 36.0
        p.translate(px, py + ldy)
        p.rotate(lrot)
        leg = QPainterPath()
        leg.addRoundedRect(QRectF(-8.5, -4.0, 17.0, 31.0), 8.0, 8.0)
        p.setPen(QPen(outline, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fur_dark)
        p.drawPath(leg)
        paw = QPainterPath()
        paw.addEllipse(QPointF(side * 2.5, 28.0), 11.5, 6.2)
        p.setBrush(cream)
        p.drawPath(paw)
        p.restore()

    for side, arot in ((-1, ps["larm_rot"]), (1, ps["rarm_rot"])):
        p.save()
        px, py = side * 18.0, 2.0
        p.translate(px, py)
        p.rotate(arot + side * -28.0)
        arm = QPainterPath()
        arm.addRoundedRect(QRectF(-7.0, -3.0, 14.0, 31.0), 7.0, 7.0)
        p.setPen(QPen(outline, 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fur)
        p.drawPath(arm)
        p.setBrush(cream)
        p.drawEllipse(QPointF(0.0, 26.5), 7.5, 6.0)
        p.restore()

    torso = QPainterPath()
    torso.moveTo(-19.0, -10.0)
    torso.cubicTo(-25.0, 12.0, -24.0, 38.0, -12.0, 44.0)
    torso.quadTo(0.0, 48.0, 12.0, 44.0)
    torso.cubicTo(24.0, 38.0, 25.0, 12.0, 19.0, -10.0)
    torso.closeSubpath()
    tg = QLinearGradient(0, -10, 0, 46)
    tg.setColorAt(0.0, fur)
    tg.setColorAt(1.0, fur_dark)
    p.setPen(QPen(outline, 2.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(tg)
    p.drawPath(torso)

    belly = QPainterPath()
    belly.addEllipse(QPointF(0.0, 18.0), 13.5, 22.0)
    p.setPen(Qt.NoPen)
    p.setBrush(cream)
    p.drawPath(belly)

    if collar_draw_fn is not None:
        collar_draw_fn()

    p.save()
    p.translate(0.0, -8.0 + ps["head_dy"])
    p.rotate(ps["head_rot"])
    p.translate(0.0, 8.0)

    for side in (-1, 1):
        ear = QPainterPath()
        ear.moveTo(side * 12.0, -56.0)
        ear.quadTo(side * 34.0, -84.0, side * 36.0, -72.0)
        ear.quadTo(side * 38.0, -50.0, side * 30.0, -34.0)
        ear.closeSubpath()
        p.setPen(QPen(outline, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(fur)
        p.drawPath(ear)

        inner = QPainterPath()
        inner.moveTo(side * 17.0, -55.0)
        inner.quadTo(side * 30.0, -74.0, side * 31.5, -66.0)
        inner.quadTo(side * 32.0, -51.0, side * 26.5, -42.0)
        inner.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#f4a4be"))
        p.drawPath(inner)

    head = QPainterPath()
    head.moveTo(0.0, -64.0)
    head.cubicTo(19.0, -64.0, 33.0, -52.0, 35.0, -36.0)
    head.lineTo(42.0, -28.0)
    head.quadTo(35.0, -22.0, 37.0, -16.0)
    head.quadTo(27.0, -8.0, 17.0, -4.0)
    head.quadTo(0.0, 2.0, -17.0, -4.0)
    head.quadTo(-27.0, -8.0, -37.0, -16.0)
    head.quadTo(-35.0, -22.0, -42.0, -28.0)
    head.lineTo(-35.0, -36.0)
    head.cubicTo(-33.0, -52.0, -19.0, -64.0, 0.0, -64.0)
    head.closeSubpath()
    hg = QLinearGradient(0, -65, 0, 2)
    hg.setColorAt(0.0, fur_light)
    hg.setColorAt(0.55, fur)
    hg.setColorAt(1.0, fur_dark)
    p.setPen(QPen(outline, 2.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(hg)
    p.drawPath(head)

    tuft = QPainterPath()
    tuft.moveTo(-8.0, -62.0)
    tuft.quadTo(-2.0, -72.0, 2.0, -64.0)
    tuft.quadTo(7.0, -71.0, 10.0, -61.0)
    p.setPen(QPen(outline, 2.2, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(fur_light)
    p.drawPath(tuft)

    muzzle = QPainterPath()
    muzzle.addEllipse(QPointF(0.0, -18.0), 19.5, 13.5)
    p.setPen(Qt.NoPen)
    p.setBrush(cream)
    p.drawPath(muzzle)

    gx, gy = float(gaze[0]), float(gaze[1])
    for side in (-1, 1):
        cx, cy = side * 12.5, -36.0
        p.setPen(QPen(outline, 2.0))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx, cy), 7.2, 8.4)
        ig = QRadialGradient(cx + gx * 2.0, cy + gy * 1.6, 5.8)
        ig.setColorAt(0.0, iris.lighter(135))
        ig.setColorAt(0.65, iris)
        ig.setColorAt(1.0, iris.darker(155))
        p.setPen(Qt.NoPen)
        p.setBrush(ig)
        p.drawEllipse(QPointF(cx + gx * 2.0, cy + gy * 1.6), 5.0, 6.2)
        p.setBrush(QColor("#141820"))
        p.drawEllipse(QPointF(cx + gx * 2.2, cy + gy * 1.8), 2.5, 3.3)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx - 1.8 + gx * 1.4, cy - 2.6 + gy * 1.1), 1.8, 1.8)

    nose = QPainterPath()
    nose.moveTo(-4.4, -26.5)
    nose.quadTo(0.0, -28.5, 4.4, -26.5)
    nose.quadTo(0.0, -20.5, -4.4, -26.5)
    nose.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(outline)
    p.drawPath(nose)

    p.setPen(QPen(outline, 1.9, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    smile = QPainterPath()
    smile.moveTo(-7.8, -18.0)
    smile.quadTo(-3.6, -13.5, 0.0, -18.0)
    smile.quadTo(3.6, -13.5, 7.8, -18.0)
    p.drawPath(smile)

    draw_organic_furry_overlay(
        p,
        "",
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
        rig_override=custom_rig,
    )

    if head_front_draw_fn is not None:
        head_front_draw_fn()
    p.restore()
    p.restore()
