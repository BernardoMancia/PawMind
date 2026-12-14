import os
import time

import pytest
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pawmind.app import PawMindApp
from pawmind.mind.mesa import POST_READ_HOLD_S
from pawmind.paths import Paths
from pawmind.services.voice_engine import PetVoiceEngine
from pawmind.settings_store import SettingsStore
from pawmind.store import write_json


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _make_app(tmp_path):
    paths = Paths(root=tmp_path)
    paths.pets.mkdir(parents=True, exist_ok=True)
    write_json(paths.definicao("palacio"), {"nome": "Palacio", "seed": 7})
    store = SettingsStore(paths)
    store.perms["ativo"] = True
    app = PawMindApp(store, paths=paths)
    app.update_visibility()
    return app


def _step_walk_frame(app, dt: float, now: float, bounds, screens):
    body = app.pet.body
    app.pet_state.going_to_desk = bool(app.mesa.approaching)
    if app.mesa.approaching:
        ap = app.mesa.step_approach(dt, now, body, bounds, screens=screens)
        if ap == "arrived":
            app.pet_state.going_to_desk = False
            app.pet_state.at_desk = True
            app.pet_state.sitting = True
            app.pet_state.desk_top = app.mesa.caderno.y()
            app.mesa.pin(body, now, dt=dt)
            app.pet.animate(now)
            app.pet_computer_svc.on_pet_seated(now)
            return
    if not app.mesa.sentado:
        body.step(dt, bounds, [], screens=screens, allow_step_jump=bool(app.mesa.approaching))
    if app.mesa.approaching and app.mesa.check_arrival(now, body):
        app.pet_state.going_to_desk = False
        app.pet_state.at_desk = True
        app.pet_state.sitting = True
        app.pet_state.desk_top = app.mesa.caderno.y()
        app.mesa.pin(body, now, dt=dt)
        app.pet.animate(now)
        app.pet_computer_svc.on_pet_seated(now)
    elif app.mesa.sentado:
        app.mesa.pin(body, now, dt=dt)
        app.pet_computer_svc.tick_seated(now)
    app.pet_state.going_to_desk = bool(app.mesa.approaching)
    app.behavior.tick(dt, now, (0.0, 0.0), bounds, app.prof, [], screens=screens)


def test_petos_walks_entire_path_sits_before_speaking_and_stays_until_done_reading(qapp, tmp_path):
    app = _make_app(tmp_path)
    try:
        bounds = (0.0, 0.0, 1280.0, 720.0)
        screens = [bounds]
        app.mesa.caderno.move(1040, 610)
        app.pet.body.x = 120.0
        app.pet.body.y = bounds[3] - app.pet.body.extents()[1]
        app.pet.body.grounded = True
        app.pet.body.vx = 0.0
        app.pet.body.vy = 0.0

        app.pet_computer_svc.news_radar.articles = [
            {
                "id": "art-test-1",
                "title": "Nova descoberta científica no Brasil empolga pesquisadores",
                "publisher": "Agência Brasil",
                "category": "Ciência",
                "link": "https://agenciabrasil.ebc.com.br/ciencia/noticia/teste",
            }
        ]
        say_log = []
        orig_say = app.say

        def _spy_say(*args, **kwargs):
            say_log.append((app.mesa.sentado, app.pet_state.at_desk, app.pet_state.sitting, app.pet.body.x, args[0] if args else ""))
            return orig_say(*args, **kwargs)

        app.say = _spy_say

        art = app.pet_computer_svc.announce_next_headline(force=True)
        assert art is not None
        assert app.mesa.sentado is False
        assert app.mesa.approaching is True
        assert abs(app.pet.body.x - 120.0) < 1.0
        assert len(say_log) == 0
        assert not app.speech_bubble.isVisible()

        now = time.monotonic()
        dt = 0.033
        steps_walked = 0
        max_dx_per_frame = 0.0
        for _ in range(320):
            prev_x = app.pet.body.x
            now += dt
            _step_walk_frame(app, dt, now, bounds, screens)
            step_dx = abs(app.pet.body.x - prev_x)
            if not app.mesa.sentado:
                steps_walked += 1
                max_dx_per_frame = max(max_dx_per_frame, step_dx)
                assert len(say_log) == 0
            else:
                break

        assert steps_walked >= 40
        assert max_dx_per_frame <= 25.0
        assert app.mesa.sentado is True
        assert app.pet_state.at_desk is True
        assert app.pet_state.sitting is True
        assert len(say_log) == 1
        assert say_log[0][0] is True
        assert say_log[0][1] is True
        assert say_log[0][2] is True
        assert app.speech_bubble.isVisible() is True

        app.mesa.sentado_desde = now - 200.0
        app.mesa.tick(
            now,
            {},
            0.0,
            True,
            app.behavior.play,
            focus_active=False,
            near_desk=True,
            body=app.pet.body,
            reading_active=app.pet_computer_svc.is_reading_active(now),
        )
        assert app.mesa.sentado is True

        ok_auto_toy, _ = app.inventory_ctl.request_take("skateboard", auto=True, announce=False)
        assert ok_auto_toy is False
        assert app.mesa.sentado is True

        app.speech_bubble.hide()
        app._tts_speaking = True
        later = app.mesa._reading_until + 5.0
        app.pet_computer_svc.tick_seated(later)
        assert app.mesa.sentado is True

        app._tts_speaking = False
        app.pet_computer_svc.tick_seated(later + 0.1)
        assert app.mesa.sentado is True

        app.pet_computer_svc.tick_seated(later + 0.1 + POST_READ_HOLD_S + 0.2)
        assert app.mesa.sentado is False
        assert app.pet_state.at_desk is False
    finally:
        app.quit()


