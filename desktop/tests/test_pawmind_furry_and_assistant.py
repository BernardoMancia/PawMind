from __future__ import annotations

from datetime import datetime
import hashlib
import pathlib
import subprocess
import sys
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from pawmind import config
from pawmind.app import PawMindApp
from pawmind.body.behavior import Behavior
from pawmind.body.desenho_rosto import aparencia_de, draw_face
from pawmind.body.furry_face import FURRY_RIGS, compute_fullbody_pose
from pawmind.body.pet_art import BUILTIN_ART_IDS, clear_cache, load_pet_art, load_rig_parts, load_sprite_pack_frame, resolve_art_id
from pawmind.body.pet_state import PetState
from pawmind.core.assistant_mode import AssistantDirector
from pawmind.core.emotion import EYE_SHAPES
from pawmind.core.pet_studio import BUILTIN_IDS
from pawmind.core.physics import Body
from pawmind.core.reminders import ReminderManager, format_due_ptbr, parse_reminder_command
from pawmind.paths import Paths
from pawmind.settings_store import SettingsStore

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DESKTOP_ROOT = REPO_ROOT / "desktop"
ANDROID_ROOT = REPO_ROOT / "android"
FURRY_FIVE = ("palacio", "lupy", "dokkie", "delphy", "luke")
RETIRED_FIVE = ("bryan", "jorge", "mimir", "luna", "lula")


def test_cast_exclusively_five_organic_furry_mascots():
    assert BUILTIN_IDS == FURRY_FIVE
    assert BUILTIN_ART_IDS == FURRY_FIVE
    assert config.APP_NOME == "PawMind"
    assert config.PET_PADRAO == "palacio"
    expected_ver = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert config.APP_VERSAO == expected_ver
    paths = Paths(root=DESKTOP_ROOT)
    listed = config.list_pets(paths)
    for pid in FURRY_FIVE:
        assert pid in listed
        assert pid in FURRY_RIGS
    for old in RETIRED_FIVE:
        assert old not in listed
        assert old not in BUILTIN_IDS


def test_organic_furry_art_pc_android_parity_and_transparency():
    pc_art = DESKTOP_ROOT / "assets" / "art"
    an_art = ANDROID_ROOT / "app" / "src" / "main" / "assets" / "art"
    for pid in FURRY_FIVE:
        f_pc = pc_art / f"{pid}-furry.png"
        f_an = an_art / f"{pid}-furry.png"
        assert f_pc.is_file()
        assert f_an.is_file()
        assert hashlib.sha256(f_pc.read_bytes()).hexdigest() == hashlib.sha256(f_an.read_bytes()).hexdigest()
        img = QImage(str(f_pc)).convertToFormat(QImage.Format_RGBA8888)
        assert not img.isNull()
        assert img.width() == 1024 and img.height() == 1024
        for cx, cy in ((0, 0), (1023, 0), (0, 1023), (1023, 1023)):
            assert img.pixelColor(cx, cy).alpha() == 0


