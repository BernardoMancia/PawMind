from __future__ import annotations

import os
import time

from PySide6.QtCore import QTimer

from ..body.pet import cursor_pos
from ..core.screens import (
    clamp_point_to_screen,
    has_horizontal_path,
    screen_contains_point,
    screen_for_point,
    screen_index_for_point,
)
from ..plataforma.monitors import invalidate_monitor_cache


class ScreenService:
    def __init__(self, app_ref, active_rects_fn, infos_fn):
        self.app = app_ref
        self._active_rects_fn = active_rects_fn
        self._infos_fn = infos_fn

    def screens(self):
        return self._active_rects_fn(bool(self.app.perms.get("multi_monitor", True)))

    def monitor_infos(self):
        return self._infos_fn()

    def current_screen_index(self, x=None, y=None):
        sc = self.screens()
        if x is None or y is None:
            pet = getattr(self.app, "pet", None)
            if pet is None:
                return 0
            x, y = pet.body.x, pet.body.y
        return screen_index_for_point(x, y, sc)

    def current_screen_bounds(self, x=None, y=None):
        sc = self.screens()
        if x is None or y is None:
            pet = getattr(self.app, "pet", None)
            if pet is None:
                return sc[0]
            x, y = pet.body.x, pet.body.y
        return screen_for_point(x, y, sc)

    def bounds(self):
        return self.current_screen_bounds()

    def move_pet_via_portal(self, x, y, dst_idx=None):
        self.app.pet.start_portal("out", 0.45)
        self.app.sound.play("portal")

        def _arrive():
            body = self.app.pet.body
            sc = self.screens()
            target_rect = (
                sc[dst_idx]
                if (dst_idx is not None and 0 <= dst_idx < len(sc))
                else screen_for_point(x, y, sc)
            )
            ex, ey = body.extents()
            nx, ny = clamp_point_to_screen(x, y, ex, ey, target_rect)
            body.x = nx
            body.y = ny
            body.vx = 0.0
            body.vy = -120.0
            body.grounded = False
            body.platform = None
            self.app.behavior.mission = None
            self.app.behavior.target_x = None
            self.app.behavior.travel_target_screen = None
            self.app._last_screen_idx = screen_index_for_point(body.x, body.y, sc)
            self.app.pet.start_portal("in", 0.55)
            self.app.pet.animate(time.monotonic())
            self.app.drives.stimulate("novelty")

        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            _arrive()
        else:
            QTimer.singleShot(220, _arrive)

    def send_to_screen(self, screen_idx: int, instant: bool = False) -> bool:
        infos = self.monitor_infos()
        if not (0 <= screen_idx < len(infos)):
            return False
        if screen_idx != 0 and not self.app.perms.get("multi_monitor", True):
            self.app.apply_perms({**self.app.perms, "multi_monitor": True})
        sc = self.screens()
        if not (0 <= screen_idx < len(sc)):
            return False
        cur_idx = self.current_screen_index()
        l, _t, r, b = sc[screen_idx]
        tx = (l + r) / 2.0
        ty = b - 60.0
        if cur_idx == screen_idx:
            if self.app.pet.body.grounded:
                self.app.pet.body.jump(0.0, -240.0)
            self.app.pet.emit_particles("stars", 6)
            return True
        if self.app.asleep:
            self.app.sleep.wake(startled=False)
        self.app.pet.clear_drama()
        if self.app.mesa.sentado:
            self.app.mesa.levantar_arrancado(time.monotonic())
            self.app.pet_state.at_desk = False
            self.app.pet_state.desk_top = None
        if not instant and has_horizontal_path(cur_idx, screen_idx, sc):
            self.app.behavior.start_screen_walk(tx, screen_idx, time.monotonic())
            self.app.pet.emit_particles("stars", 6)
            self.app.sound.play("launch")
            return True
        self.move_pet_via_portal(tx, ty, dst_idx=screen_idx)
        return True

    def cycle_screen(self, instant: bool = False) -> bool:
        infos = self.monitor_infos()
        if len(infos) < 2:
            return False
        cur = self.current_screen_index()
        nxt = (cur + 1) % len(infos)
        return self.send_to_screen(nxt, instant=instant)

    def summon_to_cursor_screen(self, instant: bool = False) -> bool:
        cx, cy = cursor_pos()
        sc = self._active_rects_fn(True)
        idx = screen_index_for_point(cx, cy, sc)
        return self.send_to_screen(idx, instant=instant)

    def rescue_entities(self, invalidate: bool = True):
        if invalidate:
            invalidate_monitor_cache()
        sc = self.screens()
        if not sc:
            return
        primary = sc[0]
        body = self.app.pet.body
        if not any(screen_contains_point(body.x, body.y, r) for r in sc):
            ex, ey = body.extents()
            body.x, body.y = clamp_point_to_screen(body.x, body.y, ex, ey, primary)
            body.vx = body.vy = 0.0
            body.grounded = False
            body.platform = None
            self.app.behavior.mission = None
            self.app.behavior.target_x = None
            self.app.behavior.travel_target_screen = None
        elif self.app.behavior.travel_target_screen is not None and self.app.behavior.travel_target_screen >= len(sc):
            self.app.behavior.travel_target_screen = None
            self.app.behavior.target_x = None
        ball_b = self.app.ball.body
        if not any(screen_contains_point(ball_b.x, ball_b.y, r) for r in sc):
            ex, ey = ball_b.extents()
            ball_b.x, ball_b.y = clamp_point_to_screen(ball_b.x, ball_b.y, ex, ey, primary)
            ball_b.vx = ball_b.vy = 0.0
        for thing in list(self.app.mischief.things):
            if thing.carried:
                continue
            rect = screen_for_point(thing.x, thing.y, sc)
            hw = thing.width() / 2.0 + 14.0
            hh = thing.height() / 2.0 + 14.0
            nx, ny = clamp_point_to_screen(thing.x, thing.y, hw, hh, rect)
            if abs(nx - thing.x) > 0.5 or abs(ny - thing.y) > 0.5:
                thing.place(nx, ny)
        toy_list = []
        tw = getattr(self.app, "toy_widgets", None)
        if isinstance(tw, dict):
            toy_list.extend(tw.values())
        else:
            for toy_name in (
                "laser_toy",
                "music_box_toy",
                "treat_toy",
                "yarn_ball_toy",
                "bubble_wand_toy",
                "paper_plane_toy",
                "rubber_duck_toy",
                "disco_ball_toy",
                "sketchpad_toy",
                "trampoline_toy",
                "magic_dice_toy",
            ):
                t_w = getattr(self.app, toy_name, None)
                if t_w is not None:
                    toy_list.append(t_w)
        for toy in toy_list:
            if toy is not None and toy.isVisible():
                if hasattr(toy, "anchor_xy"):
                    tx, ty = toy.anchor_xy()
                elif hasattr(toy, "body"):
                    tx, ty = float(toy.body.x), float(toy.body.y)
                elif hasattr(toy, "x_pos") and hasattr(toy, "y_pos"):
                    tx, ty = float(toy.x_pos), float(toy.y_pos)
                else:
                    tx = float(getattr(toy, "cx", toy.x() + toy.width() / 2.0))
                    ty = float(getattr(toy, "cy", toy.y() + toy.height() / 2.0))
                if not any(screen_contains_point(tx, ty, r) for r in sc):
                    nx, ny = clamp_point_to_screen(tx, ty, toy.width() / 2.0 + 8.0, toy.height() / 2.0 + 8.0, primary)
                    if hasattr(toy, "move_to"):
                        toy.move_to(nx, ny)
                    else:
                        if hasattr(toy, "cx"):
                            toy.cx = float(nx)
                        if hasattr(toy, "cy"):
                            toy.cy = float(ny)
                        toy.move(int(nx - toy.width() / 2.0), int(ny - toy.height() / 2.0))
        mesa = getattr(self.app, "mesa", None)
        if mesa is not None and getattr(mesa, "caderno", None) is not None:
            cad = mesa.caderno
            cx = float(cad.x() + cad.width() / 2.0)
            cy = float(cad.y() + cad.height() / 2.0)
            if not any(screen_contains_point(cx, cy, r) for r in sc):
                nx, ny = clamp_point_to_screen(cx, cy, cad.width() / 2.0 + 12.0, cad.height() / 2.0 + 12.0, primary)
                cad.move(int(nx - cad.width() / 2.0), int(ny - cad.height() / 2.0))
                if getattr(mesa, "ancora", None) is not None:
                    mesa.ancora = (float(cad.x() + cad.width() / 2.0), float(cad.y()))
        castigo = getattr(self.app, "castigo", None)
        if castigo is not None:
            for w_attr in ("plaquinha", "cartaz"):
                cw = getattr(castigo, w_attr, None)
                if cw is not None and cw.isVisible():
                    cx = float(cw.x() + cw.width() / 2.0)
                    cy = float(cw.y() + cw.height() / 2.0)
                    if not any(screen_contains_point(cx, cy, r) for r in sc):
                        nx, ny = clamp_point_to_screen(cx, cy, cw.width() / 2.0 + 8.0, cw.height() / 2.0 + 8.0, primary)
                        cw.move(int(nx - cw.width() / 2.0), int(ny - cw.height() / 2.0))
        duo = getattr(self.app, "duo", None)
        if duo is not None and duo.active and getattr(duo, "window", None) is not None:
            bb = duo.window.body
            if not any(screen_contains_point(bb.x, bb.y, r) for r in sc):
                ex, ey = bb.extents()
                bb.x, bb.y = clamp_point_to_screen(bb.x, bb.y, ex, ey, primary)
                bb.vx = bb.vy = 0.0
                bb.grounded = False
                duo.window.animate(time.monotonic())
        now = time.monotonic()
        for overlay_name in ("speech_bubble", "interactive_card", "meme_card"):
            ov = getattr(self.app, overlay_name, None)
            if ov is not None and ov.isVisible() and hasattr(ov, "follow"):
                ov.follow(body.x, body.y, sc, now, pet_visible=self.app.pet.isVisible(), hidden_behind=self.app.hide_ctl.hidden)
        self.app._last_screen_idx = screen_index_for_point(body.x, body.y, sc)
