from __future__ import annotations

import math
import random
import time

from ..core.inventory import (
    ALL_PLAYABLE_TOY_IDS,
    AUTONOMY_MIN_GAP_S,
    EXTRA_TOY_IDS,
    ITEM_CATALOG,
    LASER_MAX_SESSION_S,
    MUSIC_CLASH_TOYS,
)
from ..core.pet_computer import compose_melody
from ..core.physics import wrap_angle
from ..world.toys_pack import SKETCHPAD_ARTS

_FLOOR_TOYS = frozenset({
    "music_box",
    "rubber_duck",
    "trampoline",
    "skateboard",
    "pogo_stick",
    "rc_car",
    "punching_bag",
    "mini_piano",
    "drum_kit",
    "dj_turntable",
    "confetti_cannon",
    "karaoke_mic",
    "snow_globe",
    "prism_lamp",
    "mini_rocket",
    "crystal_ball",
    "plushie",
    "pizza_box",
    "mini_arcade",
    "pinwheel",
})

_AIR_TOYS = frozenset({
    "paper_plane",
    "frisbee",
    "boomerang",
    "mini_drone",
})

_MID_TOYS = frozenset({
    "bubble_wand",
    "sketchpad",
    "basketball",
    "magic_wand",
    "butterfly_jar",
    "yo_yo",
})

_ON_TOP_TOYS = frozenset({"trampoline", "disco_ball"})

_LEAP_TOYS = frozenset({
    "frisbee",
    "paper_plane",
    "beach_ball",
    "boomerang",
    "bubble_wand",
    "butterfly_jar",
    "mini_drone",
})


