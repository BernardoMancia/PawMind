from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtGui import QImage

from pawmind import config
from pawmind.body.behavior import Behavior
from pawmind.body.furry_face import compute_fullbody_pose
from pawmind.body.pet_state import PetState
from pawmind.core.assistant_mode import AssistantDirector
from pawmind.core.autonomy import AutonomyEngine
from pawmind.core.browser_curiosity import (
    BrowserCuriosityEngine,
    build_safe_search_url,
    is_game_running,
)
from pawmind.core.character_memes import BUILTIN_CHARACTER_IDS
from pawmind.core.inventory import JETPACK_STOW_IDLE_S, PetInventory
from pawmind.core.jetpack import JetpackFlight
from pawmind.core.physics import Body


class _FixedRng:
    def __init__(self, val: float = 0.05):
        self._val = val

    def random(self):
        return self._val

    def choice(self, seq):
        return seq[0]

    def uniform(self, a, b):
        return (a + b) * 0.5


def test_music_groove_and_beat_animate_fullbody_pose():
    still = compute_fullbody_pose(now=0.21, emotion="feliz", grounded=True, audio_groove=0.0, audio_beat=0.0)
    grooving = compute_fullbody_pose(now=0.21, emotion="feliz", grounded=True, audio_groove=0.85, audio_beat=0.90)
    assert abs(grooving["head_rot"] - still["head_rot"]) > 4.0
    assert grooving["body_dy"] < still["body_dy"] - 3.0
    assert abs(grooving["larm_rot"] - still["larm_rot"]) > 15.0
    still_t2 = compute_fullbody_pose(now=0.42, emotion="observando", grounded=True, audio_groove=0.0, audio_beat=0.0)
    groove_t2 = compute_fullbody_pose(now=0.42, emotion="observando", grounded=True, audio_groove=0.85, audio_beat=0.90)
    assert abs(groove_t2["tail_rot"] - still_t2["tail_rot"]) > 2.0

    sit_still = compute_fullbody_pose(now=0.21, emotion="contente", grounded=True, sitting=True, audio_groove=0.0, audio_beat=0.0)
    sit_groove = compute_fullbody_pose(now=0.21, emotion="contente", grounded=True, sitting=True, audio_groove=0.80, audio_beat=0.85)
    assert abs(sit_groove["head_rot"] - sit_still["head_rot"]) > 4.0


def test_walk_counterphase_smooth_blend_and_easing():
    p0 = compute_fullbody_pose(now=1.0, walk_vx=160.0, walk_phase=math.pi * 0.5, walk_blend=0.0, grounded=True)
    p5 = compute_fullbody_pose(now=1.0, walk_vx=160.0, walk_phase=math.pi * 0.5, walk_blend=0.5, grounded=True)
    p1 = compute_fullbody_pose(now=1.0, walk_vx=160.0, walk_phase=math.pi * 0.5, walk_blend=1.0, grounded=True)
    assert abs(p0["lleg_rot"]) < 0.01
    assert abs(p5["lleg_rot"]) > 0.5 and abs(p5["lleg_rot"]) < abs(p1["lleg_rot"])
    assert p1["lleg_rot"] * p1["rleg_rot"] < 0.0
    assert p1["larm_rot"] * p1["rarm_rot"] < 0.0
    assert p1["lleg_dy"] < -3.0 and abs(p1["rleg_dy"]) < 0.01

    body = Body(100.0, 500.0, 48.0, 44.0)
    body.grounded = True
    st = PetState()
    beh = Behavior(body, st, None)
    beh._slide_to(500.0, 180.0, dt=0.033)
    assert 0.0 < body.vx < 80.0
    body.x = 478.0
    body.vx = 180.0
    beh._slide_to(500.0, 180.0, dt=0.033)
    assert body.vx < 180.0


