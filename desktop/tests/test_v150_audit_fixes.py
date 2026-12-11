from __future__ import annotations

import json
import math
from pathlib import Path
from unittest.mock import patch

import pytest
from PySide6.QtCore import QObject
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

from pawmind.body.desenho_rosto import ACESSORIOS, aparencia_de, draw_face
from pawmind.core.ai_chat import PetChatSession
from pawmind.core.assistant_mode import AssistantDirector
from pawmind.core.browser_curiosity import BrowserCuriosityEngine
from pawmind.core.episodic import EpisodicMemory
from pawmind.core.homeostasis import Drives
from pawmind.core.motor import MotorTone
from pawmind.core.nervous_system import LIFBrain
from pawmind.core.reminders import ReminderManager
from pawmind.core.self_identity import AutonomousPreferenceEngine
from pawmind.core.self_module_forge import SafeModuleValidator, SelfModuleForge
from pawmind.core.unified_backup import FORMAT_V2, VERSION_V2, merge_unified_bundles
from pawmind.core.vector_memory import SemanticVectorMemory
from pawmind.plataforma.audio_router import VolumeGuard
from pawmind.plataforma.mic_listener import PetMicListener
from pawmind.plataforma.screen_vision import has_sensitive_visible_window
from pawmind.plataforma.secret_store import protect_ai_config, unprotect_ai_config
from pawmind.services.focus_timer import FocusTimerService
from pawmind.services.music_player import PetMusicPlayer


def _ensure_qapp():
    return QApplication.instance() or QApplication([])


def test_volume_guard_whisper_never_raises_quiet_or_muted_and_guards_nan():
    vg = VolumeGuard(max_shout_cap=0.85)
    assert vg.compute_target_volume(0.0, "whisper") == 0.0
    assert vg.compute_target_volume(0.04, "whisper") <= 0.04
    assert vg.compute_target_volume(0.08, "whisper") <= 0.08
    assert vg.compute_target_volume(0.60, "whisper") < 0.60
    shout_nan = vg.compute_target_volume(float("nan"), "shout")
    assert math.isfinite(shout_nan) and 0.0 <= shout_nan <= 0.25
    assert vg.compute_target_volume(float("inf"), "normal") == 0.0


def test_self_module_forge_sandbox_hardening_and_unique_slugs(tmp_path: Path):
    bad_samples = [
        "def __del__(api):\n    return None\ndef react(api):\n    return None\n",
        "def react(api):\n    x = 1 << 999999\n    return None\n",
        "def react(api):\n    s = 'a'\n    s *= 999999\n    return None\n",
        "def react(api):\n    n = 10\n    y = 2 ** n\n    return None\n",
        "def react(api):\n    for i in range(3):\n        for j in range(3):\n            for k in range(3):\n                pass\n    return None\n",
    ]
    for src in bad_samples:
        ok, _errs = SafeModuleValidator.validate(src)
        assert not ok, f"Expected sandbox rejection for: {src}"

    forge = SelfModuleForge(tmp_path / "mods", index_path=tmp_path / "index.json")
    poison = (
        "import math\n"
        "def react(api):\n"
        "    math.sin = None\n"
        "    return None\n"
    )
    ok_p, _ = SafeModuleValidator.validate(poison)
    if ok_p:
        res_p = forge.register_module("poison_test", poison, title="Poison")
        if res_p.get("ok"):
            import math as real_math
            assert callable(real_math.sin)

    r1 = forge.forge_offline_combinatorial(goal_hint="musica")
    r2 = forge.forge_offline_combinatorial(goal_hint="musica")
    assert r1.get("ok") and r2.get("ok")
    assert r1["slug"] != r2["slug"]


