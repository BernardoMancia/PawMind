from __future__ import annotations

import math
import random

from .physics import CLOSE_BUTTONS, wrap_angle
from .screens import (
    normalize_screens,
    pick_other_screen_target,
    screen_index_for_point,
    union_bounds,
)

MOBILITY_MODES = ("calmo", "ativo", "hiperativo")
DEFAULT_MOBILITY_MODE = "ativo"

MOBILITY_LABELS = {
    "calmo": "Calmo",
    "ativo": "Ativo (Recomendado)",
    "hiperativo": "Hiperativo",
}

JETPACK_FLIGHT_MODES = (
    "cruise",
    "aerial_loop",
    "figure_eight",
    "turbo_swoop",
    "cursor_escort",
    "hover_inspect",
    "window_hop",
    "screen_cross",
)

JETPACK_MODE_LABELS = {
    "cruise": "Voo Livre",
    "aerial_loop": "Loop 360° Aéreo",
    "figure_eight": "Dança em Oito (∞)",
    "turbo_swoop": "Rasante Turbo",
    "cursor_escort": "Escolta do Mouse",
    "hover_inspect": "Pairar Curioso",
    "window_hop": "Salto nas Janelas",
    "screen_cross": "Cruzar Monitores",
}

MOBILITY_PRESETS = {
    "calmo": {
        "speed_mult": 0.92,
        "min_speed": 48.0,
        "roam_interval": (24.0, 52.0),
        "cancel_observe": 0.55,
        "reach_mult": 1.0,
        "hop_mult": 0.45,
        "climb_mult": 0.50,
        "max_hop": 0.08,
        "max_climb": 0.12,
        "hesitation_mult": 0.55,
        "cross_screen_prob": 0.12,
        "screen_stay": (45.0, 75.0),
        "jetpack_rate": 0.004,
        "flight_dur": (3.4, 5.8),
        "flight_speed": 325.0,
    },
    "ativo": {
        "speed_mult": 1.38,
        "min_speed": 115.0,
        "roam_interval": (12.0, 26.0),
        "cancel_observe": 0.45,
        "reach_mult": 1.55,
        "hop_mult": 0.72,
        "climb_mult": 0.85,
        "max_hop": 0.14,
        "max_climb": 0.18,
        "hesitation_mult": 0.20,
        "cross_screen_prob": 0.22,
        "screen_stay": (24.0, 42.0),
        "jetpack_rate": 0.012,
        "flight_dur": (4.5, 7.6),
        "flight_speed": 405.0,
    },
    "hiperativo": {
        "speed_mult": 1.78,
        "min_speed": 165.0,
        "roam_interval": (0.8, 2.0),
        "cancel_observe": 0.05,
        "reach_mult": 2.15,
        "hop_mult": 1.15,
        "climb_mult": 1.25,
        "max_hop": 0.26,
        "max_climb": 0.34,
        "hesitation_mult": 0.0,
        "cross_screen_prob": 0.28,
        "screen_stay": (14.0, 26.0),
        "jetpack_rate": 0.08,
        "flight_dur": (5.4, 9.0),
        "flight_speed": 480.0,
    },
}

JETPACK_LINES = (
    "Turbinas aquecidas! Decolando com o Jetpack!",
    "Afterburner ligado! Dando um rolê lá no alto!",
    "Vrum! Voando suave pela tela!",
    "Propulsores em 100%! Olha essa vista daqui de cima!",
)

JETPACK_CROSS_LINES = (
    "Cruzando para a outra tela pelo ar!",
    "Voo expresso direto pro monitor vizinho!",
)

JETPACK_MODE_LINES = {
    "aerial_loop": "Segura essa acrobacia! Loop 360° no ar!",
    "figure_eight": "Fazendo um oito perfeito no céu da tela!",
    "turbo_swoop": "Afterburner máximo! Rasante turbo passando!",
    "cursor_escort": "Modo escolta aérea! Me guia com o mouse!",
    "hover_inspect": "Estabilizadores ligados — pairando pra observar de perto!",
}


def normalize_mobility_mode(mode: str | None) -> str:
    key = str(mode or "").strip().lower()
    return key if key in MOBILITY_PRESETS else DEFAULT_MOBILITY_MODE


