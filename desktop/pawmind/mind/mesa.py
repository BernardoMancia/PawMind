import math

from ..ajustes import (
    ALCANCE_NOTEBOOK,
    FOCO_MAXIMO_HZ,
    FRACAO_ESCONDIDA_NOTEBOOK,
    JANELA_PEDIDOS_S,
    LIMIAR_LEVANTAR_HZ,
    LIMIAR_SENTAR_HZ,
    PEDIDO_VALIDADE_S,
)
from ..core.physics import GRAVITY, wrap_angle
from ..core.screens import has_horizontal_path, normalize_screens, screen_index_for_point
from ..log import log
from ..mathutil import clamp
from ..plataforma.zorder import ensure_always_on_top
from ..world.notebook import Notebook

INTERVALO_TOPO = 0.25
DESK_MAX_SIT_S = 35.0
DESK_BREAK_COOLDOWN_S = 50.0
DESK_ARRIVE_DX = 28.0
DESK_ARRIVE_DY = 128.0
DESK_WALK_SPEED = 235.0
DESK_WALK_SPEED_FAR = 280.0
POST_READ_HOLD_S = 0.85


def focus_level(pool_rates):
    return clamp(pool_rates.get("FOCUS", 0.0) / FOCO_MAXIMO_HZ)


def distraction_level(pool_rates):
    return clamp(max(pool_rates.get("PLAYFUL", 0.0), pool_rates.get("CURIOUS", 0.0)) / FOCO_MAXIMO_HZ)


def pull(pool_rates):
    return clamp(distraction_level(pool_rates) - focus_level(pool_rates))


class DeskController:

    def __init__(self):
        self.at_desk = False
        self.left_at = 0.0

    def tick(self, now, sentar_hz, pode):
        before = self.at_desk
        if self.at_desk:
            if not pode or sentar_hz < LIMIAR_LEVANTAR_HZ:
                self.at_desk = False
                self.left_at = now
        elif pode and sentar_hz >= LIMIAR_SENTAR_HZ:
            self.at_desk = True
        return (before, self.at_desk) if before != self.at_desk else None


