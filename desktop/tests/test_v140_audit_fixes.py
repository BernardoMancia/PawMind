import json
import threading
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from pawmind.app import PawMindApp
from pawmind.core.audio_sense import AudioAnalyzer
from pawmind.core.character_play import pick_character_play
from pawmind.core.cognitive_brain import CognitiveBrain
from pawmind.core.interactive_cards import generate_interactive_card
from pawmind.core.media_classifier import classify_media
from pawmind.core.reminders import ReminderManager, _next_occurrence
from pawmind.core.self_module_forge import PetSandboxAPI, SafeModuleValidator, SelfModuleForge
from pawmind.core.shop import SHOP_REMOVED, PetShopState
from pawmind.core.unified_backup import (
    apply_brain_files_atomic,
    export_bundle,
    merge_unified_bundles,
    validate_bundle,
)
from pawmind.core.vision_context import is_sensitive_window
from pawmind.paths import Paths
from pawmind.plataforma.audio_router import VolumeGuard
from pawmind.settings_store import SettingsStore


def _qapp():
    return QApplication.instance() or QApplication([])


def _make_app(tmp_path: Path):
    _qapp()
    root = Path(__file__).resolve().parents[1]
    paths = Paths(bundle_root=root, data_root=tmp_path)
    store = SettingsStore(paths)
    store.perms["ativo"] = True
    store.perms["pet"] = "palacio"
    store.perms["modo_teste"] = True
    store.perms["iniciar_windows"] = False
    store.perms["lockscreen_auto"] = False
    store.perms["ouvir_audio"] = False
    store.perms["identificar_midia"] = False
    store.perms["visao_tela_local"] = False
    store.perms["noticias_ptbr"] = False
    store.perms["clima_tempo_real"] = False
    store.perms["cotacoes_mercado"] = False
    return PawMindApp(store, paths=paths)


def test_self_module_forge_sandbox_hardening(tmp_path: Path):
    escape_class = (
        "class LearnedModule:\n"
        "    def on_tick(self, api):\n"
        "        x = ().__class__.__base__\n"
    )
    ok, _ = SafeModuleValidator.validate(escape_class)
    assert ok is False

    escape_yield = (
        "class LearnedModule:\n"
        "    def on_tick(self, api):\n"
        "        yield 1\n"
    )
    ok, _ = SafeModuleValidator.validate(escape_yield)
    assert ok is False

    escape_pow = (
        "class LearnedModule:\n"
        "    def on_tick(self, api):\n"
        "        return 2 ** 99999\n"
    )
    ok, _ = SafeModuleValidator.validate(escape_pow)
    assert ok is False

    escape_format = (
        "class LearnedModule:\n"
        "    def on_tick(self, api):\n"
        "        return '{0.__class__}'.format(1)\n"
    )
    ok, _ = SafeModuleValidator.validate(escape_format)
    assert ok is False

    forge = SelfModuleForge(tmp_path / "mods", index_path=tmp_path / "idx.json")
    assert forge.read_module_source("../../etc/passwd") == ""
    assert forge.toggle_module("../evil", True) is False
    assert forge.delete_module("../evil") is False

    safe_code = (
        "class LearnedModule:\n"
        "    def on_tick(self, api):\n"
        "        api.set_state('k', int(api.get_state('k', 0)) + 1)\n"
        "        api.propose_speech('Tudo seguro!', 'feliz', 'normal')\n"
    )
    res = forge.forge_from_code(
        slug="safe_mod",
        title="Mod Seguro",
        description="Teste",
        code=safe_code,
        origin="test",
    )
    assert res["ok"] is True
    props = forge.tick_active_modules(lambda st: PetSandboxAPI(state_store=st, emotion="feliz"))
    assert any(p.get("action") == "speak_free" for p in props)