class JetpackFlight:
    def __init__(self):
        self.flying = False
        self.landing = False
        self.fuel = 1.0
        self.thrust = 0.0
        self.boost = 0.0
        self.boost_until = 0.0
        self.flight_phase = "idle"
        self.mode = "cruise"
        self.target: tuple[float, float] | None = None
        self.flight_until = 0.0
        self.cooldown_until = -1e9
        self.flights_completed = 0
        self.last_landed_at = 0.0
        self.idle_since = 0.0
        self._phase = 0.0
        self._waypoint_count = 0
        self._manual_flight = False
        self._takeoff_at = 0.0
        self._loop_progress = 0.0
        self._loop_dir = 1.0
        self._flare_active = False
        self._fig8_center: tuple[float, float] | None = None
        self._fig8_phase = 0.0
        self._swoop_stage = 0
        self._swoop_dir = 1.0
        self._boost_event_pending = False

    def _pick_aerial_target(self, body, bounds, screens, platforms, cursor, mode: str) -> tuple[float, float, str]:
        screen_list = normalize_screens(screens, fallback=bounds) if screens is not None else [bounds]
        multi = len(screen_list) > 1
        cur_idx = screen_index_for_point(body.x, body.y, screen_list) if multi else 0
        sl, st, sr, sb = screen_list[cur_idx]

        if mode == "screen_cross" and multi:
            alt = pick_other_screen_target(cur_idx, screen_list, margin=120.0)
            if alt is not None:
                dl, dt_s, dr, db = screen_list[alt[0]]
                tx = min(dr - 95.0, max(dl + 95.0, alt[1]))
                ty = dt_s + (db - dt_s) * random.uniform(0.20, 0.54)
                return tx, ty, "screen_cross"

        if mode == "window_hop" and platforms:
            cands = []
            for _hwnd, pl, pr, pt in platforms:
                lo = pl + 55.0
                hi = pr - CLOSE_BUTTONS - 55.0
                if hi > lo + 20.0:
                    cands.append((random.uniform(lo, hi), max(st + 75.0, pt - 54.0)))
            if cands:
                tx, ty = random.choice(cands)
                return tx, ty, "window_hop"

        if mode in ("cursor_escort", "hover_inspect") and cursor is not None:
            ul, ut, ur, ub = union_bounds(screen_list) if multi else (sl, st, sr, sb)
            side = -1.0 if cursor[0] > body.x else 1.0
            off_x = 125.0 if mode == "hover_inspect" else random.uniform(115.0, 185.0)
            off_y = 65.0 if mode == "hover_inspect" else random.uniform(45.0, 110.0)
            tx = min(ur - 95.0, max(ul + 95.0, cursor[0] + side * off_x))
            ty = min(ub - 145.0, max(ut + 90.0, cursor[1] - off_y))
            return tx, ty, mode

        if mode == "figure_eight":
            cx = sl + (sr - sl) * 0.5
            cy = st + (sb - st) * 0.36
            return cx, cy, "figure_eight"

        if mode == "turbo_swoop":
            side = 1.0 if body.x < (sl + sr) * 0.5 else -1.0
            tx = sr - 115.0 if side > 0 else sl + 115.0
            ty = st + (sb - st) * 0.18
            return tx, ty, "turbo_swoop"

        tx = sl + (sr - sl) * random.uniform(0.10, 0.90)
        if abs(tx - body.x) < (sr - sl) * 0.28:
            tx = sr - 105.0 if body.x < (sl + sr) * 0.5 else sl + 105.0
        ty = st + (sb - st) * random.uniform(0.16, 0.54)
        return tx, ty, "cruise"

    def trigger_boost(self, now: float, duration: float = 1.35) -> bool:
        if not self.flying or self.fuel < 0.14:
            return False
        self.boost_until = max(self.boost_until, float(now) + max(0.5, float(duration)))
        self.boost = 1.0
        self.flight_until = max(self.flight_until, float(now) + max(1.2, float(duration) + 0.6))
        self._boost_event_pending = True
        return True

    def trigger_flight(
        self,
        now: float,
        body,
        bounds,
        screens=None,
        platforms=(),
        cursor=None,
        mobility_mode: str = DEFAULT_MOBILITY_MODE,
        manual: bool = False,
        preferred_mode: str | None = None,
    ) -> dict:
        preset = MOBILITY_PRESETS[normalize_mobility_mode(mobility_mode)]
        if manual:
            self.fuel = max(self.fuel, 0.85)
        dur_lo, dur_hi = preset["flight_dur"]
        duration = random.uniform(dur_lo, dur_hi)
        if manual:
            duration = max(duration, 5.6)

        screen_list = normalize_screens(screens, fallback=bounds) if screens is not None else [bounds]
        multi = len(screen_list) > 1
        if preferred_mode and preferred_mode in JETPACK_FLIGHT_MODES:
            chosen = preferred_mode
        else:
            r = random.random()
            if multi and r < 0.18:
                chosen = "screen_cross"
            elif platforms and r < 0.34:
                chosen = "window_hop"
            elif cursor is not None and r < 0.50:
                chosen = "cursor_escort"
            elif r < 0.65:
                chosen = "aerial_loop"
            elif r < 0.78:
                chosen = "figure_eight"
            elif r < 0.90:
                chosen = "turbo_swoop"
            else:
                chosen = "cruise"

        pick_kind = "cruise" if chosen == "aerial_loop" else chosen
        tx, ty, final_mode = self._pick_aerial_target(
            body, bounds, screen_list, platforms, cursor, pick_kind
        )
        if chosen == "aerial_loop":
            final_mode = "aerial_loop"

        self.flying = True
        self.landing = False
        self.mode = final_mode
        self.target = (tx, ty)
        self.flight_until = now + duration
        self.thrust = 0.72
        self.boost = 0.85 if final_mode in ("turbo_swoop", "screen_cross", "aerial_loop") else 0.45
        self.boost_until = now + (1.1 if final_mode in ("turbo_swoop", "screen_cross") else 0.55)
        self.flight_phase = "takeoff"
        self._waypoint_count = 0
        self._manual_flight = bool(manual)
        self._takeoff_at = now
        self._loop_progress = 0.0
        self._loop_dir = 1.0 if tx >= body.x else -1.0
        self._flare_active = False
        self._fig8_center = (tx, ty)
        self._fig8_phase = 0.0
        self._swoop_stage = 0
        self._swoop_dir = 1.0 if tx >= body.x else -1.0
        self._boost_event_pending = False
        self.idle_since = 0.0

        body.grounded = False
        body.platform = None
        body.flying = True
        body.vy = min(body.vy, -215.0)
        dx = tx - body.x
        body.vx = max(-205.0, min(205.0, dx * 0.45))

        if final_mode == "screen_cross":
            comment = random.choice(JETPACK_CROSS_LINES)
        elif final_mode in JETPACK_MODE_LINES:
            comment = JETPACK_MODE_LINES[final_mode]
        else:
            comment = random.choice(JETPACK_LINES)
        return {"action": "takeoff", "mode": final_mode, "comment": comment, "duration": round(duration, 1)}

    def stop(self, now: float, body, cooldown: float = 4.0):
        was_flying = self.flying or self.landing
        self.flying = False
        self.landing = False
        self.thrust = 0.0
        self.boost = 0.0
        self.boost_until = 0.0
        self.flight_phase = "idle"
        self.target = None
        self._manual_flight = False
        self._flare_active = False
        self._loop_progress = 0.0
        self._fig8_center = None
        self._swoop_stage = 0
        self._boost_event_pending = False
        body.flying = False
        if was_flying:
            self.flights_completed += 1
            self.last_landed_at = now
            self.idle_since = now
            self.cooldown_until = max(self.cooldown_until, now + max(1.5, float(cooldown)))

    def idle_seconds(self, now: float, equipped: bool) -> float:
        if not equipped or self.flying or self.landing:
            self.idle_since = 0.0
            return 0.0
        if self.idle_since <= 0.0:
            self.idle_since = now
            return 0.0
        return max(0.0, now - self.idle_since)

    def should_auto_stow(self, now: float, *, equipped: bool, locked: bool = False, idle_limit_s: float = 22.0) -> bool:
        if not equipped or locked or self.flying or self.landing:
            return False
        return self.idle_seconds(now, equipped) >= max(5.0, float(idle_limit_s))

    def tick(
        self,
        dt: float,
        now: float,
        body,
        bounds,
        screens=None,
        platforms=(),
        cursor=None,
        *,
        equipped: bool,
        mobility_mode: str = DEFAULT_MOBILITY_MODE,
        emotion: str = "observando",
        drive: float = 0.4,
        wander_hz: float = 2.0,
        cheer_hz: float = 2.0,
        asleep: bool = False,
        blocked: bool = False,
    ) -> dict | None:
        try:
            dt_f = float(dt)
        except (TypeError, ValueError):
            dt_f = 0.016
        step_dt = max(0.001, min(0.1, dt_f if math.isfinite(dt_f) else 0.016))
        self._phase = (self._phase + step_dt * 14.0) % (math.tau * 20.0)
        preset = MOBILITY_PRESETS[normalize_mobility_mode(mobility_mode)]

        if not equipped or asleep or (blocked and not self._manual_flight) or body.held:
            if self.flying or self.landing or body.flying:
                self.stop(now, body, cooldown=3.0)
            if equipped and not asleep:
                self.fuel = min(1.0, self.fuel + step_dt * 0.34)
            return None

        if self.flying:
            boosting = now < self.boost_until and self.fuel > 0.14
            base_burn = 0.125 if mobility_mode != "hiperativo" else 0.10
            burn = base_burn * (1.28 if boosting else 1.0)
            self.fuel = max(0.0, self.fuel - burn * step_dt)

            if self.fuel <= 0.08 or now >= self.flight_until:
                self.flying = False
                self.landing = True
                self.flight_phase = "landing"
                self.boost = 0.0
                self.thrust = max(0.42, self.thrust * 0.72)
            else:
                screen_list = normalize_screens(screens, fallback=bounds) if screens is not None else [bounds]
                multi = len(screen_list) > 1
                cur_idx = screen_index_for_point(body.x, body.y, screen_list) if multi else 0
                sl, st, sr, sb = screen_list[cur_idx]

                if self.target is None:
                    tx, ty, m = self._pick_aerial_target(body, bounds, screen_list, platforms, cursor, "cruise")
                    self.target = (tx, ty)
                    self.mode = m

                if self.mode in ("cursor_escort", "hover_inspect") and cursor is not None:
                    ul, ut, ur, ub = union_bounds(screen_list) if multi else (sl, st, sr, sb)
                    side = -1.0 if cursor[0] > body.x else 1.0
                    off_x = 128.0 if self.mode == "hover_inspect" else 148.0
                    off_y = 58.0 if self.mode == "hover_inspect" else 72.0
                    ntx = min(ur - 95.0, max(ul + 95.0, cursor[0] + side * off_x))
                    nty = min(ub - 145.0, max(ut + 90.0, cursor[1] - off_y))
                    otx, oty = self.target
                    follow_a = min(1.0, step_dt * 5.0)
                    self.target = (otx + (ntx - otx) * follow_a, oty + (nty - oty) * follow_a)

                tx, ty = self.target
                max_spd = preset["flight_speed"] * (1.26 if boosting else 1.0)
                takeoff_frac = max(0.0, min(1.0, (now - self._takeoff_at) / 0.42))
                takeoff_ramp = takeoff_frac * takeoff_frac * (3.0 - 2.0 * takeoff_frac)
                eff_spd = max_spd * (0.50 + 0.50 * takeoff_ramp)

                dx = tx - body.x
                dy = (ty + math.sin(self._phase * 0.42) * 16.0) - body.y
                dist = math.hypot(dx, dy)

                if self.mode == "figure_eight":
                    if self._fig8_center is None:
                        self._fig8_center = (sl + (sr - sl) * 0.5, st + (sb - st) * 0.36)
                    self._fig8_phase += step_dt * 1.45
                    cx, cy = self._fig8_center
                    rx = min(290.0, max(120.0, (sr - sl) * 0.24))
                    ry = min(115.0, max(58.0, (sb - st) * 0.14))
                    ftx = min(sr - 90.0, max(sl + 90.0, cx + math.sin(self._fig8_phase) * rx))
                    fty = min(sb - 150.0, max(st + 85.0, cy + math.sin(self._fig8_phase * 2.0) * ry))
                    dx = ftx - body.x
                    dy = fty - body.y
                    des_vx = max(-eff_spd, min(eff_spd, dx * 2.65))
                    des_vy = max(-eff_spd * 0.85, min(eff_spd * 0.85, dy * 2.65))
                elif self.mode == "turbo_swoop":
                    if self._swoop_stage == 0 and dist < 85.0:
                        self._swoop_stage = 1
                        self.boost_until = max(self.boost_until, now + 1.35)
                        self._boost_event_pending = True
                        dip_x = sl + 115.0 if self._swoop_dir > 0 else sr - 115.0
                        dip_y = max(st + 120.0, sb - 175.0)
                        self.target = (dip_x, dip_y)
                    elif self._swoop_stage == 1 and dist < 95.0:
                        self._swoop_stage = 2
                        rise_x = sl + (sr - sl) * 0.5
                        rise_y = st + (sb - st) * 0.24
                        self.target = (rise_x, rise_y)
                    elif self._swoop_stage == 2 and dist < 80.0:
                        self.mode = "cruise"
                        ntx, nty, nm = self._pick_aerial_target(body, bounds, screen_list, platforms, cursor, "cruise")
                        self.target = (ntx, nty)
                        self.mode = nm
                    tx, ty = self.target
                    dx = tx - body.x
                    dy = ty - body.y
                    swoop_spd = eff_spd * (1.28 if self._swoop_stage == 1 else 1.05)
                    des_vx = max(-swoop_spd, min(swoop_spd, dx * 2.35))
                    des_vy = max(-swoop_spd * 0.90, min(swoop_spd * 0.90, dy * 2.45))
                elif self.mode == "aerial_loop" and takeoff_frac >= 0.82 and self._loop_progress < 1.0:
                    prev_lp = self._loop_progress
                    self._loop_progress = min(1.0, self._loop_progress + step_dt * 1.02)
                    if prev_lp < 0.22 <= self._loop_progress:
                        self.boost_until = max(self.boost_until, now + 0.85)
                        self._boost_event_pending = True
                    ang = self._loop_progress * math.tau
                    loop_r = min(122.0, max(68.0, (sb - st) * 0.15))
                    des_vx = self._loop_dir * math.cos(ang) * (eff_spd * 0.78) + dx * 0.40
                    des_vy = -math.sin(ang) * (loop_r * 3.25) + dy * 0.30
                else:
                    if dist < 58.0 and self.mode != "hover_inspect":
                        if self.mode == "window_hop" and self._waypoint_count >= 1:
                            self.flying = False
                            self.landing = True
                            self.flight_phase = "landing"
                        else:
                            self._waypoint_count += 1
                            if self.mode == "cursor_escort":
                                nxt_mode = "cursor_escort"
                            elif cursor is not None and random.random() < 0.30:
                                nxt_mode = "cursor_escort"
                            elif random.random() < 0.22:
                                nxt_mode = "figure_eight"
                            else:
                                nxt_mode = "cruise"
                            ntx, nty, nm = self._pick_aerial_target(body, bounds, screen_list, platforms, cursor, nxt_mode)
                            self.target = (ntx, nty)
                            self.mode = nm
                            if nm == "figure_eight":
                                self._fig8_center = (ntx, nty)
                                self._fig8_phase = 0.0
                            dx = ntx - body.x
                            dy = nty - body.y
                    if self.mode == "hover_inspect":
                        des_vx = max(-eff_spd * 0.65, min(eff_spd * 0.65, dx * 1.85))
                        des_vy = max(-eff_spd * 0.60, min(eff_spd * 0.60, dy * 2.05))
                    else:
                        des_vx = max(-eff_spd, min(eff_spd, dx * 2.15))
                        des_vy = max(-eff_spd * 0.86, min(eff_spd * 0.86, dy * 2.40))

                steer = min(1.0, step_dt * (5.8 if boosting else 4.9))
                body.vx += (des_vx - body.vx) * steer
                body.vy += (des_vy - body.vy) * steer
                body.grounded = False
                body.platform = None
                body.flying = True

                if self.mode == "aerial_loop" and 0.02 < self._loop_progress < 0.98:
                    loop_spin = self._loop_dir * self._loop_progress * 360.0
                    body.angle = wrap_angle(loop_spin)
                else:
                    bank_limit = 24.0 if boosting else 19.0
                    bank_target = max(-bank_limit, min(bank_limit, body.vx * 0.048))
                    body.angle = wrap_angle(body.angle + wrap_angle(bank_target - body.angle) * min(1.0, step_dt * 8.0))
                body.omega *= max(0.0, 1.0 - step_dt * 7.0)

                speed_ratio = math.hypot(body.vx, body.vy) / max(1.0, preset["flight_speed"])
                climb_bonus = max(0.0, -body.vy / 420.0) * 0.22
                target_boost = 1.0 if boosting else max(0.0, min(0.55, (speed_ratio - 0.85) * 0.8 + climb_bonus))
                self.boost += (target_boost - self.boost) * min(1.0, step_dt * 9.0)
                target_thrust = min(1.0, (0.55 + 0.45 * takeoff_ramp) * (0.64 + min(0.36, speed_ratio * 0.36 + climb_bonus + self.boost * 0.25)))
                self.thrust += (target_thrust - self.thrust) * min(1.0, step_dt * 12.0)

                if takeoff_frac < 0.85:
                    self.flight_phase = "takeoff"
                elif self.boost >= 0.65:
                    self.flight_phase = "boost"
                elif self.mode in ("aerial_loop", "figure_eight", "turbo_swoop"):
                    self.flight_phase = "acrobatic"
                else:
                    self.flight_phase = "cruise"

                boost_now = self._boost_event_pending
                self._boost_event_pending = False
                return {
                    "action": "flying",
                    "thrust": self.thrust,
                    "boost": self.boost,
                    "fuel": self.fuel,
                    "mode": self.mode,
                    "phase": self.flight_phase,
                    "boost_triggered": boost_now,
                }

        if self.landing:
            screen_list = normalize_screens(screens, fallback=bounds) if screens is not None else [bounds]
            cur_idx = screen_index_for_point(body.x, body.y, screen_list)
            cur = screen_list[cur_idx]
            _ex, ey = body.extents()
            dist_floor = max(0.0, cur[3] - (body.y + ey))
            dist_plat = 9999.0
            for _h, pl, pr, pt in (platforms or ()):
                if pl <= body.x <= pr - CLOSE_BUTTONS:
                    d_p = pt - (body.y + ey)
                    if -6.0 <= d_p < dist_plat:
                        dist_plat = max(0.0, d_p)
            dist_surface = min(dist_floor, dist_plat)
            flare = dist_surface <= 130.0
            self._flare_active = flare
            self.flight_phase = "flare" if flare else "landing"
            self.boost = max(0.0, self.boost - step_dt * 6.0)

            body.flying = True
            body.vx *= max(0.0, 1.0 - step_dt * (4.6 if flare else 2.5))
            if flare:
                target_vy = max(24.0, min(90.0, dist_surface * 0.78))
                body.vy += (target_vy - body.vy) * min(1.0, step_dt * 8.2)
                target_t = min(0.88, 0.58 + 0.30 * (1.0 - dist_surface / 130.0))
                self.thrust += (target_t - self.thrust) * min(1.0, step_dt * 12.0)
            else:
                body.vy = min(172.0, body.vy + 330.0 * step_dt)
                target_t = max(0.24, 0.50 - max(0.0, body.vy) / 520.0)
                self.thrust += (target_t - self.thrust) * min(1.0, step_dt * 10.0)
            body.angle = wrap_angle(body.angle + wrap_angle(0.0 - body.angle) * min(1.0, step_dt * 10.0))
            body.omega *= max(0.0, 1.0 - step_dt * 10.0)

            near_floor = dist_floor <= 14.0
            near_plat = dist_plat <= 12.0
            if body.grounded or near_floor or near_plat:
                body.vy = min(body.vy, 40.0)
                self.stop(now, body, cooldown=random.uniform(5.0, 9.0))
                return {"action": "landed", "fuel": self.fuel, "soft": True}
            return {
                "action": "landing",
                "thrust": self.thrust,
                "boost": self.boost,
                "fuel": self.fuel,
                "flare": flare,
                "phase": self.flight_phase,
            }

        body.flying = False
        self.flight_phase = "idle"
        self.thrust = max(0.0, self.thrust - step_dt * 5.0)
        self.boost = max(0.0, self.boost - step_dt * 6.0)
        self.fuel = min(1.0, self.fuel + step_dt * 0.34)
        if equipped and body.grounded and self.idle_since <= 0.0:
            self.idle_since = now

        if (
            body.grounded
            and self.fuel >= 0.40
            and now >= self.cooldown_until
            and emotion not in ("dormindo", "triste", "assustado", "dramatico")
        ):
            playful_jp = (
                "feliz", "curioso", "contente", "empolgado",
                "inspirado", "travesso", "orgulhoso", "apaixonado",
            )
            mood_boost = 1.45 if emotion in playful_jp else 0.95
            w_hz = float(wander_hz) if math.isfinite(float(wander_hz)) else 0.0
            c_hz = float(cheer_hz) if math.isfinite(float(cheer_hz)) else 0.0
            d_val = float(drive) if math.isfinite(float(drive)) else 0.0
            neural_boost = 1.0 + min(0.8, (max(0.0, w_hz) + max(0.0, c_hz)) / 12.0) + max(0.0, d_val) * 0.4
            prob = preset["jetpack_rate"] * mood_boost * neural_boost * step_dt
            if math.isfinite(prob) and random.random() < min(0.35, max(0.0, prob)):
                return self.trigger_flight(
                    now,
                    body,
                    bounds,
                    screens=screens,
                    platforms=platforms,
                    cursor=cursor,
                    mobility_mode=mobility_mode,
                    manual=False,
                )
        return None