def test_jetpack_retro_flare_loop_and_auto_stow():
    jp = JetpackFlight()
    bounds = (0.0, 0.0, 1920.0, 1032.0)
    body = Body(600.0, 988.0, 48.0, 44.0)
    body.grounded = True

    ev = jp.trigger_flight(10.0, body, bounds, manual=True, preferred_mode="aerial_loop")
    assert ev["action"] == "takeoff" and ev["mode"] == "aerial_loop"
    res = jp.tick(0.033, 10.6, body, bounds, equipped=True, emotion="empolgado")
    assert res is not None and res["action"] == "flying"

    jp.flying = False
    jp.landing = True
    body.y = 920.0
    body.vy = 160.0
    land_res = jp.tick(0.05, 12.0, body, bounds, equipped=True, emotion="feliz")
    assert land_res is not None and land_res["action"] == "landing" and land_res.get("flare") is True
    assert body.vy < 155.0

    jp.stop(20.0, body)
    body.grounded = True
    assert jp.should_auto_stow(25.0, equipped=True, locked=False, idle_limit_s=22.0) is False
    assert jp.should_auto_stow(43.0, equipped=True, locked=False, idle_limit_s=22.0) is True
    assert jp.should_auto_stow(43.0, equipped=True, locked=True, idle_limit_s=22.0) is False

    inv = PetInventory()
    inv.set_out("jetpack", True)
    act = inv.decide_action(
        100.0,
        jetpack_equipped=True,
        jetpack_idle_s=JETPACK_STOW_IDLE_S + 2.0,
        jetpack_flying=False,
        autonomy_level="full",
        rng=_FixedRng(),
    )
    assert act is not None and act["action"] == "stow" and act["item"] == "jetpack"

    inv.set_locked("jetpack", True)
    act_locked = inv.decide_action(
        150.0,
        jetpack_equipped=True,
        jetpack_idle_s=JETPACK_STOW_IDLE_S + 30.0,
        jetpack_flying=False,
        autonomy_level="full",
        rng=_FixedRng(),
    )
    assert act_locked is None or act_locked["item"] != "jetpack"


def test_inventory_blocks_and_stows_music_box_when_external_music_plays():
    inv = PetInventory()
    inv.set_out("music_box", True)
    act_stow = inv.decide_action(
        100.0,
        audio_groove=0.55,
        external_music_playing=True,
        autonomy_level="full",
        rng=_FixedRng(),
    )
    assert act_stow is not None and act_stow["action"] == "stow" and act_stow["item"] == "music_box"

    inv.set_out("music_box", False)
    for item_id in ("ball", "yarn_ball", "bubble_wand", "paper_plane", "rubber_duck", "disco_ball", "sketchpad", "trampoline", "magic_dice", "notebook", "laser"):
        inv.set_out(item_id, True)
    act_none = inv.decide_action(
        200.0,
        emotion="empolgado",
        energy=0.9,
        audio_groove=0.60,
        external_music_playing=True,
        jetpack_equipped=True,
        jetpack_flying=True,
        autonomy_level="full",
        rng=_FixedRng(),
    )
    assert act_none is None or act_none["item"] != "music_box"


def test_browser_curiosity_safe_urls_and_strict_game_guard():
    u_g = build_safe_search_url("arte cyberpunk neon", "google")
    u_y = build_safe_search_url("synthwave 140 bpm", "youtube")
    u_w = build_safe_search_url("dragões mitologia", "wikipedia")
    assert u_g.startswith("https://www.google.com/search?q=")
    assert u_y.startswith("https://www.youtube.com/results?search_query=")
    assert u_w.startswith("https://pt.wikipedia.org/w/index.php?search=")
    assert build_safe_search_url("   ", "google") == ""

    assert is_game_running(fullscreen=True)[0] is True
    assert is_game_running(activity="GAMING")[0] is True
    assert is_game_running(vram_game=True)[0] is True
    assert is_game_running(foreground_proc="VALORANT-Win64-Shipping.exe")[0] is True
    assert is_game_running(running_procs=("explorer.exe", "eldenring.exe"))[0] is True
    assert is_game_running(foreground_proc="firefox.exe", running_procs=("explorer.exe", "firefox.exe"))[0] is False

    eng = BrowserCuriosityEngine()
    ok_game, reason_game = eng.can_search_now(1000.0, running_procs=("cs2.exe",), force=True)
    assert ok_game is False and "game_blocked" in reason_game

    ok_free, reason_free = eng.can_search_now(1000.0, running_procs=("firefox.exe",), force=True)
    assert ok_free is True and reason_free == "ok"

    for pid in BUILTIN_CHARACTER_IDS:
        plan = eng.pick_curiosity(pid, pet_name=pid.capitalize(), owner_name="Luke", rng=_FixedRng())
        assert plan["url"].startswith("https://")
        assert plan["query"]