class InventoryController:
    def __init__(self, app_ref):
        self.app = app_ref
        self.mission: dict | None = None
        self.play_focus: dict | None = None
        self._play_rest_until = time.monotonic() + 12.0
        self._last_ball_touch = time.monotonic()
        self._last_notebook_touch = time.monotonic()
        self._last_decide = time.monotonic() - 4.0
        self._last_laser_reward = 0.0
        self._laser_active_since = 0.0
        self._laser_catches = 0
        self._laser_pause_until = 0.0
        self._treat_spawned_at = 0.0
        self._last_trampoline_bounce = 0.0
        self._last_yarn_kick = 0.0
        self._last_duck_poke = 0.0
        self._last_play_say = 0.0
        self._sketch_idx = 0
        self._recent_auto_take: tuple[float, str] | None = None

    def _extra_widget(self, item_id: str, create: bool = False):
        tw = getattr(self.app, "toy_widgets", None)
        if isinstance(tw, dict) and item_id in tw:
            return tw[item_id]
        if create and hasattr(self.app, "ensure_toy_widget"):
            return self.app.ensure_toy_widget(item_id)
        return getattr(self.app, f"{item_id}_toy", None)

    def has_visible_animated_toy(self) -> bool:
        tw = getattr(self.app, "toy_widgets", None)
        if isinstance(tw, dict):
            return any(w is not None and w.isVisible() for w in tw.values())
        for tid in ("laser", "music_box", "treat") + EXTRA_TOY_IDS:
            w = self._extra_widget(tid)
            if w is not None and w.isVisible():
                return True
        return False

    def is_actively_playing(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else now
        app = self.app
        if self.mission is not None:
            return True
        if getattr(app, "laser_toy", None) is not None and app.laser_toy.isVisible():
            return True
        if getattr(app, "treat_toy", None) is not None and app.treat_toy.isVisible():
            return True
        pf = self.play_focus
        if pf is not None and t < float(pf.get("until", 0.0)):
            return self._item_coords(pf["item"]) is not None
        return False

    def focus_toy(self, item_id: str, now: float | None = None, duration: float = 18.0):
        if item_id not in ALL_PLAYABLE_TOY_IDS:
            return
        t = time.monotonic() if now is None else float(now)
        self.play_focus = {
            "item": item_id,
            "until": t + max(6.0, float(duration)),
            "next_interact": t + 0.35,
            "interactions": 0,
        }
        self._play_rest_until = 0.0

    def sync_initial_visibility(self):
        app = self.app
        inv = app.inventory
        app.ball_stored = not inv.is_out("ball")
        app.mesa.escondido = not inv.is_out("notebook")
        if inv.is_out("jetpack") and not app.has_jetpack():
            app.toggle_jetpack(True, announce=False)
        if inv.is_out("laser") and not inv.is_locked("laser"):
            inv.set_out("laser", False, auto=True)
            app.laser_toy.hide()
            inv.save()
        elif not inv.is_out("laser"):
            app.laser_toy.hide()
        if not inv.is_out("music_box"):
            app.music_box_toy.hide()
        if inv.is_out("treat"):
            inv.set_out("treat", False, auto=True)
            inv.save()
        app.treat_toy.hide()
        for tid in EXTRA_TOY_IDS:
            if inv.is_out(tid):
                w = self._extra_widget(tid, create=True)
                if w is not None:
                    w.show()
            else:
                w = self._extra_widget(tid, create=False)
                if w is not None:
                    w.hide()

    def note_ball_activity(self, now: float | None = None):
        self._last_ball_touch = time.monotonic() if now is None else now

    def note_notebook_activity(self, now: float | None = None):
        self._last_notebook_touch = time.monotonic() if now is None else now

    def _spawn_xy(self, item_id: str, l: float, t: float, r: float, b: float, px: float, py: float, widget=None) -> tuple[float, float]:
        nx = min(r - 95.0, max(l + 95.0, px + (140.0 if px < (l + r) * 0.5 else -140.0)))
        if item_id == "disco_ball":
            return ((l + r) * 0.5, t + 95.0)
        if item_id in _AIR_TOYS:
            return (nx, max(t + 100.0, min(b - 150.0, py - 80.0)))
        if item_id in _MID_TOYS:
            return (nx, max(t + 125.0, b - 135.0))
        if item_id in _FLOOR_TOYS:
            half_h = (widget.height() * 0.5) if widget is not None else 36.0
            return (nx, max(t + 90.0, b - max(22.0, half_h)))
        return (nx, max(t + 100.0, b - 88.0))

    def request_take(self, item_id: str, *, auto: bool = False, announce: bool = True) -> tuple[bool, str]:
        app = self.app
        inv = app.inventory
        if item_id not in ITEM_CATALOG:
            return False, f"Item desconhecido: {item_id}"
        if auto and inv.is_locked(item_id):
            return False, f"'{ITEM_CATALOG[item_id]['nome']}' está travado pelo usuário."
        now = time.monotonic()
        ext_music = bool(hasattr(app, "is_external_audio_playing") and app.is_external_audio_playing())
        if auto and ext_music and item_id in MUSIC_CLASH_TOYS:
            return False, "Já está tocando música no computador — curtindo o som atual!"
        if auto and (
            bool(getattr(app.mesa, "approaching", False))
            or (hasattr(app, "pet_computer_svc") and app.pet_computer_svc.is_reading_active(now))
        ):
            return False, "Ocupado usando o computador PawOS no momento!"
        if item_id in ALL_PLAYABLE_TOY_IDS and app.mesa.sentado:
            if not (getattr(app, "focus_timer", None) and app.focus_timer.running):
                app.menu_levantar_notebook(cooldown_s=35.0)

        l, t, r, b = app.current_screen_bounds()
        px, py = app.pet.body.x, app.pet.body.y
        target_widget = self._extra_widget(item_id, create=(item_id in EXTRA_TOY_IDS))
        nx, ny = self._spawn_xy(item_id, l, t, r, b, px, py, widget=target_widget)

        if item_id == "ball":
            app.ball_stored = False
            app.ball.body.x = nx
            app.ball.body.y = b - 44.0
            app.ball.body.vx = random.uniform(-90.0, 90.0)
            app.ball.body.vy = -180.0
            app.ball.body.grounded = False
            inv.set_out("ball", True, auto=auto)
            self._last_ball_touch = now
            app.update_visibility()
            self.focus_toy("ball", now)
            msg = "Peguei minha bolinha da mochila! Bora brincar!"
        elif item_id == "notebook":
            if app.mesa.escondido:
                app.mesa.alternar_notebook()
            inv.set_out("notebook", True, auto=auto)
            self._last_notebook_touch = now
            app.update_visibility()
            msg = "Tirei meu notebook PawOS da mochila!"
        elif item_id == "jetpack":
            if not app.has_jetpack():
                app.toggle_jetpack(True, launch=False, announce=False)
            inv.set_out("jetpack", True, auto=auto)
            if not auto and hasattr(app, "trigger_jetpack_flight") and not app.jetpack.flying:
                app.trigger_jetpack_flight(auto_equip=True)
            msg = "Jetpack tirado da mochila e turbinas acionadas!"
        elif item_id == "laser":
            app.laser_toy.spawn_at(nx, max(b - 130.0, py - 20.0))
            self._laser_active_since = now
            self._laser_catches = 0
            self._laser_pause_until = 0.0
            inv.set_out("laser", True, auto=auto)
            msg = "Liguei o Ponteiro Laser! Vou caçar esse pontinho!"
        elif item_id == "music_box":
            app.music_box_toy.spawn_at(nx, b - 34.0)
            inv.set_out("music_box", True, auto=auto)
            if not ext_music:
                self.play_music_box()
            else:
                app.pet.start_dance(3.0)
            self.focus_toy("music_box", now)
            msg = "Tirei minha Caixa de Música da mochila!"
        elif item_id == "treat":
            app.shop.consume_treat()
            if app.mesa.sentado:
                app.menu_levantar_notebook(cooldown_s=35.0)
            app.treat_toy.throw_near(nx, max(b - 150.0, py - 40.0), vx=(nx - px) * 0.8, vy=-220.0)
            self._treat_spawned_at = now
            inv.set_out("treat", True, auto=auto)
            msg = "Oba, petisco! Vou correndo pegar!"
        elif item_id in EXTRA_TOY_IDS:
            w = target_widget if target_widget is not None else self._extra_widget(item_id, create=True)
            if w is not None:
                w.spawn_at(nx, ny)
                if item_id == "sketchpad" and not w.pixel_grid and not w.primitives and not w.strokes:
                    art_title, art_grid = SKETCHPAD_ARTS[self._sketch_idx % len(SKETCHPAD_ARTS)]
                    self._sketch_idx += 1
                    w.set_art(title=f"{art_title} · {app.nome}", pixel_grid=art_grid)
            inv.set_out(item_id, True, auto=auto)
            if item_id == "disco_ball":
                app.pet.start_dance(3.6)
            self.focus_toy(item_id, now)
            nome = ITEM_CATALOG[item_id]["nome"]
            if item_id == "magic_dice" and w is not None:
                msg = f"Rolei o {nome}: caiu {w.face}!"
            else:
                msg = f"Tirei {nome} da mochila! Bora brincar!"
        else:
            return False, "Item não suportado."

        if auto and item_id in ITEM_CATALOG:
            self._recent_auto_take = (now, item_id)
        app.sound.play("pickup")
        app.pet.emit_particles("stars" if app.pet.star_fx_enabled else "hearts", 6)
        app.record_plus_event("item_managed", detail=f"Pegou {ITEM_CATALOG[item_id]['nome']}")
        if item_id in EXTRA_TOY_IDS or item_id in ("ball", "laser", "music_box"):
            app.record_plus_event("toy_play", detail=f"Brincou com {ITEM_CATALOG[item_id]['nome']}")
            if hasattr(app, "self_identity") and app.self_identity is not None:
                app.self_identity.reinforce_experience("toys", item_id, valence=0.35, reason=f"Brincou com {item_id}")
        app.save_plus_state()
        if announce:
            app.say(msg, icon="🎒", duration=4.0, ambient=auto)
        return True, msg

    def request_take_random(self, *, auto: bool = False, category: str = "todos", announce: bool = True) -> tuple[bool, str]:
        app = self.app
        inv = app.inventory
        ext_music = bool(hasattr(app, "is_external_audio_playing") and app.is_external_audio_playing())
        candidates = []
        for tid in ALL_PLAYABLE_TOY_IDS:
            if inv.is_out(tid):
                continue
            if auto and inv.is_locked(tid):
                continue
            if ext_music and tid in MUSIC_CLASH_TOYS:
                continue
            if category != "todos" and ITEM_CATALOG[tid].get("categoria") != category:
                continue
            candidates.append(tid)
        if not candidates:
            candidates = [tid for tid in ALL_PLAYABLE_TOY_IDS if not inv.is_out(tid)]
        if not candidates:
            return False, "Todos os brinquedos disponíveis já estão na tela!"
        pick = inv._pick_diverse_toy(
            candidates,
            cognitive=getattr(app, "cognitive", None),
            self_identity=getattr(app, "self_identity", None),
        )
        return self.request_take(pick, auto=auto, announce=announce)

    def request_play_now(self, *, announce: bool = True) -> tuple[bool, str]:
        now = time.monotonic()
        visible = self._visible_playable_toys()
        if visible:
            pick = random.choice(visible)
            self.focus_toy(pick, now, duration=20.0)
            nome = ITEM_CATALOG[pick]["nome"]
            msg = f"Indo brincar agora com {nome}!"
            if announce:
                self.app.say(msg, icon="🎮", duration=3.5)
            return True, msg
        return self.request_take_random(auto=False, announce=announce)

    def request_stow_all(self, *, auto: bool = False, announce: bool = True) -> tuple[bool, str]:
        inv = self.app.inventory
        self.mission = None
        self.play_focus = None
        count = 0
        for tid in ALL_PLAYABLE_TOY_IDS:
            if inv.is_out(tid) and (not auto or not inv.is_locked(tid)):
                ok, _ = self._finish_stow(tid, auto=auto, announce=False)
                if ok:
                    count += 1
        if count == 0:
            return False, "Nenhum brinquedo aberto na tela para guardar."
        msg = f"Guardei {count} brinquedo(s) na mochila! Tudo organizadinho!"
        if announce:
            self.app.say(msg, icon="🎒", duration=3.8, ambient=auto)
        return True, msg

    def request_stow(self, item_id: str, *, auto: bool = False, walk_first: bool = True, announce: bool = True) -> tuple[bool, str]:
        app = self.app
        inv = app.inventory
        if item_id == "notes":
            if not app.mischief.things:
                return False, "Não há bilhetes ou memes soltos para recolher."
            if walk_first:
                t = app.mischief.things[0]
                self.mission = {
                    "action": "tidy_notes",
                    "item": "notes",
                    "target_x": float(t.x),
                    "target_y": float(t.y),
                    "auto": auto,
                    "announce": announce,
                    "deadline": time.monotonic() + 7.0,
                }
                return True, "Indo recolher meus bilhetes soltos..."
            app.clear_things()
            app.sound.play("stow")
            app.record_plus_event("item_managed", detail="Recolheu bilhetes e memes")
            if announce:
                app.say("Recolhi minha bagunça! Tudo organizadinho!", icon="🧹", duration=3.8, ambient=auto)
            return True, "Bagunça recolhida!"

        if item_id not in ITEM_CATALOG:
            return False, f"Item desconhecido: {item_id}"
        if auto and inv.is_locked(item_id):
            return False, f"'{ITEM_CATALOG[item_id]['nome']}' está travado pelo usuário."
        if self.play_focus is not None and self.play_focus.get("item") == item_id:
            self.play_focus = None
        if not auto and self._recent_auto_take is not None:
            t_take, taken_id = self._recent_auto_take
            if taken_id == item_id and (time.monotonic() - t_take) <= 45.0:
                if hasattr(app, "cognitive") and hasattr(app.cognitive, "record_contextual_feedback"):
                    app.cognitive.record_contextual_feedback("backpack_item", item_id, -0.75)
                self._recent_auto_take = None
        if item_id == "jetpack":
            if app.has_jetpack():
                app.toggle_jetpack(False, announce=announce)
            inv.set_out("jetpack", False, auto=auto)
            app.sound.play("stow")
            app.pet.emit_particles("stars", 5)
            app.record_plus_event("item_managed", detail="Guardou Jetpack")
            app.save_plus_state()
            return True, "Jetpack guardado na mochila!"

        target = self._item_coords(item_id)
        if walk_first and target is not None and not app.asleep and not app.castigo.dentro:
            self.mission = {
                "action": "stow",
                "item": item_id,
                "target_x": target[0],
                "target_y": target[1],
                "auto": auto,
                "announce": announce,
                "deadline": time.monotonic() + 7.0,
            }
            return True, f"Indo buscar {ITEM_CATALOG[item_id]['nome']} para guardar na mochila..."
        return self._finish_stow(item_id, auto=auto, announce=announce)

    def _item_coords(self, item_id: str) -> tuple[float, float] | None:
        app = self.app
        if item_id == "ball" and app.ball.isVisible():
            return (float(app.ball.body.x), float(app.ball.body.y))
        if item_id == "notebook" and app.mesa.caderno.isVisible():
            c = app.mesa.caderno
            return (float(c.x() + c.width() / 2.0), float(c.y() + c.height() / 2.0))
        if item_id == "laser" and app.laser_toy.isVisible():
            return (float(app.laser_toy.x_pos), float(app.laser_toy.y_pos))
        if item_id == "music_box" and app.music_box_toy.isVisible():
            return (float(app.music_box_toy.x_pos), float(app.music_box_toy.y_pos))
        if item_id == "treat" and app.treat_toy.isVisible():
            return (float(app.treat_toy.body.x), float(app.treat_toy.body.y))
        if item_id in EXTRA_TOY_IDS:
            w = self._extra_widget(item_id)
            if w is not None and w.isVisible():
                if hasattr(w, "anchor_xy"):
                    ax, ay = w.anchor_xy()
                    return (float(ax), float(ay))
                if hasattr(w, "body"):
                    return (float(w.body.x), float(w.body.y))
                return (float(w.x_pos), float(w.y_pos))
        return None

    def _visible_playable_toys(self) -> list[str]:
        app = self.app
        out: list[str] = []
        for tid in EXTRA_TOY_IDS:
            w = self._extra_widget(tid)
            if w is not None and w.isVisible():
                out.append(tid)
        if getattr(app, "music_box_toy", None) is not None and app.music_box_toy.isVisible():
            out.append("music_box")
        if getattr(app, "ball", None) is not None and app.ball.isVisible() and not app.ball_stored:
            out.append("ball")
        return out

    def _finish_stow(self, item_id: str, *, auto: bool, announce: bool) -> tuple[bool, str]:
        app = self.app
        inv = app.inventory
        if self.play_focus is not None and self.play_focus.get("item") == item_id:
            self.play_focus = None
        if item_id == "ball":
            app.ball_stored = True
            inv.set_out("ball", False, auto=auto)
            app.update_visibility()
            msg = "Guardei minha bolinha na mochila!"
        elif item_id == "notebook":
            if not app.mesa.escondido:
                app.mesa.alternar_notebook()
                app.pet_state.at_desk = False
                app.pet_state.desk_top = None
            inv.set_out("notebook", False, auto=auto)
            app.update_visibility()
            msg = "Guardei meu notebook PawOS na mochila!"
        elif item_id == "laser":
            app.laser_toy.hide()
            self._laser_active_since = 0.0
            self._laser_catches = 0
            self._laser_pause_until = 0.0
            inv.set_out("laser", False, auto=auto)
            msg = "Ufa, já cacei bastante! Desliguei e guardei o Ponteiro Laser!" if auto else "Desliguei e guardei o Ponteiro Laser!"
        elif item_id == "music_box":
            app.music_box_toy.hide()
            if hasattr(app, "music_player"):
                app.music_player.stop()
            inv.set_out("music_box", False, auto=auto)
            msg = "Guardei a Caixa de Música na mochila!"
        elif item_id == "treat":
            app.treat_toy.hide()
            inv.set_out("treat", False, auto=auto)
            msg = "Guardei o petisco!"
        elif item_id in EXTRA_TOY_IDS:
            w = self._extra_widget(item_id)
            if w is not None:
                w.hide()
            inv.set_out(item_id, False, auto=auto)
            msg = f"Guardei {ITEM_CATALOG[item_id]['nome']} na mochila!"
        else:
            return False, "Item não suportado."
        app.sound.play("stow")
        app.pet.emit_particles("stars" if app.pet.star_fx_enabled else "smoke", 7)
        app.record_plus_event("item_managed", detail=f"Guardou {ITEM_CATALOG[item_id]['nome']}")
        app.save_plus_state()
        if announce:
            app.say(msg, icon="🎒", duration=3.8, ambient=auto)
        return True, msg

    def play_music_box(self) -> dict:
        app = self.app
        if hasattr(app, "music_player") and app.music_player is not None:
            res = app.music_player.play_composed(mood=app.pet_state.emotion)
            app.music_box_toy.mark_playing(float(res.get("duration_s", 5.0)))
            app.pet.emit_particles("notes", 8)
            app.pet.start_dance(min(5.0, float(res.get("duration_s", 3.5))))
            return res
        mel = compose_melody(mood=app.pet_state.emotion)
        app.music_box_toy.mark_playing(2.8)
        app.sound.play_notes(mel["notes"])
        app.pet.emit_particles("notes", 6)
        app.pet.start_dance(2.8)
        return mel

    def _perform_toy_interaction(self, tid: str, w, now: float, body):
        app = self.app
        ext_music = bool(hasattr(app, "is_external_audio_playing") and app.is_external_audio_playing())
        say_txt = ""
        say_icon = "🎮"

        if tid == "ball":
            side = 1.0 if app.ball.body.x >= body.x else -1.0
            app.ball.kick(side * random.uniform(360.0, 560.0), -random.uniform(280.0, 440.0))
            self._last_ball_touch = now
            app.sound.play("bounce")
            app.pet.emit_particles("stars", 5)
            if body.grounded:
                body.jump(side * 60.0, -220.0)
        elif tid == "music_box":
            if ext_music:
                app.pet.start_dance(3.0)
                app.pet.emit_particles("notes", 6)
            else:
                self.play_music_box()
        elif tid == "yarn_ball" and w is not None:
            side = 1.0 if w.body.x >= body.x else -1.0
            w.kick(side * random.uniform(260.0, 440.0), -250.0)
            self._last_yarn_kick = now
            app.sound.play("bounce")
            app.pet.emit_particles("stars", 5)
        elif tid == "bubble_wand" and w is not None:
            w.blow_burst(5)
            if body.grounded:
                body.jump(random.uniform(-60.0, 60.0), -300.0)
            app.sound.play("pickup")
            app.pet.emit_particles("stars", 5)
        elif tid == "paper_plane" and w is not None:
            side = 1.0 if w.x_pos >= body.x else -1.0
            w.launch(side * random.uniform(290.0, 420.0), -180.0)
            if body.grounded:
                body.jump(0.0, -280.0)
            app.sound.play("launch")
            app.pet.emit_particles("stars", 4)
        elif tid == "rubber_duck" and w is not None:
            w.squeeze()
            self._last_duck_poke = now
            app.pet.emit_particles("hearts", 5)
        elif tid == "disco_ball" and w is not None:
            w.last_interaction = now
            app.pet.start_dance(3.8)
            app.pet.emit_particles("confetti", 10)
            if not ext_music:
                app.sound.play("dance")
        elif tid == "sketchpad" and w is not None:
            art_title, art_grid = SKETCHPAD_ARTS[self._sketch_idx % len(SKETCHPAD_ARTS)]
            self._sketch_idx += 1
            w.set_art(title=f"{art_title} · {app.nome}", pixel_grid=art_grid)
            app.sound.play("pickup")
            app.pet.emit_particles("stars", 7)
            app.record_plus_event("art_drawn", detail=f"Desenhou {art_title} na lousa")
            say_txt = f"Olha só! Desenhei '{art_title}' na minha Lousa!"
            say_icon = "🖌️"
        elif tid == "trampoline" and w is not None:
            w.trigger_bounce()
            self._last_trampoline_bounce = now
            body.jump(random.uniform(-140.0, 140.0), -660.0, random.choice([-360.0, 360.0]))
            app.sound.play("bounce")
            app.pet.emit_particles("stars", 8)
        elif tid == "magic_dice" and w is not None:
            face, _prompt = w.roll()
            app.sound.play("roulette")
            app.pet.emit_particles("stars", 7)
            if face == 6 and hasattr(app, "festa"):
                app.festa.fogos.launch(body.x, body.y - 40.0)
            elif face == 4 and body.grounded:
                body.jump(0.0, -420.0, 360.0)
            elif face == 3 and not ext_music and hasattr(app, "music_player"):
                app.music_player.play_composed(style="animado", mood="empolgado")
        elif w is not None and hasattr(w, "interact_pet"):
            fx = w.interact_pet(body.x, body.y)
            if isinstance(fx, dict):
                sfx = fx.get("sfx")
                if sfx and not (ext_music and tid in MUSIC_CLASH_TOYS):
                    app.sound.play(sfx)
                parts = fx.get("particles")
                if parts:
                    app.pet.emit_particles(parts, 7)
                anim = fx.get("anim")
                if anim and hasattr(app.pet, "trigger_anim"):
                    app.pet.trigger_anim(anim, 1.5)
                dance_s = float(fx.get("dance_s", 0.0) or 0.0)
                if dance_s > 0.0:
                    app.pet.start_dance(dance_s)
                if fx.get("jump_vy") and body.grounded:
                    body.jump(
                        float(fx.get("jump_vx", 0.0) or 0.0),
                        float(fx.get("jump_vy", -300.0)),
                        float(fx.get("jump_omega", 0.0) or 0.0),
                    )
                if fx.get("care_snack") and hasattr(app, "care"):
                    app.care.act("snack")
                rel_sad = float(fx.get("relieve_sad", 0.0) or 0.0)
                if rel_sad > 0.0 and hasattr(app, "sad"):
                    app.sad.relieve(rel_sad)
                say_txt = str(fx.get("say", "") or "")
                say_icon = str(fx.get("icon", "🎮") or "🎮")

        app.drives.stimulate("play", 0.35)
        app.drives.touched("play", 0.25)
        app.record_plus_event("toy_play", detail=f"Brincou com {ITEM_CATALOG[tid]['nome']}")
        if hasattr(app, "self_identity") and app.self_identity is not None:
            app.self_identity.reinforce_experience("toys", tid, valence=0.25)
        if say_txt and (now - self._last_play_say) >= 24.0:
            self._last_play_say = now
            app.say(say_txt, icon=say_icon, duration=4.2, ambient=True)

    def _tick_active_play(self, dt: float, now: float, bounds: tuple[float, float, float, float]):
        app = self.app
        body = app.pet.body
        blocked = (
            body.held
            or not body.grounded
            or getattr(app, "in_flight", False)
            or app.asleep
            or app.castigo.dentro
            or getattr(app.castigo, "plaquinha", None) is not None
            or app.mesa.sentado
            or bool(getattr(app.mesa, "approaching", False))
            or getattr(app.pet_state, "waiting_user", False)
            or app.jetpack.flying
            or app.jetpack.landing
            or self.mission is not None
            or app.laser_toy.isVisible()
            or app.treat_toy.isVisible()
        )
        if blocked:
            if self.play_focus is not None and (app.asleep or app.castigo.dentro or app.mesa.sentado or bool(getattr(app.mesa, "approaching", False))):
                self.play_focus = None
            app.pet_state.playing_toy = False
            return

        if self.play_focus is not None:
            tid = self.play_focus["item"]
            if now >= self.play_focus["until"] or self._item_coords(tid) is None:
                self.play_focus = None
                self._play_rest_until = now + random.uniform(5.0, 10.0)

        if self.play_focus is None and now >= self._play_rest_until:
            visible = self._visible_playable_toys()
            if visible:
                non_ball = [t for t in visible if t != "ball"]
                pool = non_ball if non_ball else visible
                chosen = random.choice(pool)
                self.focus_toy(chosen, now, duration=random.uniform(14.0, 22.0))

        if self.play_focus is None:
            app.pet_state.playing_toy = False
            return

        tid = self.play_focus["item"]
        coords = self._item_coords(tid)
        if coords is None:
            self.play_focus = None
            app.pet_state.playing_toy = False
            return

        w = app.ball if tid == "ball" else self._extra_widget(tid)
        tx, ty = coords
        app.behavior.look_at(tx, ty, now)

        user_dragging = bool(getattr(w, "dragging", False) or getattr(w, "_dragging", False))
        if user_dragging:
            app.pet_state.playing_toy = False
            return

        app.pet_state.playing_toy = True
        dx = tx - body.x
        dy = ty - body.y
        reach_x = 34.0 if tid in _ON_TOP_TOYS else 62.0

        if abs(dx) > reach_x:
            if body.grounded and not body.upright():
                body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
            else:
                direction = 1.0 if dx > 0.0 else -1.0
                target_spd = 265.0 if tid in _AIR_TOYS or tid in ("rc_car", "skateboard", "yarn_ball", "ball") else 210.0
                desired_vx = direction * target_spd
                accel = 1350.0 * max(0.008, min(0.08, dt))
                diff = desired_vx - body.vx
                if abs(diff) <= accel:
                    body.vx = desired_vx
                else:
                    body.vx += math.copysign(accel, diff)
                if tid in _LEAP_TOYS and dy < -75.0 and abs(dx) < 130.0 and body.grounded:
                    body.jump(direction * 140.0, -340.0)
        else:
            if body.grounded:
                body.vx *= max(0.0, 1.0 - min(1.0, dt * 10.0))
                if abs(body.vx) < 4.0:
                    body.vx = 0.0
            if now >= self.play_focus["next_interact"]:
                self._perform_toy_interaction(tid, w, now, body)
                self.play_focus["interactions"] = int(self.play_focus.get("interactions", 0)) + 1
                self.play_focus["next_interact"] = now + random.uniform(2.5, 4.2)
                if self.play_focus["interactions"] >= 4:
                    self.play_focus = None
                    self._play_rest_until = now + random.uniform(6.0, 11.0)
                    app.pet_state.playing_toy = False

    def tick_frame(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens: list):
        app = self.app
        body = app.pet.body
        if app.ball.isVisible() and (app.ball.dragging or abs(app.ball.body.vx) > 20.0 or abs(app.ball.body.vy) > 20.0):
            self._last_ball_touch = now
        if app.mesa.sentado:
            self._last_notebook_touch = now

        if app.laser_toy.isVisible():
            if self._laser_active_since <= 0.0:
                self._laser_active_since = now
            if app.laser_toy._dragging:
                self._laser_active_since = now
            caught = app.laser_toy.step(dt, now, bounds, (body.x, body.y))
            laser_elapsed = now - max(self._laser_active_since, app.laser_toy.last_interaction)
            if not app.laser_toy._dragging and not app.inventory.is_locked("laser") and (
                laser_elapsed >= LASER_MAX_SESSION_S or self._laser_catches >= 5
            ):
                self._finish_stow("laser", auto=True, announce=True)
            elif not body.held and not app.asleep and not app.castigo.dentro and not app.mesa.sentado and not bool(getattr(app.mesa, "approaching", False)) and not getattr(app.pet_state, "waiting_user", False) and self.mission is None:
                if caught and now - self._last_laser_reward >= 1.8:
                    self._last_laser_reward = now
                    self._laser_catches += 1
                    self._laser_pause_until = now + 0.85
                    app.record_plus_event("laser_chase", detail="Caçou o ponto laser")
                    app.drives.stimulate("play", 0.5)
                    app.drives.touched("play", 0.4)
                    app.pet.emit_particles("stars", 4)
                    if not app.laser_toy._dragging and not app.inventory.is_locked("laser") and self._laser_catches >= 5:
                        self._finish_stow("laser", auto=True, announce=True)
                elif now >= self._laser_pause_until:
                    locked_rest = app.inventory.is_locked("laser") and not app.laser_toy._dragging and ((now - self._laser_active_since) % 26.0) >= 18.0
                    if not locked_rest:
                        if body.grounded and not body.upright():
                            body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
                        else:
                            dx = app.laser_toy.x_pos - body.x
                            dy = app.laser_toy.y_pos - body.y
                            dist = math.hypot(dx, dy)
                            if dist > 28.0:
                                body.vx += (dx / dist) * 760.0 * dt
                                body.vx = max(-390.0, min(390.0, body.vx))
                                if dy < -55.0 and body.grounded:
                                    body.jump(0.0, -320.0)

        if app.music_box_toy.isVisible():
            app.music_box_toy.step(now)

        yarn = self._extra_widget("yarn_ball")
        if yarn is not None and yarn.isVisible():
            yarn.step(dt, bounds, screens=screens)
            if math.hypot(yarn.body.x - body.x, yarn.body.y - body.y) < 58.0 and (now - self._last_yarn_kick) > 1.4:
                self._last_yarn_kick = now
                dir_x = 1.0 if yarn.body.x >= body.x else -1.0
                yarn.kick(dir_x * random.uniform(220.0, 380.0), -220.0)
                app.drives.stimulate("play", 0.35)
                app.pet.emit_particles("stars", 3)

        wand = self._extra_widget("bubble_wand")
        if wand is not None and wand.isVisible():
            wand.step(dt, now, pet_xy=(body.x, body.y))

        plane = self._extra_widget("paper_plane")
        if plane is not None and plane.isVisible():
            plane.step(dt, now, bounds)

        duck = self._extra_widget("rubber_duck")
        if duck is not None and duck.isVisible():
            duck.step(dt, now, bounds, screens=screens)
            if math.hypot(duck.body.x - body.x, duck.body.y - body.y) < 54.0 and (now - self._last_duck_poke) > 3.2:
                self._last_duck_poke = now
                duck.squeeze()

        disco = self._extra_widget("disco_ball")
        if disco is not None and disco.isVisible():
            disco.step(now)

        tramp = self._extra_widget("trampoline")
        if tramp is not None and tramp.isVisible():
            tramp.step(now)
            if abs(body.x - tramp.x_pos) < 56.0 and abs(body.y + 38.0 - tramp.y_pos) < 34.0 and body.vy >= -20.0 and (now - self._last_trampoline_bounce) > 0.7:
                self._last_trampoline_bounce = now
                tramp.trigger_bounce()
                body.jump(random.uniform(-160.0, 160.0), -680.0, random.choice([-360.0, 360.0]))
                app.sound.play("bounce")
                app.pet.emit_particles("stars", 6)
                app.drives.stimulate("play", 0.45)

        dice = self._extra_widget("magic_dice")
        if dice is not None and dice.isVisible():
            dice.step(dt, now, bounds, screens=screens)

        legacy_extras = {"yarn_ball", "bubble_wand", "paper_plane", "rubber_duck", "disco_ball", "sketchpad", "trampoline", "magic_dice"}
        for tid in EXTRA_TOY_IDS:
            if tid in legacy_extras:
                continue
            w = self._extra_widget(tid)
            if w is not None and w.isVisible() and hasattr(w, "step"):
                w.step(dt, now, bounds, screens=screens, pet_xy=(body.x, body.y))

        if app.treat_toy.isVisible():
            app.treat_toy.step(dt, bounds, screens=screens)
            if self._treat_spawned_at > 0.0 and (now - self._treat_spawned_at) > 12.0:
                app.treat_toy.hide()
                app.inventory.set_out("treat", False, auto=True)
                app.care.act("snack")
                app.drives.touched("snack")
                app.drives.stimulate("snack")
                if hasattr(app, "sad"):
                    app.sad.relieve(0.20)
                app.sound.play("care")
                app.pet.emit_particles("hearts", 8)
                app.record_plus_event("treat_caught", detail="Comeu petisco")
                app.say("Nhac! Consegui pegar o petisco! Delícia!", icon="🍪", duration=4.0)
            elif not body.held and not app.asleep and not app.castigo.dentro and not bool(getattr(app.mesa, "approaching", False)) and not getattr(app.pet_state, "waiting_user", False):
                if body.grounded and not body.upright():
                    body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
                else:
                    dx = app.treat_toy.body.x - body.x
                    dy = app.treat_toy.body.y - body.y
                    dist = math.hypot(dx, dy)
                    if dist < 56.0:
                        app.treat_toy.hide()
                        app.inventory.set_out("treat", False, auto=True)
                        app.care.act("snack")
                        app.drives.touched("snack")
                        app.drives.stimulate("snack")
                        if hasattr(app, "sad"):
                            app.sad.relieve(0.25)
                        if hasattr(app, "emotion"):
                            app.emotion.force("feliz", 2.4, now, priority=22, reason="Pegou e comeu um petisco delicioso")
                        app.sound.play("care")
                        app.pet.emit_particles("hearts", 10)
                        if hasattr(app.pet, "trigger_anim"):
                            app.pet.trigger_anim("joy_bounce", 1.2)
                        app.record_plus_event("treat_caught", detail="Pegou petisco arremessado")
                        app.say("Nhac! Que petisco delicioso!", icon="🍪", duration=4.0)
                    else:
                        body.vx += (dx / max(1.0, dist)) * 820.0 * dt
                        body.vx = max(-420.0, min(420.0, body.vx))
                        if dy < -48.0 and body.grounded:
                            body.jump(0.0, -330.0)

        if self.mission is not None:
            m = self.mission
            item_id = m["item"]
            live = self._item_coords(item_id) if m["action"] == "stow" else (
                (float(app.mischief.things[0].x), float(app.mischief.things[0].y)) if app.mischief.things else None
            )
            if live is not None:
                m["target_x"], m["target_y"] = live
            dx = m["target_x"] - body.x
            dy = m["target_y"] - body.y
            dist = math.hypot(dx, dy)
            if dist <= 88.0 or now >= m["deadline"]:
                self.mission = None
                if m["action"] == "tidy_notes":
                    app.clear_things()
                    app.sound.play("stow")
                    app.pet.emit_particles("stars", 6)
                    app.record_plus_event("item_managed", detail="Recolheu bilhetes soltos")
                    if m.get("announce", True):
                        app.say("Recolhi meus bilhetes e deixei a tela limpinha!", icon="🧹", duration=3.8)
                else:
                    self._finish_stow(item_id, auto=bool(m.get("auto")), announce=bool(m.get("announce", True)))
            elif not body.held and not app.castigo.dentro and not getattr(app.pet_state, "waiting_user", False):
                if body.grounded and not body.upright():
                    body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
                else:
                    step_dir = 1.0 if dx >= 0 else -1.0
                    body.vx += step_dir * 720.0 * dt
                    body.vx = max(-360.0, min(360.0, body.vx))
                    if dy < -60.0 and body.grounded:
                        body.jump(step_dir * 120.0, -340.0)
            return

        self._tick_active_play(dt, now, bounds)

        if now - self._last_decide >= 5.0:
            self._last_decide = now
            self._maybe_autonomy(now)

    def _maybe_autonomy(self, now: float):
        app = self.app
        autonomy_lvl = str(app.plus_prefs.get("autonomy_level", "full"))
        if not app.perms.get("mochila_autonoma", True) or autonomy_lvl == "manual" or app.castigo.dentro or app.fullscreen:
            return
        extra_idle = {}
        for tid in EXTRA_TOY_IDS:
            w = self._extra_widget(tid)
            if w is not None and w.isVisible():
                extra_idle[tid] = max(0.0, now - float(getattr(w, "last_interaction", now)))
        ext_music = bool(hasattr(app, "is_external_audio_playing") and app.is_external_audio_playing())
        jp_equipped = app.has_jetpack()
        jp_flying = bool(app.jetpack.flying or app.jetpack.landing)
        jp_idle = app.jetpack.idle_seconds(now, jp_equipped) if jp_equipped else 0.0
        min_gap = 8.0 if app.perms.get("modo_teste", False) else AUTONOMY_MIN_GAP_S
        act = app.inventory.decide_action(
            now,
            emotion=app.pet_state.emotion,
            energy=app.drives.energy,
            hunger=app.care.hunger,
            treats_stock=999,
            audio_groove=float(app._audio_state.get("groove", 0.0)),
            external_music_playing=ext_music,
            asleep=app.asleep,
            at_desk=app.mesa.sentado,
            focus_active=bool(getattr(app, "focus_timer", None) and app.focus_timer.running),
            ball_idle_s=max(0.0, now - self._last_ball_touch) if app.ball.isVisible() else 0.0,
            notebook_idle_s=max(0.0, now - self._last_notebook_touch) if app.mesa.caderno.isVisible() else 0.0,
            music_box_idle_s=max(0.0, now - app.music_box_toy.last_interaction) if app.music_box_toy.isVisible() else 0.0,
            laser_idle_s=max(0.0, now - app.laser_toy.last_interaction) if app.laser_toy.isVisible() else 0.0,
            jetpack_idle_s=jp_idle,
            jetpack_flying=jp_flying,
            extra_idle_s=extra_idle,
            mischief_count=len(app.mischief.things),
            notebook_task_pending=bool(
                (getattr(app, "pet_computer_svc", None) and (app.pet_computer_svc.has_pending_work(now) or app.pet_computer_svc.is_reading_active(now)))
                or bool(getattr(app.mesa, "approaching", False))
            ),
            jetpack_equipped=jp_equipped,
            autonomy_level=autonomy_lvl,
            cognitive=app.cognitive,
            self_identity=getattr(app, "self_identity", None),
            allow_autonomy=True,
            min_gap_s=min_gap,
        )
        if not act:
            return
        if act["action"] == "take":
            is_jp = act["item"] == "jetpack"
            ok, _msg = self.request_take(act["item"], auto=True, announce=(not is_jp))
            if ok and is_jp and hasattr(app, "trigger_jetpack_flight") and not app.jetpack.flying:
                app.trigger_jetpack_flight(auto_equip=True)
        elif act["action"] == "stow":
            if act["item"] == "music_box" and hasattr(app, "music_player"):
                app.music_player.stop()
            quiet_stow = act.get("reason") in ("jetpack_idle", "external_music_active")
            self.request_stow(act["item"], auto=True, walk_first=(act["item"] != "jetpack"), announce=(not quiet_stow))
        elif act["action"] == "tidy_notes":
            self.request_stow("notes", auto=True, walk_first=True, announce=True)