def test_unified_backup_merges_self_identity_and_meme_state():
    base_nervous = json.dumps({"version": 7, "seed": 7})
    base_drives = json.dumps({"energy": 0.8})
    local_bundle = {
        "format": FORMAT_V2,
        "version": VERSION_V2,
        "origin": "pc",
        "exported_at": 1000,
        "scope": "full",
        "pet_id": "palacio",
        "brain_files": {
            "nervous.json": base_nervous,
            "drives.json": base_drives,
            "self_identity.json": json.dumps({
                "affinities": {"topics": {"musica": 0.4, "cafe": 0.6}},
                "opinions_log": [{"domain": "topics", "item": "musica", "reason": "curti"}],
                "exposure_count": 2,
            }),
            "meme_state.json": json.dumps({
                "total_sent": 4,
                "likes": 3,
                "dislikes": 1,
                "template_scores": {"classic_meme": 0.2},
                "custom_memes": [{"id": "m1", "top": "A"}],
            }),
        },
        "appearance": {},
        "progression": {},
        "care": {},
        "routine": {},
        "custom_pets": {},
    }
    remote_bundle = {
        "format": FORMAT_V2,
        "version": VERSION_V2,
        "origin": "android",
        "exported_at": 2000,
        "scope": "full",
        "pet_id": "palacio",
        "brain_files": {
            "nervous.json": base_nervous,
            "drives.json": base_drives,
            "self_identity.json": json.dumps({
                "affinities": {"topics": {"musica": 0.8, "jogos": -0.5}},
                "opinions_log": [{"domain": "topics", "item": "jogos", "reason": "nah"}],
                "exposure_count": 5,
            }),
            "meme_state.json": json.dumps({
                "total_sent": 9,
                "likes": 6,
                "dislikes": 2,
                "template_scores": {"classic_meme": 0.8, "news_flash": 0.5},
                "custom_memes": [{"id": "m2", "top": "B"}],
            }),
        },
        "appearance": {},
        "progression": {},
        "care": {},
        "routine": {},
        "custom_pets": {},
    }
    merged = merge_unified_bundles(local_bundle, remote_bundle)
    merged_id = json.loads(merged["brain_files"]["self_identity.json"])
    assert abs(merged_id["affinities"]["topics"]["musica"] - 0.64) < 1e-4
    assert merged_id["affinities"]["topics"]["cafe"] == 0.6
    assert merged_id["affinities"]["topics"]["jogos"] == -0.5
    assert merged_id["exposure_count"] == 5
    assert len(merged_id["opinions_log"]) == 2

    merged_mm = json.loads(merged["brain_files"]["meme_state.json"])
    assert merged_mm["total_sent"] == 9
    assert merged_mm["likes"] == 6
    assert merged_mm["dislikes"] == 2
    assert abs(merged_mm["template_scores"]["classic_meme"] - 0.56) < 1e-4
    assert len(merged_mm["custom_memes"]) == 2


def test_episodic_clamps_reward_and_survives_corrupt_entries(tmp_path: Path):
    ep_file = tmp_path / "episodes.jsonl"
    prefs_file = tmp_path / "prefs.json"
    mem = EpisodicMemory(ep_file, prefs_file)
    mem.recent.append({"id": 42, "contexto": "ctx", "acao": "act", "valencia": -0.9, "resultado": "old"})
    mem.table["ctx"] = {"act": [1.0, 0.9]}
    mem.totals["act"] = [1.0, 0.9]
    mem._revisar(42, "revisado", 0.9)
    assert -1.0 <= mem.table["ctx"]["act"][1] <= 1.0
    assert -1.0 <= mem.totals["act"][1] <= 1.0

    prefs_file.write_text(
        json.dumps({
            "tabela": {"ctx": {"good": [3, 0.5], "bad": "corrupt", "high": [1, 50.0]}},
            "geral": {"good": [3, 0.5], "bad": "corrupt", "high": [1, 50.0]},
        }),
        encoding="utf-8",
    )
    mem2 = EpisodicMemory(ep_file, prefs_file)
    mem2.load()
    assert "good" in mem2.table["ctx"]
    assert "bad" not in mem2.table["ctx"]
    assert mem2.table["ctx"]["high"][1] <= 1.0