def test_unified_backup_v2_aliases_v7_merge_and_preserve_subdirs(tmp_path: Path):
    mem_a = tmp_path / "pet_a"
    mem_b = tmp_path / "pet_b"
    mem_c = tmp_path / "pet_c"
    for d in (mem_a, mem_b, mem_c):
        d.mkdir()

    (mem_a / "nervous.json").write_text(json.dumps({"version": 1, "seed": 7}), encoding="utf-8")
    (mem_a / "drives.json").write_text(json.dumps({"energy": 0.9, "stimulation": 0.5, "contact": 0.2}), encoding="utf-8")
    cog_a = CognitiveBrain(mem_a / "cognitive_v3.json", pet_id="palacio")
    cog_a.skill_tree.gain("companheiro_dev", 140)
    cog_a.autobiography.record("Marco A", "Primeiro dia", emotion="feliz", tag="marco")
    cog_a.homeostasis_plasticity.step_growth(experience_points=300, consolidations=2, modules_active=1)
    cog_a.dream_engine.generate_dream(owner_name="Luke", concepts=["python", "musica"])
    cog_a.attention_profile["14"] = {"pos": 5.0, "neg": 1.0}
    cog_a.anim_affinity["wave_hello"] = {"n": 4.0, "mean": 0.8}
    cog_a.save()

    (mem_b / "nervous.json").write_text(json.dumps({"version": 1, "seed": 7}), encoding="utf-8")
    (mem_b / "drives.json").write_text(json.dumps({"energy": 0.7, "stimulation": 0.6, "contact": 0.3}), encoding="utf-8")
    cog_b = CognitiveBrain(mem_b / "cognitive_v3.json", pet_id="palacio")
    cog_b.skill_tree.gain("critico_musical", 180)
    cog_b.autobiography.record("Marco B", "Segundo dia", emotion="curioso", tag="marco")
    cog_b.attention_profile["14"] = {"pos": 2.0, "neg": 3.0}
    cog_b.anim_affinity["wave_hello"] = {"n": 8.0, "mean": 0.9}
    cog_b.save()

    bundle_a = export_bundle("palacio", mem_a, origin="pc")
    bundle_b = export_bundle("palacio", mem_b, origin="android")
    bundle_b["format"] = "pawmind"
    assert validate_bundle(bundle_a)["pet_id"] == "palacio"
    assert validate_bundle(bundle_b)["pet_id"] == "palacio"

    merged = merge_unified_bundles(bundle_a, bundle_b)
    merged_cog = json.loads(merged["brain_files"]["cognitive_v3.json"])
    assert merged_cog["skill_tree"]["xp"]["companheiro_dev"] >= 140
    assert merged_cog["skill_tree"]["xp"]["critico_musical"] >= 180
    titles = {m["title"] for m in merged_cog["autobiography"]}
    assert "Marco A" in titles and "Marco B" in titles
    assert merged_cog["attention_profile"]["14"]["pos"] == 5.0
    assert merged_cog["attention_profile"]["14"]["neg"] == 3.0
    assert merged_cog["anim_affinity"]["wave_hello"]["n"] == 8.0

    (mem_c / "memes").mkdir()
    (mem_c / "memes" / "keep.txt").write_text("ok", encoding="utf-8")
    (mem_c / "self_modules").mkdir()
    (mem_c / "self_modules" / "m1.py").write_text("x = 1", encoding="utf-8")
    apply_brain_files_atomic(mem_c, merged["brain_files"], merge=False)
    assert (mem_c / "memes" / "keep.txt").is_file()
    assert (mem_c / "self_modules" / "m1.py").is_file()
    assert (mem_c / "cognitive_v3.json").is_file()


def test_volume_guard_serialization_and_failed_set_recovery():
    state = {"vol": 0.50, "calls": [], "inside": 0, "max_inside": 0}

    def get_v(_dev):
        return state["vol"]

    def set_v(val, _dev):
        state["calls"].append(round(val, 4))
        state["vol"] = val
        return True

    vg = VolumeGuard(get_vol_fn=get_v, set_vol_fn=set_v, max_hold_s=5.0)
    errors = []

    def worker(mode):
        try:
            with vg.guarded(mode, wasapi_device_id="d1", allow_volume_shift=True):
                state["inside"] += 1
                state["max_inside"] = max(state["max_inside"], state["inside"])
                time.sleep(0.04)
                state["inside"] -= 1
        except Exception as exc:
            errors.append(exc)

    t1 = threading.Thread(target=worker, args=("whisper",))
    t2 = threading.Thread(target=worker, args=("shout",))
    t1.start()
    t2.start()
    t1.join(timeout=3.0)
    t2.join(timeout=3.0)
    assert not errors
    assert state["max_inside"] == 1
    assert abs(state["vol"] - 0.50) < 1e-4

    vg_fail = VolumeGuard(get_vol_fn=lambda _d: 0.60, set_vol_fn=lambda _v, _d: False, max_hold_s=5.0)
    with vg_fail.guarded("shout", wasapi_device_id="d1", allow_volume_shift=True) as rec:
        assert rec["changed"] is False
    assert vg_fail._saved is None


def test_media_classifier_and_vision_context_precision():
    for non_music in ("localhost:3000 - Painel Dev", "Eu gosto de Python", "Novo post no blog"):
        res = classify_media(
            [{"process": "chrome.exe", "titles": [non_music], "peak": 0.4}],
            {"status": "playing", "title": non_music, "artist": "", "app_id": "chrome.exe"},
        )
        assert res["kind"] != "music"

    vlc_vid = classify_media(
        [{"process": "vlc.exe", "titles": ["filme_ferias.mp4 - VLC media player"], "peak": 0.5}],
        None,
    )
    assert vlc_vid["kind"] == "video"

    vlc_aud = classify_media(
        [{"process": "vlc.exe", "titles": ["synthwave_track.mp3 - VLC media player"], "peak": 0.5}],
        None,
    )
    assert vlc_aud["kind"] == "music"

    nf = classify_media(
        [{"process": "msedge.exe", "titles": ["Stranger Things - Netflix"], "peak": 0.5}],
        {"status": "playing", "title": "Stranger Things", "artist": "Netflix", "app_id": "msedge.exe"},
    )
    assert nf["kind"] == "video"

    assert is_sensitive_window("spotify.exe", "Sleep Token - Alkaline") is False
    assert is_sensitive_window("chrome.exe", "Pennywise Live Concert") is False
    assert is_sensitive_window("chrome.exe", "Otherwise - Soldiers") is False
    assert is_sensitive_window("chrome.exe", "OAuth access_token debug") is True
    assert is_sensitive_window("chrome.exe", "Transfer - wise.com") is True
    assert is_sensitive_window("chrome.exe", "Internet Banking - Nubank") is True