def test_furry_rig_renders_all_18_emotions_lipsync_and_vector_fallback(tmp_path):
    QApplication.instance() or QApplication([])
    clear_cache()
    paths = Paths(root=DESKTOP_ROOT)
    for pid in FURRY_FIVE:
        art_id, _baked = resolve_art_id(pid, {})
        assert art_id == pid
        pm = load_pet_art(pid, QColor("#63e56f"), art_dir=paths.art)
        assert pm is not None and not pm.isNull()

    custom_id, _ = resolve_art_id("minha-raposa-custom", {})
    assert custom_id == ""

    for pid in FURRY_FIVE:
        rig = FURRY_RIGS[pid]
        assert rig["mask_y0"] < rig["mouth_y"] < rig["mask_y1"]
        assert rig["mask_rx_top"] >= rig["mouth_w"] * 0.85
        assert rig["muzzle_color"].startswith("#")
        p_def = config.load_pet(paths, pid)
        ap_p = aparencia_de(p_def.get("aparencia"))
        for emo, spk, ywn in (
            ("feliz", False, 0.0),
            ("empolgado", True, 0.0),
            ("observando", False, 0.8),
            ("bravo", False, 0.0),
            ("triste", False, 0.0),
            ("dormindo", False, 0.0),
            ("assustado", False, 0.0),
            ("travesso", False, 0.0),
            ("sarcastico", False, 0.0),
            ("drama_morto", False, 0.0),
        ):
            c_m = QImage(180, 180, QImage.Format_ARGB32)
            c_m.fill(Qt.transparent)
            pm_p = QPainter(c_m)
            pm_p.translate(90, 90)
            draw_face(
                pm_p,
                dict(EYE_SHAPES.get(emo, EYE_SHAPES["observando"])),
                (0.0, 0.0),
                1.0,
                emo,
                aparencia=ap_p,
                pet_id=pid,
                hd_art=True,
                art_dir=paths.art,
                speaking=spk,
                speech_phase=0.11,
                yawn=ywn,
            )
            pm_p.end()
            assert c_m.pixelColor(90, 90).alpha() > 0

    pet_def = config.load_pet(paths, "palacio")
    ap = aparencia_de(pet_def.get("aparencia"))
    for emo in list(config.EMOTIONS) + ["dormindo", "drama_morto"]:
        canvas = QImage(180, 180, QImage.Format_ARGB32)
        canvas.fill(Qt.transparent)
        p = QPainter(canvas)
        p.translate(90, 90)
        draw_face(
            p,
            dict(EYE_SHAPES.get(emo, EYE_SHAPES["observando"])),
            (0.3, -0.2),
            1.0,
            emo,
            aparencia=ap,
            pet_id="palacio",
            hd_art=True,
            art_dir=paths.art,
            speaking=(emo == "feliz"),
            speech_phase=0.15,
        )
        p.end()
        assert canvas.pixelColor(90, 90).alpha() > 0

    vec_canvas = QImage(180, 180, QImage.Format_ARGB32)
    vec_canvas.fill(Qt.transparent)
    pv = QPainter(vec_canvas)
    pv.translate(90, 90)
    draw_face(
        pv,
        dict(EYE_SHAPES["feliz"]),
        (0.0, 0.0),
        1.0,
        "feliz",
        aparencia=ap,
        pet_id="custom-fox",
        hd_art=False,
        speaking=True,
        speech_phase=0.2,
    )
    pv.end()
    assert vec_canvas.pixelColor(90, 90).alpha() > 0
    assert vec_canvas.pixelColor(5, 5).alpha() == 0

    sp_dir = tmp_path / "sprites"
    sp_dir.mkdir()
    idle_img = QImage(128, 128, QImage.Format_ARGB32)
    idle_img.fill(QColor("#22aa88"))
    idle_img.save(str(sp_dir / "idle.png"))
    talk_img = QImage(128, 128, QImage.Format_ARGB32)
    talk_img.fill(QColor("#ff5588"))
    talk_img.save(str(sp_dir / "talking.png"))
    pm_idle = load_sprite_pack_frame(sp_dir, emotion="observando", blink=1.0, speaking=False)
    pm_talk = load_sprite_pack_frame(sp_dir, emotion="observando", blink=1.0, speaking=True)
    assert pm_idle is not None and pm_talk is not None
    assert pm_idle.toImage().pixelColor(64, 64) != pm_talk.toImage().pixelColor(64, 64)