def test_neural_sit_never_teleports_from_far_away(qapp, tmp_path):
    app = _make_app(tmp_path)
    try:
        app.mesa.caderno.move(1050, 610)
        app.pet.body.x = 140.0
        app.pet.body.y = 720.0 - app.pet.body.extents()[1]
        app.pet.body.grounded = True

        now = time.monotonic()
        mudanca = app.mesa.tick(
            now,
            {},
            15.0,
            True,
            app.behavior.play,
            focus_active=False,
            near_desk=app.mesa.is_near_desk(app.pet.body),
            body=app.pet.body,
            reading_active=False,
        )
        assert mudanca is None
        assert app.mesa.sentado is False
        assert app.mesa.approaching is True
        assert abs(app.pet.body.x - 140.0) < 1.0
    finally:
        app.quit()


def test_petos_walks_across_two_monitors_without_teleporting(qapp, tmp_path):
    app = _make_app(tmp_path)
    try:
        s0 = (0.0, 0.0, 1920.0, 1080.0)
        s1 = (1920.0, 0.0, 3840.0, 1080.0)
        screens = [s0, s1]
        app.mesa.caderno.move(400, 960)
        app.pet.body.x = 2500.0
        app.pet.body.y = 1080.0 - app.pet.body.extents()[1]
        app.pet.body.grounded = True

        say_log = []
        orig_say = app.say
        app.say = lambda *a, **kw: (say_log.append((app.mesa.sentado, app.pet.body.x)), orig_say(*a, **kw))

        out = app.pet_computer_svc.run_app_on_notebook("health")
        assert out
        assert app.mesa.sentado is False
        assert app.mesa.approaching is True
        assert len(say_log) == 0

        now = time.monotonic()
        dt = 0.033
        crossed_seam = False
        for _ in range(500):
            prev_x = app.pet.body.x
            cur_bounds = s0 if app.pet.body.x < 1920.0 else s1
            now += dt
            _step_walk_frame(app, dt, now, cur_bounds, screens)
            assert abs(app.pet.body.x - prev_x) <= 25.0
            if prev_x >= 1920.0 and app.pet.body.x < 1920.0:
                crossed_seam = True
            if app.mesa.sentado:
                break
            assert len(say_log) == 0

        assert crossed_seam is True
        assert app.mesa.sentado is True
        assert len(say_log) == 1
        assert say_log[0][0] is True
    finally:
        app.quit()


def test_drag_cancels_petos_walk_and_pending_speech(qapp, tmp_path):
    app = _make_app(tmp_path)
    try:
        app.mesa.caderno.move(1050, 610)
        app.pet.body.x = 120.0
        app.pet.body.y = 720.0 - app.pet.body.extents()[1]
        app.pet.body.grounded = True

        app.pet_computer_svc.run_app_on_notebook("health")
        assert app.mesa.approaching is True
        assert app.pet_computer_svc.has_pending_work() is True

        app.on_drag_started()
        assert app.mesa.approaching is False
        assert app.mesa.sentado is False
        assert app.pet_state.going_to_desk is False
        assert app.pet_computer_svc.has_pending_work() is False
    finally:
        app.quit()


def test_notebook_moved_mid_walk_redirects_pet_without_teleport(qapp, tmp_path):
    app = _make_app(tmp_path)
    try:
        bounds = (0.0, 0.0, 1280.0, 720.0)
        screens = [bounds]
        app.mesa.caderno.move(1050, 610)
        app.pet.body.x = 200.0
        app.pet.body.y = bounds[3] - app.pet.body.extents()[1]
        app.pet.body.grounded = True

        say_log = []
        orig_say = app.say
        app.say = lambda *a, **kw: (say_log.append((app.mesa.sentado, app.pet.body.x)), orig_say(*a, **kw))

        app.pet_computer_svc.run_app_on_notebook("health")
        assert app.mesa.approaching is True
        now = time.monotonic()
        dt = 0.033
        for _ in range(30):
            now += dt
            _step_walk_frame(app, dt, now, bounds, screens)
        assert app.mesa.sentado is False
        assert app.pet.body.x > 250.0
        assert len(say_log) == 0

        app.mesa.caderno.move(80, 610)
        for _ in range(250):
            prev_x = app.pet.body.x
            now += dt
            _step_walk_frame(app, dt, now, bounds, screens)
            assert abs(app.pet.body.x - prev_x) <= 25.0
            if app.mesa.sentado:
                break
            assert len(say_log) == 0

        assert app.mesa.sentado is True
        assert abs(app.pet.body.x - app.mesa.desk_target_xy(app.pet.body)[0]) <= 30.0
        assert len(say_log) == 1
        assert say_log[0][0] is True
    finally:
        app.quit()


def test_voice_engine_is_busy_tracks_speaking_and_queue():
    ve = PetVoiceEngine(enabled=True)
    assert ve.is_busy is False
    ve.speaking = True
    assert ve.is_busy is True
    ve.speaking = False
    ve._worker_active = True
    assert ve.is_busy is True
    ve._worker_active = False
    ve._queued_items = 1
    assert ve.is_busy is True
    ve.stop()
    assert ve.is_busy is False


def test_excepthook_handles_keyboard_interrupt_gracefully(monkeypatch):
    import sys
    import main as main_mod

    called = []
    orig_called = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: orig_called.append(a))
    main_mod._install_excepthook(on_interrupt=lambda: called.append(True))
    sys.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)
    assert called == [True]
    assert orig_called == []