class MesaController:

    def __init__(self, debug, app):
        self._app = app
        self.decisao = DeskController()
        self.caderno = Notebook(app)
        self.debug = debug
        self.ancora = None
        self.ultimo_topo = -1e9
        self.pedido_ate = 0.0
        self.em_pedido = False
        self.pode_no_pedido = False
        self.pedidos = []
        self.recusou = False
        self.visivel = False
        self.escondido = False
        self.sentado_desde = 0.0
        self.pausa_ate = 0.0
        self.max_sit_s = DESK_MAX_SIT_S
        self.break_cooldown_s = DESK_BREAK_COOLDOWN_S
        self.approaching = False
        self.approach_required = False
        self.approach_until = 0.0
        self._approach_leap_cd = 0.0
        self._approach_stuck_t = 0.0
        self._approach_last_x = 0.0
        self._sit_settle_until = 0.0
        self._reading_session = False
        self._reading_until = 0.0
        self._reading_leave_after = False
        self._post_read_leave_at = 0.0

    @property
    def sentado(self):
        return self.decisao.at_desk

    def desk_target_xy(self, body=None) -> tuple[float, float]:
        cx = float(self.caderno.x()) + float(self.caderno.width()) * 0.5
        ey = float(body.extents()[1]) if body is not None else 67.0
        sy = float(self.caderno.y()) + (2.0 * FRACAO_ESCONDIDA_NOTEBOOK - 1.0) * ey
        return (cx, sy)

    def is_near_desk(self, body, max_dx: float = DESK_ARRIVE_DX, max_dy: float = DESK_ARRIVE_DY) -> bool:
        if body is None:
            return True
        tx, ty = self.desk_target_xy(body)
        return abs(float(body.x) - tx) <= max_dx and abs(float(body.y) - ty) <= max_dy

    def begin_reading(self, now: float, min_duration: float = 4.0, leave_after: bool = True):
        self._reading_session = True
        self._reading_until = max(self._reading_until, float(now) + max(1.5, float(min_duration)))
        self._reading_leave_after = bool(leave_after)
        self._post_read_leave_at = 0.0

    def clear_reading(self):
        self._reading_session = False
        self._reading_until = 0.0
        self._reading_leave_after = False
        self._post_read_leave_at = 0.0

    def is_reading_locked(
        self,
        now: float,
        *,
        speaking: bool = False,
        bubble_visible: bool = False,
        pending_work: bool = False,
    ) -> bool:
        if not self.sentado:
            return False
        if pending_work:
            self._post_read_leave_at = 0.0
            return True
        if self._reading_session:
            if speaking or bubble_visible or now < self._reading_until:
                self._post_read_leave_at = 0.0
                return True
            if self._reading_leave_after:
                if self._post_read_leave_at <= 0.0:
                    self._post_read_leave_at = now + POST_READ_HOLD_S
                if now < self._post_read_leave_at:
                    return True
        return False

    def should_leave_after_reading(
        self,
        now: float,
        *,
        speaking: bool = False,
        bubble_visible: bool = False,
        pending_work: bool = False,
        focus_active: bool = False,
    ) -> bool:
        if not self.sentado or not self._reading_session or not self._reading_leave_after or focus_active:
            return False
        if speaking or bubble_visible or pending_work or now < self._reading_until:
            self._post_read_leave_at = 0.0
            return False
        if self._post_read_leave_at <= 0.0:
            self._post_read_leave_at = now + POST_READ_HOLD_S
            return False
        return now >= self._post_read_leave_at

    def request_approach(
        self,
        now: float,
        body=None,
        *,
        required: bool = True,
        duracao: float | None = None,
        max_sit_s: float | None = None,
    ) -> bool:
        self.pausa_ate = 0.0
        if max_sit_s is not None:
            self.max_sit_s = max(8.0, float(max_sit_s))
        if self.sentado:
            self.approaching = False
            self.approach_required = False
            return True
        if self.escondido:
            self.alternar_notebook()
        self.approaching = True
        self.approach_required = bool(self.approach_required or required)
        if body is not None:
            tx, _ty = self.desk_target_xy(body)
            dist = abs(float(body.x) - tx)
            self._approach_last_x = float(body.x)
        else:
            dist = 600.0
            self._approach_last_x = 0.0
        timeout = max(25.0, dist / 70.0 + 14.0)
        if duracao is not None:
            timeout = max(timeout, float(duracao))
        self.approach_until = max(self.approach_until, float(now) + timeout)
        self._approach_stuck_t = 0.0
        return False

    def cancel_approach(self):
        self.approaching = False
        self.approach_required = False
        self.approach_until = 0.0
        self._approach_stuck_t = 0.0

    def sit_at_desk(self, now: float, body=None) -> bool:
        if self.escondido:
            return False
        was = self.decisao.at_desk
        self.decisao.at_desk = True
        self.approaching = False
        self.approach_required = False
        self.approach_until = 0.0
        self._approach_stuck_t = 0.0
        self.em_pedido = False
        self.sentado_desde = float(now)
        self._sit_settle_until = float(now) + 0.16
        self.ancora = (self.caderno.x(), self.caderno.y())
        self.caderno.set_working(True)
        self.caderno.raise_()
        excl = self._app.window_reg.exclude_hwnds() if hasattr(self._app, "window_reg") else None
        ensure_always_on_top(int(self.caderno.winId()), force=True, exclude_hwnds=excl)
        if body is not None:
            body.vx = 0.0
            body.vy = 0.0
            body.angle = 0.0
            body.omega = 0.0
            body.grounded = True
            body.platform = None
        return not was

    def step_approach(self, dt: float, now: float, body, bounds, screens=None) -> str:
        if not self.approaching:
            return "idle"
        if self.sentado:
            self.cancel_approach()
            return "arrived"
        if self.escondido or body.held or now >= self.approach_until:
            self.cancel_approach()
            return "cancelled"
        tx, sit_y = self.desk_target_xy(body)
        dy = sit_y - float(body.y)
        if self.is_near_desk(body) and (body.grounded or abs(dy) <= 95.0):
            self.sit_at_desk(now, body)
            return "arrived"

        step_dt = max(0.008, min(0.10, float(dt)))
        screen_list = normalize_screens(screens, fallback=bounds) if screens else [bounds]
        multi = len(screen_list) > 1
        cur_idx = screen_index_for_point(body.x, body.y, screen_list) if multi else 0
        desk_cy = float(self.caderno.y()) + float(self.caderno.height()) * 0.5
        desk_idx = screen_index_for_point(tx, desk_cy, screen_list) if multi else 0
        cross_screen = multi and (cur_idx != desk_idx)

        walk_target_x = tx
        if cross_screen and not has_horizontal_path(cur_idx, desk_idx, screen_list):
            cur_r = screen_list[cur_idx]
            dst_r = screen_list[desk_idx]
            ov_l = max(cur_r[0], dst_r[0])
            ov_r = min(cur_r[2], dst_r[2])
            if ov_r > ov_l:
                walk_target_x = max(ov_l + 60.0, min(ov_r - 60.0, tx))
            if abs(float(body.x) - walk_target_x) <= 36.0 and body.grounded:
                if dst_r[1] >= cur_r[3] - 40.0:
                    body.drop_through = True
                    body.jump(0.0, -140.0)
                    return "walking"
                if dst_r[3] <= cur_r[1] + 40.0 and now >= self._approach_leap_cd:
                    self._approach_leap_cd = now + 0.9
                    body.jump(0.0, -1180.0)
                    return "walking"

        if body.grounded and not body.upright():
            body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
            return "walking"

        wdx = walk_target_x - float(body.x)
        dist_x = abs(wdx)
        arrive_eps = DESK_ARRIVE_DX * 0.85
        if dist_x > arrive_eps:
            direction = 1.0 if wdx >= 0.0 else -1.0
            speed = DESK_WALK_SPEED_FAR if (cross_screen or dist_x > 650.0) else DESK_WALK_SPEED
            brake_dist = 20.0 if cross_screen else 56.0
            if dist_x < brake_dist:
                ease = max(0.38, math.sin((dist_x / brake_dist) * (math.pi * 0.5)))
                desired_vx = direction * speed * ease
            else:
                desired_vx = direction * speed
            accel = (2000.0 if cross_screen else 1700.0) * step_dt
            diff = desired_vx - float(body.vx)
            if abs(diff) <= accel:
                body.vx = desired_vx
            else:
                body.vx += math.copysign(accel, diff)
            if body.grounded:
                if abs(float(body.x) - self._approach_last_x) < 1.5:
                    self._approach_stuck_t += step_dt
                    if self._approach_stuck_t >= 0.75:
                        self._approach_stuck_t = 0.0
                        body.jump(direction * 180.0, -340.0)
                else:
                    self._approach_stuck_t = 0.0
                    self._approach_last_x = float(body.x)
        else:
            if body.grounded:
                body.vx *= max(0.0, 1.0 - min(1.0, step_dt * 12.0))
                if abs(body.vx) < 3.0:
                    body.vx = 0.0
            if body.platform is not None and dy > 95.0:
                body.platform = None
                body.grounded = False
                body.drop_through = True
                body.vy = max(float(body.vy), 60.0)
            elif dy < -DESK_ARRIVE_DY and body.grounded and now >= self._approach_leap_cd:
                self._approach_leap_cd = now + 0.85
                need_h = max(60.0, abs(dy) + 45.0)
                jump_vy = -min(1350.0, math.sqrt(2.0 * GRAVITY * need_h))
                body.jump(0.0, jump_vy)
        return "walking"

    def check_arrival(self, now: float, body) -> bool:
        if not self.approaching or self.sentado or self.escondido or body.held:
            return False
        tx, sit_y = self.desk_target_xy(body)
        dx = abs(float(body.x) - tx)
        dy = abs(float(body.y) - sit_y)
        if dx <= DESK_ARRIVE_DX and dy <= DESK_ARRIVE_DY and (body.grounded or dy <= 95.0):
            self.sit_at_desk(now, body)
            return True
        return False

    def pedir(self, now, duracao=None, max_sit_s=None):
        val = PEDIDO_VALIDADE_S if duracao is None else max(3.0, float(duracao))
        self.pausa_ate = 0.0
        self.max_sit_s = DESK_MAX_SIT_S if max_sit_s is None else max(8.0, float(max_sit_s))
        self.pedido_ate = now + val
        self.em_pedido = True
        self.pode_no_pedido = False
        self.pedidos = [t for t in self.pedidos if now - t < JANELA_PEDIDOS_S] + [now]

    def levantar(self, now, cooldown_s=None):
        cd = self.break_cooldown_s if cooldown_s is None else max(0.0, float(cooldown_s))
        estava = self.decisao.at_desk
        self.decisao.at_desk = False
        self.decisao.left_at = now
        self.ancora = None
        self.em_pedido = False
        self.pedido_ate = 0.0
        self.sentado_desde = 0.0
        self.pausa_ate = now + cd
        self.max_sit_s = DESK_MAX_SIT_S
        self.cancel_approach()
        self.clear_reading()
        self.caderno.set_working(False)
        self.caderno.set_active_app("")
        return estava

    def deslocar(self, segundos):
        if self.em_pedido:
            self.pedido_ate += segundos
        if self.sentado_desde > 0.0:
            self.sentado_desde += segundos
        if self.pausa_ate > 0.0:
            self.pausa_ate += segundos
        if self.approach_until > 0.0:
            self.approach_until += segundos
        if self._reading_until > 0.0:
            self._reading_until += segundos
        if self._post_read_leave_at > 0.0:
            self._post_read_leave_at += segundos

    def pedidos_recentes(self):
        return len(self.pedidos)

    def intensidade_pedido(self, now):
        restante = self.pedido_ate - now
        return clamp(restante / PEDIDO_VALIDADE_S) if restante > 0 else 0.0

    def pop_recusa(self):
        recusou, self.recusou = self.recusou, False
        return recusou

    def tick(
        self,
        now,
        rates,
        sentar_hz,
        pode_sentar,
        brincadeira,
        focus_active=False,
        near_desk=True,
        body=None,
        reading_active=False,
    ):
        if reading_active and self.sentado:
            self.caderno.set_working(True)
            return None
        em_pausa = (
            (not self.sentado)
            and (not self.em_pedido)
            and (not self.approaching)
            and (not focus_active)
            and (now < self.pausa_ate)
        )
        expirou_sessao = (
            self.sentado
            and (not focus_active)
            and (not reading_active)
            and self.sentado_desde > 0.0
            and (now - self.sentado_desde) >= self.max_sit_s
        )
        pode_geral = pode_sentar and (not self.escondido) and (not em_pausa) and (not expirou_sessao)
        if not self.sentado:
            wants_sit = pode_geral and (sentar_hz >= LIMIAR_SENTAR_HZ or self.approach_required)
            if wants_sit and not near_desk:
                if not self.approaching:
                    self.request_approach(now, body=body, required=self.approach_required)
                if self.em_pedido:
                    self.pode_no_pedido = True
                    self.pedido_ate = max(self.pedido_ate, now + 4.0)
                self.caderno.set_working(False)
                return None
            if wants_sit and near_desk and self.approach_required:
                if self.sit_at_desk(now, body):
                    if self.debug():
                        log(
                            f"[notebook] sentou apos caminhada "
                            f"(SENTAR {sentar_hz:.1f} Hz, foco {focus_level(rates):.2f})"
                        )
                    return (False, True)
                return None
        pode = pode_geral and (near_desk or self.sentado)
        mudanca = self.decisao.tick(now, sentar_hz, pode)
        if self.em_pedido:
            self.pode_no_pedido = self.pode_no_pedido or pode_geral
            if self.sentado:
                self.em_pedido = False
            elif now >= self.pedido_ate:
                self.em_pedido = False
                self.recusou = self.pode_no_pedido
        self.caderno.set_working(self.sentado)
        if mudanca and mudanca[1]:
            self.approaching = False
            self.approach_required = False
            self.approach_until = 0.0
            self.sentado_desde = now
            self._sit_settle_until = now + 0.16
            self.ancora = (self.caderno.x(), self.caderno.y())
            self.caderno.raise_()
            excl = self._app.window_reg.exclude_hwnds() if hasattr(self._app, "window_reg") else None
            ensure_always_on_top(int(self.caderno.winId()), force=True, exclude_hwnds=excl)
        if mudanca and mudanca[1] is False:
            self.ancora = None
            self.sentado_desde = 0.0
            self.clear_reading()
            if expirou_sessao:
                self.pausa_ate = now + self.break_cooldown_s
                self.max_sit_s = DESK_MAX_SIT_S
                self.caderno.set_active_app("")
            brincadeira.next_at = 0.0
        if mudanca and self.debug():
            log(
                f"[notebook] {'sentou' if mudanca[1] else 'levantou'} "
                f"(SENTAR {sentar_hz:.1f} Hz, foco {focus_level(rates):.2f}, "
                f"distração {distraction_level(rates):.2f})"
            )
        return mudanca

    def pin(self, body, now, dt: float = 0.033):
        if not self.sentado or self.ancora is None:
            return None
        dx = self.caderno.x() - self.ancora[0]
        dy = self.caderno.y() - self.ancora[1]
        if (dx * dx + dy * dy) ** 0.5 > ALCANCE_NOTEBOOK:
            return "arrancado"
        desk_cx, sit_y = self.desk_target_xy(body)
        if (
            now < self._sit_settle_until
            and abs(float(body.x) - desk_cx) <= DESK_ARRIVE_DX * 1.6
            and abs(float(body.y) - sit_y) <= DESK_ARRIVE_DY * 1.2
        ):
            alpha = min(1.0, max(0.20, float(dt) * 18.0))
            body.x = float(body.x) + (desk_cx - float(body.x)) * alpha
            body.y = float(body.y) + (sit_y - float(body.y)) * alpha
        else:
            body.x = desk_cx
            body.y = sit_y
        body.vx = body.vy = 0.0
        body.grounded = True
        if now - self.ultimo_topo >= INTERVALO_TOPO:
            self.caderno.raise_()
            excl = self._app.window_reg.exclude_hwnds() if hasattr(self._app, "window_reg") else None
            ensure_always_on_top(int(self.caderno.winId()), force=False, exclude_hwnds=excl)
            self.ultimo_topo = now
        return None

    def levantar_arrancado(self, now):
        self.levantar(now, cooldown_s=self.break_cooldown_s)

    def set_visible(self, visivel):
        self.visivel = visivel
        self._aplicar_visibilidade()

    def alternar_notebook(self):
        self.escondido = not self.escondido
        if self.escondido:
            self.cancel_approach()
            self.clear_reading()
            if self.sentado:
                self.decisao.at_desk = False
                self.ancora = None
                self.caderno.set_working(False)
        self._aplicar_visibilidade()

    def _aplicar_visibilidade(self):
        self.caderno.setVisible(self.visivel and not self.escondido)

    def fechar(self):
        self.caderno.close()