def test_interactive_cards_character_play_reminders_and_audio_analyzer(tmp_path: Path):
    play = pick_character_play("palacio", owner_name="Lucas")
    assert "{name_tag}" not in play["question"]
    assert play["options"]

    cog = CognitiveBrain(tmp_path / "cog.json", pet_id="luke")
    card = generate_interactive_card(owner_name="Lucas", pet_id="luke", cognitive=cog)
    assert card and card.get("options")

    old_due = time.time() - (400 * 86400)
    t0 = time.perf_counter()
    nxt_d = _next_occurrence(old_due, "daily", 0, time.time())
    nxt_w = _next_occurrence(old_due, "weekdays", 0, time.time())
    nxt_i = _next_occurrence(old_due, "interval_min", 15, time.time())
    assert (time.perf_counter() - t0) < 0.05
    assert nxt_d > time.time()
    assert nxt_w > time.time()
    assert nxt_i > time.time()

    mgr = ReminderManager(tmp_path / "rem.json")
    now = time.time()
    mgr.add("Teste único", now - 5.0, recurrence="once")
    due1 = mgr.pop_due(now_ts=now)
    due2 = mgr.pop_due(now_ts=now + 1.0)
    assert len(due1) == 1
    assert len(due2) == 0

    az = AudioAnalyzer()
    az.set_enabled_ids([])
    assert az.enabled_ids == set()
    res_empty = az.update([{"id": "dev1", "name": "Speaker", "peak": 0.9}], dt=0.1, now=1.0)
    assert res_empty["level"] == 0.0
    az.set_enabled_ids(None)
    assert az.enabled_ids is None
    res_all = az.update([{"id": "dev1", "name": "Speaker", "peak": 0.9}], dt=0.1, now=2.0)
    assert res_all["level"] > 0.0


def test_shop_extras_toggle_and_app_v140_desktop_fixes(tmp_path: Path):
    assert SHOP_REMOVED is True
    shop = PetShopState(tmp_path / "shop.json")
    assert shop.has_item("guarda_chuva") is True
    shop.set_extra_enabled("guarda_chuva", False)
    assert shop.has_item("guarda_chuva") is False
    shop.save()
    shop2 = PetShopState(tmp_path / "shop.json")
    assert shop2.has_item("guarda_chuva") is False

    app = _make_app(tmp_path)
    try:
        app.execute_trick_action("note")
        app.apply_notebook_theme("aurora")
        assert app.mesa.caderno.theme_id == "aurora"

        app._audio_state = {"level": 0.55, "groove": 0.30}
        assert app.is_external_audio_playing() is True
        app._audio_state = {"level": 0.0, "groove": 0.0}
        app.media_tracker.current = {"kind": "music", "title": "Test"}
        assert app.is_external_audio_playing() is True
        app.media_tracker.current = {"kind": "none"}
        assert app.is_external_audio_playing() is False

        from pawmind.mind.hide_ctl import HideBehindController
        win_rect = (100, 100, 600, 500)
        hc = HideBehindController(
            get_window_fn=lambda _ex, _inf=None: {"hwnd": 999, "rect": win_rect, "process": "notepad.exe"},
            valid_window_fn=lambda _hw, _inf=None: win_rect,
            behind_fn=lambda _p, _t: True,
            topmost_fn=lambda _p: True,
        )
        t_now = time.monotonic()
        entered = hc.enter_hide(t_now, 123, app.pet.body, (0, 0, 1920, 1080), set(), manual=True, duration=8.0)
        assert entered is not None and hc.hidden is True and hc.manual is True
        hc.tick(
            t_now + 0.5,
            123,
            app.pet.body,
            (0.0, 0.0),
            (0, 0, 1920, 1080),
            set(),
            emotion="feliz",
            protest_stage=0,
            ninja_active=False,
            hide_motor_hz=0.0,
            allow_hide=False,
            asleep=False,
            blocked=False,
        )
        assert hc.hidden is True

        app.screen_svc.rescue_entities(invalidate=True)

        app.plus_prefs["meme_gallery_folder"] = str(tmp_path)
        app.plus_prefs["meme_folder"] = str(tmp_path)
        app.plus_prefs["cuda_extreme_enabled"] = False
        app.plus_prefs["cuda_enabled"] = False
        rep = app.emotion_debug_report()
        assert "brain_scale" in rep
    finally:
        app.quit()