def test_reminders_crud_recurrence_snooze_and_ptbr_parser(tmp_path):
    store_path = tmp_path / "reminders.json"
    mgr = ReminderManager(store_path)
    base_ts = datetime(2026, 12, 10, 14, 0, 0).timestamp()

    r1 = mgr.add("Enviar relatório", base_ts + 600, recurrence="once", now_ts=base_ts)
    r2 = mgr.add("Beber água", base_ts + 300, recurrence="interval_min", interval_min=60, now_ts=base_ts)
    r3 = mgr.add("Daily", base_ts + 3600, recurrence="daily", now_ts=base_ts)
    assert mgr.active_count() == 3

    reloaded = ReminderManager(store_path)
    assert len(reloaded.upcoming()) == 3

    due_early = reloaded.pop_due(now_ts=base_ts + 120)
    assert due_early == []
    due_now = reloaded.pop_due(now_ts=base_ts + 310)
    assert [r.id for r in due_now] == [r2.id]
    assert reloaded.pop_due(now_ts=base_ts + 320) == []

    snoozed = reloaded.snooze(r1.id, minutes=15, now_ts=base_ts + 600)
    assert snoozed is not None and snoozed.snooze_count == 1
    assert snoozed.due_ts >= base_ts + 600 + 899

    done_once = reloaded.complete(r1.id, now_ts=base_ts + 700)
    assert done_once is not None and done_once.completed is True and done_once.enabled is False

    done_rec = reloaded.complete(r2.id, now_ts=base_ts + 310)
    assert done_rec is not None and done_rec.completed is False and done_rec.due_ts > base_ts + 3000

    done_daily = reloaded.complete(r3.id, now_ts=base_ts + 3700)
    assert done_daily is not None and done_daily.due_ts > base_ts + 80000

    assert reloaded.remove(r1.id) is True
    assert format_due_ptbr(base_ts + 3600, now_ts=base_ts).startswith("Hoje às")

    p1 = parse_reminder_command("me lembre às 19h30 de enviar relatório", now_ts=base_ts)
    assert p1 is not None and "Enviar relatório" in p1["title"]
    p2 = parse_reminder_command("me lembre daqui a 25 minutos de beber água", now_ts=base_ts)
    assert p2 is not None and abs(p2["due_ts"] - (base_ts + 25 * 60)) < 2
    p3 = parse_reminder_command("me lembre a cada 2 horas de alongar", now_ts=base_ts)
    assert p3 is not None and p3["recurrence"] == "interval_min" and p3["interval_min"] == 120
    p4 = parse_reminder_command("me lembre todo dia às 09:00 revisar agenda", now_ts=base_ts)
    assert p4 is not None and p4["recurrence"] == "daily"
    assert parse_reminder_command("olá tudo bem hoje?", now_ts=base_ts) is None


def test_assistant_director_mode_and_contextual_nudges(tmp_path):
    st_path = tmp_path / "assistant_state.json"
    asst = AssistantDirector(st_path)
    assert asst.enabled is True
    assert asst.should_suppress_mischief() is True
    asst.configure(save_nudge_min=10, break_nudge_min=20, hydrate_interval_min=15)

    reloaded = AssistantDirector(st_path)
    assert reloaded.save_nudge_min == 10 and reloaded.break_nudge_min == 20 and reloaded.hydrate_interval_min == 15

    t0 = time.monotonic()
    reloaded._last_tick_mono = t0
    reloaded._last_save_mono = t0 - 1200.0
    reloaded._last_break_mono = t0
    reloaded._last_hydrate_mono = t0
    reloaded.work_streak_s = 605.0
    nudge = reloaded.tick(t0 + 5.0, activity="PROGRAMMING", owner_name="Luke", pet_id="palacio")
    assert nudge is not None and nudge["kind"] == "save" and "Luke" in nudge["text"]

    reloaded.set_enabled(False)
    assert reloaded.should_suppress_mischief() is False
    assert reloaded.tick(t0 + 60.0, activity="PROGRAMMING", owner_name="Luke", pet_id="lupy") is None


def test_repo_clean_zero_memory_and_zero_secrets():
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "audit_clean_repo.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Auditoria falhou:\n{proc.stdout}\n{proc.stderr}"