def test_500_themed_300x300_images_and_desktop_memes_postits_signs():
    root = Path(__file__).resolve().parents[2]
    for pid in BUILTIN_CHARACTER_IDS:
        desk_imgs = list((root / "desktop" / "pets" / pid / "memes").rglob("*.webp"))
        and_imgs = list((root / "android" / "pets" / pid / "memes").rglob("*.webp"))
        assert len(desk_imgs) == 100
        assert len(and_imgs) == 100
        sample = QImage(str(desk_imgs[0]))
        assert not sample.isNull() and sample.width() == 300 and sample.height() == 300
        sample_and = QImage(str(and_imgs[0]))
        assert not sample_and.isNull() and sample_and.width() == 300 and sample_and.height() == 300

    assert config.DEFAULT_PERMISSIONS["travessuras"] is True
    assert config.DEFAULT_PERMISSIONS["memes"] is True
    assert config.DEFAULT_PERMISSIONS["bilhetes"] is True
    assert config.DEFAULT_PERMISSIONS["abrir_navegador_autonomo"] is True

    asst = AssistantDirector(raw={"enabled": True})
    assert asst.should_suppress_mischief() is True
    assert asst.allows_friendly_memes_and_notes(focus_active=False) is True
    assert asst.allows_friendly_memes_and_notes(focus_active=True) is False

    aut = AutonomyEngine()
    act = aut.decide_spontaneous_action(
        500.0,
        level="full",
        emotion="feliz",
        energy=0.85,
        memes_enabled=True,
        notes_enabled=True,
        meme_gap_s=60.0,
        rng=_FixedRng(0.05),
    )
    assert act is not None and act["kind"] in ("desktop_meme", "desktop_postit", "meme_card", "sign_message")


def test_app_v130_end_to_end_memes_postits_signs_and_browser_guard(tmp_path):
    from pawmind.app import PawMindApp
    from pawmind.paths import Paths
    from pawmind.settings_store import SettingsStore

    desk_root = Path(__file__).resolve().parents[1]
    paths = Paths(bundle_root=desk_root, data_root=tmp_path)
    store = SettingsStore(paths)
    store.update(dict(config.DEFAULT_PERMISSIONS, rotina=False, iniciar_windows=False, lockscreen_auto=False))
    pet_app = PawMindApp(store, paths)
    try:
        assert pet_app.bring_desktop_meme(force=True) is True
        pet_app.behavior.drop_carried()
        assert pet_app.paste_desktop_postit(force=True) is True
        pet_app.behavior.drop_carried()
        assert pet_app.raise_fun_sign("Teste de Placa PawMind!") is True
        assert len(pet_app.mischief.things) >= 1

        pet_app.fullscreen = True
        blocked_res = pet_app.trigger_browser_curiosity(force=True)
        assert blocked_res["opened"] is False
        assert "game_blocked" in blocked_res["reason"]

        pet_app.fullscreen = False
        pet_app.activity = "BROWSING"
        pet_app._audio_state = {"groove": 0.65, "level": 0.45, "beat": 0.5}
        assert pet_app.is_external_audio_playing() is True
        ok_mb, _ = pet_app.inventory_ctl.request_take("music_box", auto=True, announce=False)
        assert ok_mb is False
    finally:
        pet_app.quit()
