import os

import pytest
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pawmind.app import PawMindApp
from pawmind.body.desenho_rosto import aparencia_de, draw_face
from pawmind.body.furry_face import compute_fullbody_pose
from pawmind.core.emotion import EYE_SHAPES
from pawmind.core.jetpack import JETPACK_FLIGHT_MODES, JetpackFlight
from pawmind.core.physics import Body
from pawmind.paths import Paths
from pawmind.settings_store import SettingsStore
from pawmind.store import write_json
from pawmind.world.sound_engine import SoundEngine


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_jetpack_new_flight_modes_afterburner_and_live_cursor_escort():
    bounds = (0.0, 0.0, 1280.0, 720.0)
    for mode in ("figure_eight", "turbo_swoop", "hover_inspect", "cursor_escort", "aerial_loop"):
        assert mode in JETPACK_FLIGHT_MODES
        jp = JetpackFlight()
        body = Body(320.0, 650.0, 56.0, 67.0)
        body.grounded = True
        ev = jp.trigger_flight(10.0, body, bounds, cursor=(900.0, 320.0), manual=True, preferred_mode=mode)
        assert ev["action"] == "takeoff" and ev["mode"] == mode
        t = 10.0
        for step in range(45):
            t += 0.033
            cur = (900.0 - step * 10.0, 320.0)
            res = jp.tick(0.033, t, body, bounds, cursor=cur, equipped=True, emotion="empolgado")
            body.step(0.033, bounds, [])
            assert res is not None
        assert jp.thrust > 0.25

    jp_b = JetpackFlight()
    body_b = Body(400.0, 640.0, 56.0, 67.0)
    body_b.grounded = True
    jp_b.trigger_flight(20.0, body_b, bounds, manual=True, preferred_mode="cruise")
    assert jp_b.trigger_boost(21.0, duration=1.4) is True
    res_b = jp_b.tick(0.033, 21.05, body_b, bounds, equipped=True, emotion="feliz")
    assert res_b is not None and res_b["action"] == "flying"
    assert res_b.get("boost_triggered") is True
    assert jp_b.boost > 0.7


def test_jetpack_visual_no_clipping_harness_boost_pose_and_sfx(qapp):
    ap = aparencia_de({"acessorios": {"jetpack": "#546e7a"}})
    art_dir = Paths().art

    for pid in ("palacio", "lupy", "dokkie", "delphy", "luke"):
        img = QImage(220, 220, QImage.Format_ARGB32)
        img.fill(0)
        p = QPainter(img)
        p.translate(110, 110)
        draw_face(
            p,
            dict(EYE_SHAPES["empolgado"]),
            (0.2, -0.1),
            1.0,
            "empolgado",
            aparencia=ap,
            pet_id=pid,
            hd_art=True,
            art_dir=art_dir,
            jetpack_thrust=0.95,
            jetpack_phase=1.3,
            jetpack_boost=0.90,
            jetpack_fuel=0.65,
            jetpack_flare=False,
            flying=True,
            walk_vx=260.0,
            walk_vy=-140.0,
        )
        p.end()
        bottom_clip = 0
        for x in range(20, 200):
            if QColor.fromRgba(img.pixel(x, 218)).alpha() > 80:
                bottom_clip += 1
        assert bottom_clip == 0

    pose_hover = compute_fullbody_pose(now=1.0, flying=True, jetpack_thrust=0.45, jetpack_boost=0.0, walk_vx=0.0, walk_vy=0.0)
    pose_boost = compute_fullbody_pose(now=1.0, flying=True, jetpack_thrust=1.0, jetpack_boost=1.0, walk_vx=320.0, walk_vy=-200.0)
    assert pose_boost["larm_rot"] > pose_hover["larm_rot"] + 10.0
    assert abs(pose_boost["torso_rot"]) > abs(pose_hover["torso_rot"])

    sfx = SoundEngine(enabled=True, volume=0.4)
    for name in ("jetpack", "jetpack_boost", "jetpack_land"):
        wav = sfx.get_wav(name)
        assert wav.startswith(b"RIFF") and len(wav) > 4000
    sfx.close()


def test_jetpack_app_boost_retrigger_and_landing_burst(qapp, tmp_path):
    paths = Paths(root=tmp_path)
    paths.pets.mkdir(parents=True, exist_ok=True)
    write_json(paths.definicao("palacio"), {"nome": "Palacio", "seed": 7})
    store = SettingsStore(paths)
    store.perms["ativo"] = True
    app = PawMindApp(store, paths=paths)
    try:
        ev1 = app.trigger_jetpack_flight(auto_equip=True, preferred_mode="figure_eight")
        assert ev1 is not None and ev1["action"] == "takeoff" and ev1["mode"] == "figure_eight"
        assert app.jetpack.flying is True

        ev2 = app.trigger_jetpack_flight(auto_equip=True)
        assert ev2 is not None and ev2["action"] == "boost"
        assert app.pet.jetpack_boost >= 0.8

        app.pet.emit_landing_burst()
        kinds = {pt[6] for pt in app.pet._particles}
        assert "shockring" in kinds and "smoke" in kinds and "plasma" in kinds
    finally:
        app.quit()