def test_browser_curiosity_reads_self_identity_favorites(tmp_path: Path):
    si = AutonomousPreferenceEngine(tmp_path / "self_identity.json", pet_id="palacio", seed=7)
    si.reinforce_experience("topics", "astronomia espacial", valence=0.9)
    eng = BrowserCuriosityEngine()
    q = eng.pick_curiosity("palacio", self_identity=si)
    assert isinstance(q, dict) and q.get("query") and q.get("url")


def test_assistant_mode_cumulative_idle_and_daily_reset(tmp_path: Path):
    ad = AssistantDirector(tmp_path / "assistant.json")
    ad.enabled = True
    ad.break_nudge_min = 20
    ad.save_nudge_min = 180
    ad.hydrate_interval_min = 240
    ad.nudges_today = 5
    ad.nudges_date = "2020-01-01"
    ad._last_tick_mono = 1000.0
    ad._last_break_mono = 0.0
    ad._last_save_mono = 1000.0
    ad._last_hydrate_mono = 1000.0
    ad.work_streak_s = 25 * 60.0
    nudge = ad.tick(1260.0, activity="WORK", owner_name="Teste", pet_id="palacio")
    assert ad.nudges_date != "2020-01-01"
    assert ad.nudges_today <= 1
    assert nudge is not None and nudge["kind"] == "break"

    ad.tick(1280.0, activity="IDLE")
    ad.tick(1310.0, activity="IDLE")
    assert ad._idle_sec >= 50.0


def test_reminders_and_vector_memory_and_motor_and_drives_guards(tmp_path: Path):
    rm = ReminderManager(tmp_path / "reminders.json")
    with pytest.raises(ValueError):
        rm.add("Teste extremo", float("nan"))
    with pytest.raises(ValueError):
        rm.add("Teste infinito", float("inf"))

    vm = SemanticVectorMemory(tmp_path / "rag.db")
    try:
        vec16_a = [1.0] + [0.0] * 15
        vec16_b = [0.0, 1.0] + [0.0] * 14
        vm.remember("gosto muito de astronomia e estrelas", kind="chat", model_name="hash128")
        vm.remember(
            "outra memoria em outro modelo",
            kind="chat",
            embed_fn=lambda _t: vec16_a,
            model_name="nomic-embed",
        )
        hits = vm.search("astronomia", top_k=3, model_name="hash128")
        assert len(hits) >= 1
        assert all(h["score"] <= 1.0 for h in hits)
        lex_hits = vm.search(
            "outro modelo",
            top_k=3,
            embed_fn=lambda _t: vec16_b,
            model_name="unmatched-model",
        )
        nomic_hits = [h for h in lex_hits if h["model"] == "nomic-embed"]
        assert nomic_hits and all(h["score"] <= 0.45 + 1e-6 for h in nomic_hits)
    finally:
        vm.close()

    mt = MotorTone()
    mt.update({"MOVIMENTO": float("nan")}, float("nan"))
    assert math.isfinite(mt.drive()) and math.isfinite(mt.speed())

    drv_path = tmp_path / "drives.json"
    drv_path.write_text(json.dumps({"energy": 0.5, "stimulation": -5.0, "contact": 99.0, "saved_at": 1.0}), encoding="utf-8")
    drv = Drives()
    drv.load(drv_path, {"sleep_recover": 0.0, "stim_decay": 0.0, "contact_span": 0.0})
    assert 0.0 <= drv.energy <= 1.0
    assert 0.0 <= drv.stimulation <= 1.0
    assert 0.0 <= drv.contact <= 1.0


def test_screen_vision_fail_closed_and_secret_store_ollama_key():
    with patch("pawmind.plataforma.screen_vision.sys.platform", "win32"):
        with patch("pawmind.plataforma.screen_vision.get_foreground_window_info", return_value=("notepad.exe", "Notas")):
            with patch("pawmind.plataforma.screen_vision.janelas_com_titulo", side_effect=RuntimeError("boom")):
                sensitive, reason = has_sensitive_visible_window()
                assert sensitive is True
                assert reason == "window_check_error"

    cfg = {"mode": "ollama", "gemini_api_key": "gk-secret", "ollama_api_key": "ok-secret-token"}
    prot = protect_ai_config(cfg)
    unprot = unprotect_ai_config(prot)
    assert unprot["ollama_api_key"] == "ok-secret-token"
    assert unprot["gemini_api_key"] == "gk-secret"