def test_fullbody_articulated_rigs_pc_android_parity_and_kinematics():
    QApplication.instance() or QApplication([])
    clear_cache()
    pc_rig_root = DESKTOP_ROOT / "assets" / "art" / "rig"
    an_rig_root = ANDROID_ROOT / "app" / "src" / "main" / "assets" / "art" / "rig"
    base_parts = ("head", "torso", "larm", "rarm", "lleg", "rleg")
    for pid in FURRY_FIVE:
        expected_parts = base_parts + (("lwing", "rwing") if pid == "luke" else ())
        for part in expected_parts:
            fp_pc = pc_rig_root / pid / f"{part}.png"
            fp_an = an_rig_root / pid / f"{part}.png"
            assert fp_pc.is_file()
            assert fp_an.is_file()
            assert hashlib.sha256(fp_pc.read_bytes()).hexdigest() == hashlib.sha256(fp_an.read_bytes()).hexdigest()
        loaded = load_rig_parts(pid, art_dir=DESKTOP_ROOT / "assets" / "art")
        assert set(expected_parts).issubset(set(loaded.keys()))

    walk_p = compute_fullbody_pose(now=1.0, walk_vx=140.0, walk_phase=1.57, grounded=True)
    assert walk_p["lleg_dy"] < -3.0 and abs(walk_p["rleg_dy"]) < 0.5
    assert abs(walk_p["larm_rot"]) > 10.0

    wait_p = compute_fullbody_pose(now=1.0, waiting_user=True, grounded=True)
    assert wait_p["body_dy"] > 7.0
    assert wait_p["lleg_rot"] > 25.0 and wait_p["rleg_rot"] < -25.0

    wave_p = compute_fullbody_pose(now=1.0, anim="wave_hello", anim_prog=0.5, grounded=True)
    assert wave_p["rarm_rot"] < -55.0

    fly_p = compute_fullbody_pose(now=1.0, flying=True, grounded=False, walk_vx=120.0)
    assert fly_p["shadow_scale"] < 0.7

    sleep_p = compute_fullbody_pose(now=1.0, emotion="dormindo", grounded=True)
    assert sleep_p["body_dy"] > 10.0


def test_behavior_halts_when_waiting_for_user_and_sits_while_resting():
    body = Body(600.0, 980.0, 56.0, 67.0)
    body.grounded = True
    state = PetState()
    beh = Behavior(body, state, mischief=None)
    beh.target_x = 1200.0
    body.vx = 140.0
    bounds = (0.0, 0.0, 1920.0, 1032.0)
    prof = config.PROFILES["normal"]

    state.waiting_user = True
    beh.tick(0.05, 10.0, (700.0, 500.0), bounds, prof, platforms=())
    assert body.vx == 0.0
    assert beh.target_x is None
    assert state.sitting is True

    state.waiting_user = False
    beh.next_roam = 30.0
    beh.tick(0.05, 11.0, (700.0, 500.0), bounds, prof, platforms=())
    assert state.sitting is True
    assert beh.target_x is None

    beh.on_emotion("curioso", 12.0)
    assert beh.next_roam >= 29.0


def test_ambient_speech_governor_and_awaiting_user_detection(tmp_path):
    QApplication.instance() or QApplication([])
    paths = Paths(bundle_root=DESKTOP_ROOT, data_root=tmp_path)
    store = SettingsStore(paths)
    paw = PawMindApp(store, paths=paths)
    try:
        paw.voice_engine.enabled = False
        paw.sound.enabled = False
        paw.pet.show()
        now = time.monotonic()

        paw.keyboard_active = True
        assert paw._can_speak_ambient(now + 500.0) is False

        paw.keyboard_active = False
        paw.say("Oi direto!", duration=5.0, speak_voice=False, ambient=False)
        assert paw.speech_bubble.isVisible() is True
        assert paw._can_speak_ambient(now + 10.0) is False

        paw.say("Pergunta rápida?", duration=5.0, speak_voice=False, ambient=False)
        assert paw.is_awaiting_user_response(now + 1.0) is True
        assert paw._can_speak_ambient(now + 500.0) is False

        paw.speech_bubble.hide()
        assert paw.is_awaiting_user_response(now + 2.0) is False
        paw._last_ambient_speech_t = now - 400.0
        paw._last_any_speech_t = now - 60.0
        assert paw._can_speak_ambient(now) is True
    finally:
        paw.quit()