def test_ai_chat_nan_state_and_gemini_25_thinking_config():
    sess = PetChatSession({"mode": "off"})
    res = sess.send("palacio", "Palacio", "oi", state={"energy": float("nan"), "hunger": float("inf")})
    assert res["provider"] == "offline" and res["reply"]

    captured = {}

    class _Resp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps({
                "candidates": [{
                    "content": {
                        "parts": [
                            {"text": "internal thought", "thought": True},
                            {"text": "Oi humano!"},
                        ]
                    }
                }]
            }).encode("utf-8")

    def _fake_urlopen(req, timeout=20):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _Resp()

    sess_g = PetChatSession({"mode": "gemini", "gemini_api_key": "fake-key", "gemini_model": "gemini-2.5-flash"})
    with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        reply = sess_g._call_gemini("system", "oi")
    assert reply == "Oi humano!"
    assert captured["body"]["generationConfig"]["thinkingConfig"]["thinkingBudget"] == 0


def test_music_player_validates_extension_and_focus_timer_pause_resume(tmp_path: Path):
    _ensure_qapp()
    mp = PetMusicPlayer()
    bad_file = tmp_path / "not_audio.exe"
    bad_file.write_bytes(b"MZ")
    res = mp.play_local_file(str(bad_file))
    assert res["ok"] is False

    class _DummyApp(QObject):
        def record_plus_event(self, *a, **k):
            return {}
        class sound:
            @staticmethod
            def play(*a, **k):
                pass
        class pet:
            @staticmethod
            def emit_particles(*a, **k):
                pass

    dummy = _DummyApp()
    ft = FocusTimerService(dummy)
    try:
        assert ft.toggle(10) is True
        assert ft.running is True
        ft.remaining = 123
        assert ft.toggle(10) is False
        assert ft.running is False and ft.remaining == 123
        assert ft.toggle(10) is True
        assert ft.running is True and ft.remaining == 123
        ft.reset()
        assert ft.running is False and ft.remaining == 0
    finally:
        ft.stop()


def test_mic_listener_pcm_remainder_and_lif_neurogenesis_persistence(tmp_path: Path):
    ml = PetMicListener()
    ml._pcm_remainder = bytearray(b"\x01")
    ml.stop()
    assert ml.enabled is False

    b1 = LIFBrain(seed=7, scale_profile="android_low")
    b1.set_recording(True)
    assert b1.recording is True
    b1.set_recording(False)
    assert b1.recording is False
    b1.neurogenesis_factor = 0.87
    p = tmp_path / "nervous.json"
    b1.save(p)
    b2 = LIFBrain(seed=7, scale_profile="android_low")
    b2.load(p)
    assert abs(b2.neurogenesis_factor - 0.87) < 1e-4


def test_all_30_accessories_render_cleanly_on_furry_avatar():
    _ensure_qapp()
    img = QImage(220, 260, QImage.Format_ARGB32)
    shape = {"w": 30, "h": 40, "r": 0.14, "top": 0, "bot": 0, "tilt": 0}
    for acc in ACESSORIOS:
        img.fill(QColor(0, 0, 0, 0))
        ap = aparencia_de({"acessorios": {acc: "#ff55aa"}})
        p = QPainter(img)
        p.translate(110.0, 145.0)
        draw_face(
            p,
            shape,
            emotion="feliz",
            aparencia=ap,
            pet_id="palacio",
            hd_art=True,
        )
        p.end()
        non_empty = False
        for y in range(20, 240, 15):
            for x in range(20, 200, 15):
                if img.pixelColor(x, y).alpha() > 0:
                    non_empty = True
                    break
            if non_empty:
                break
        assert non_empty, f"Blank render for accessory {acc}"
