import math
import os
import random
import threading
import time
import webbrowser
from datetime import datetime

import shiboken6
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QSystemTrayIcon

from . import config
from . import log as log_module
from . import migracao
from .ajustes import (
    ATIVIDADE_MINIMA_VOO as REFLEX_MIN_HZ,
    BATIDA_FORTE as HARD_IMPACT,
    BATIDA_TONTA as DIZZY_IMPACT,
    DURACAO_TONTURA as DIZZY_SECONDS,
    INTERVALO_BATIDA as IMPACT_COOLDOWN,
    LIMIAR_CANTO_HZ,
    PUNICAO_DISPENSA as DISMISS_PENALTY,
    RECOMPENSA_CARINHO as CARESS_REWARD,
    SILENCIO_MOUSE as MOUSE_QUIET,
)
from .body.behavior import Behavior
from .body.bolinha import Ball, load_sprite
from .body.brincadeira import Play
from .body.cursor_play import CursorPlayController
from .body.desenho_rosto import aparencia_de, aparencia_para_dict
from .body.pet import PetWindow, cursor_pos
from .body.pet_art import load_rig_parts
from .body.pet_state import PetState
from .body.toy import ToyTracker, bounce_off, push_from_cursor
from .controle.interacao import InteracaoMixin
from .controle.sessao import SessaoMixin
from .core.assistant_mode import AssistantDirector
from .core.audio_sense import AudioAnalyzer
from .core.autonomy import AutonomyEngine, normalize_autonomy_level
from .core.browser_curiosity import BrowserCuriosityEngine, is_game_running
from .core.care_state import CareState
from .core.character_play import build_image_play_card
from .core.cognitive_brain import CognitiveBrain
from .core.comedy_engine import absurd_advice, horoscope, smart_commentary, spin_chaos_wheel, tell_joke
from .core.conditioning import Conditioning
from .core.cuda_brain_backend import CUDABrainBackend
from .core.emotion import PRIORITY, EmotionState
from .core.emotion_debug import build_emotion_debug_report
from .core.episodic import EpisodicMemory
from .core.expression_planner import normalize_initiative_mode
from .core.homeostasis import Drives
from .core.interactive_cards import build_custom_poll, generate_interactive_card, resolve_card_choice
from .core.inventory import PetInventory
from .core.jetpack import DEFAULT_MOBILITY_MODE, JetpackFlight, normalize_mobility_mode
from .core.media_classifier import MediaTracker
from .core.meme_engine import MemeEngine
from .core.minigames import JokenpoModel, QuizReflexModel
from .core.nervous_system import LIFBrain
from .core.physics import wrap_angle
from .core.progression import ProgressionState
from .core.protesto import Protesto
from .core.reminders import ReminderManager, format_due_ptbr, parse_reminder_command
from .core.screens import screen_for_point, screen_index_for_point
from .core.self_identity import AutonomousPreferenceEngine
from .core.self_module_forge import PetSandboxAPI, SelfModuleForge
from .core.shop import PetShopState
from .core.unified_backup import recover_interrupted_atomic_apply
from .core.vector_memory import SemanticVectorMemory
from .log import log
from .mind.castigo_ctl import CastigoController
from .mind.duo_ctl import DuoController
from .mind.festa import FestaController
from .mind.hide_ctl import HideBehindController
from .mind.inventory_ctl import InventoryController
from .mind.mesa import MesaController, pull
from .mind.mischief_ctl import MischiefController
from .mind.protest_ctl import ProtestController
from .mind.revolucao import RevolucaoController
from .mind.sleep import SleepController
from .paths import Paths
from .plataforma.audio_outputs import SystemAudioListener
from .plataforma.cuda_driver import NativeCUDACortex
from .plataforma.lockscreen_win import apply_windows_lockscreen_wallpaper, render_lockscreen_image
from .plataforma.media_context import MediaContextListener
from .plataforma.mic_listener import PetMicListener
from .plataforma.monitors import active_screen_rects, physical_to_logical_rect, screen_infos
from .plataforma import processos_ativos_nomes
from .plataforma.user_identity import detect_pc_user_name
from .plataforma.zorder import ensure_always_on_top, get_foreground_hwnd
from .sense import senses
from .sense.timeline import TimelineRecorder
from .services import (
    FocusTimerService,
    HybridCortexService,
    LocalSpeechRecognitionService,
    MediaVisionService,
    NeuralWorker,
    PersistenceService,
    PetComputerService,
    PetMusicPlayer,
    PetVoiceEngine,
    ScreenService,
    VRAMOrchestrator,
    WindowRegistryService,
)
from .services.speech_recognition_svc import matches_wake_word
from .store import read_json, write_json
from .ui.emotion_debug_dialog import EmotionDebugDialog
from .ui.float_manager import FloatManager
from .ui.pet_os_dialog import PawOSDialog
from .ui.plus_hub import PlusHubDialog
from .ui.ui import PanicHotkey, Tray
from .world.arcade_brick import BrickGameWindow
from .world.arcade_bughunt import BugHuntWindow
from .world.arcade_slingshot import SlingshotGameWindow
from .world.interactive_card import PetInteractiveCard
from .world.meme_card import PetMemeCard
from .world.mischief import MischiefEngine
from .world.sound_engine import SoundEngine
from .world.speech_bubble import PetSpeechBubble
from .world.standby_screen import StandbyScreenWindow
from .world.toys_pack import create_single_toy_widget

MAX_DT = 2.0

SAVE_EVERY_MS = 30_000
EVOLVE_EVERY_MS = 600_000


class PawMindApp(SessaoMixin, InteracaoMixin, QObject):
    bubble_ready = Signal(str, str, float, bool)
    vision_note_ready = Signal(str, str)
    free_intent_ready = Signal(dict)
    mic_text_ready = Signal(str)
    module_forged_ready = Signal(dict)
    _tts_speaking_sig = Signal(bool)
    _music_playing_sig = Signal(bool)
    def __init__(self, store, paths=None):
        super().__init__()
        self._timers = []
        self.persistence = PersistenceService(self)
        self.screen_svc = ScreenService(
            self,
            active_rects_fn=lambda multi: active_screen_rects(multi),
            infos_fn=lambda: screen_infos(),
        )
        self.window_reg = WindowRegistryService(self, senses)
        self.media_vision = MediaVisionService(self)
        self.focus_timer = FocusTimerService(self)
        self._io_executor = self.persistence.executor
        self.store = store
        self.perms = store.perms
        self.paths = paths or Paths()
        log_module.setup(self.paths.log)
        self.central_bridge = None
        try:
            from .services.central_bridge import maybe_create_central_bridge
            self.central_bridge = maybe_create_central_bridge(
                bundle_root=getattr(self.paths, "_bundle", None),
                data_root=getattr(self.paths, "data_root", None) or getattr(self.paths, "_data", None),
            )
            if self.central_bridge is not None:
                log_module.set_sink(self.central_bridge.record_log)
        except Exception:
            self.central_bridge = None
        recover_interrupted_atomic_apply(self.paths.memoria_dos_pets)
        self.prof = config.profile(self.perms)
        self.debugging = lambda: self.perms["modo_teste"]

        pet_id = config.escolher_pet(self.paths, self.perms["pet"])
        migracao_feita = migracao.migrar(self.paths, pet_id)
        if migracao_feita.pet_ok(pet_id):
            self.pet_paths = self.paths.pet(pet_id)
            self.aviso_migracao = None
        else:
            self.pet_paths = self.paths.pet_legado(pet_id)
            self.aviso_migracao = ("A memória ainda está no formato antigo (migração pendente: "
                                   f"{migracao_feita.resumo()}). Nada foi apagado; veja memory/logs.")
            log(f"[migração] {pet_id} em modo compatível: {migracao_feita.resumo()}")

        pet_def = config.load_pet(self.paths, pet_id)
        self.pet_id = pet_id
        self.pet_def = pet_def
        self.conteudo = self.paths.conteudo(pet_id)
        self.nome = pet_def["nome"]
        self.reacao_notebook = pet_def["reacao_notebook"]
        self.brain = LIFBrain(seed=pet_def["seed"], temperament=pet_def.get("temperamento"), scale_profile="pc")
        self.state_file = self.pet_paths.nervous
        self.brain.load(str(self.state_file))
        self.cuda_backend = CUDABrainBackend(
            self.brain,
            native_driver_factory=lambda sd: NativeCUDACortex(seed=sd),
        )
        self.vram_orchestrator = VRAMOrchestrator(self.cuda_backend)
        self.neural_worker = NeuralWorker(self.cuda_backend)
        self.care = CareState(read_json(self.pet_paths.care, default=None))
        try:
            self.progression = ProgressionState(self.pet_paths.progression)
        except Exception as err:
            log(f"[plus] progression ilegível ({err}); iniciando limpo")
            self.progression = ProgressionState(self.pet_paths.progression, raw={})
        try:
            self.cognitive = CognitiveBrain(self.pet_paths.cognitive, pet_id=pet_id)
        except Exception as err:
            log(f"[plus] cognitive ilegível ({err}); iniciando limpo")
            self.cognitive = CognitiveBrain(self.pet_paths.cognitive, raw={}, pet_id=pet_id)
        try:
            self.inventory = PetInventory(self.pet_paths.inventory)
        except Exception as err:
            log(f"[plus] inventory ilegível ({err}); iniciando limpo")
            self.inventory = PetInventory(self.pet_paths.inventory, raw={})
        try:
            self.shop = PetShopState(self.pet_paths.shop)
        except Exception as err:
            log(f"[plus] shop ilegível ({err}); iniciando limpo")
            self.shop = PetShopState(self.pet_paths.shop, raw={})
        self.jokenpo = JokenpoModel(cheat_chance=0.22 + (self.cognitive.traits.get("caotico", 50.0) / 100.0) * 0.25)
        self.quiz = QuizReflexModel()
        self._sensory_pulses = {
            "HUMOR": 0.0,
            "TRUQUE": 0.0,
            "ROTINA": 0.0,
            "JOGO_ATIVO": 0.0,
            "CONQUISTA": 0.0,
            "MEDIA_MUSIC": 0.0,
            "MEDIA_VIDEO": 0.0,
            "MEDIA_VOICE": 0.0,
            "SCREEN_SCENE": 0.0,
            "CURSOR_PLAY": 0.0,
            "SURPRISE": 0.0,
            "SOCIAL_CHAT": 0.0,
            "CARE_WELLNESS": 0.0,
            "CREATIVE": 0.0,
            "WEATHER_MOOD": 0.0,
            "BOND_WARMTH": 0.0,
            "STRESS_LOAD": 0.0,
            "CIRCADIAN_NIGHT": 0.0,
            "GOAL_DRIVE": 0.0,
            "DREAM_ECHO": 0.0,
            "OWNER_FOCUS": 0.0,
            "OWNER_STRESS": 0.0,
            "OWNER_RELAXED": 0.0,
            "METACOG_DOUBT": 0.0,
            "CURIOSITY_PEAK": 0.0,
            "PLAY_RUSH": 0.0,
            "MEMORY_RECALL": 0.0,
            "VOICE_EMOTION": 0.0,
            "TOPIC_MATCH": 0.0,
            "MIC_VOICE": 0.0,
            "MIC_ENERGY": 0.0,
            "MUSIC_PLAYING": 0.0,
            "SELF_PREF_MATCH": 0.0,
            "SELF_PREF_DISLIKE": 0.0,
            "FORGE_CURIOSITY": 0.0,
            "AGENCY_DRIVE": 0.0,
            "MEME_FEEDBACK": 0.0,
        }
        self._last_cog_goal_count = self.cognitive.goal_stack.completed_count()
        self._last_cog_insight_count = int(self.cognitive.metacognition.insight_count)
        self._was_asleep = False
        boot_now = time.monotonic()
        self._last_routine_obs = boot_now
        self._last_lockscreen_sync = boot_now
        self._last_autonomy_t = boot_now
        self._last_motor_activity = {}
        self._last_joke_style = "sarcasmo"
        self._last_screen_idx = 0
        self._last_local_vision_t = boot_now - 25.0
        self._last_local_vision_comment_t = boot_now - 50.0
        self._last_media_comment_t = boot_now - 25.0
        self._last_ai_vision_t = boot_now
        self._pending_app_vision_t = 0.0
        self._last_vision_scene_key = ("", "")
        self._last_vision_summary = ""
        self._last_fg_hwnd = 0
        self._last_overlay_z_t = 0.0
        self._vision_sig = []
        self._ai_vision_busy = False
        self._tts_speaking = False
        self._music_playing = False
        self._bubble_expects_reply = False
        self.bubble_ready.connect(self._on_async_bubble)
        self.vision_note_ready.connect(self._on_vision_note)
        self.free_intent_ready.connect(self.execute_free_intent)
        self.mic_text_ready.connect(self._on_mic_transcript)
        self.module_forged_ready.connect(self._on_module_forged)
        self._tts_speaking_sig.connect(self._on_tts_speaking_changed)
        self._music_playing_sig.connect(self._on_music_playing_changed)
        self._last_vram_eval_t = boot_now
        self._last_forge_tick_t = boot_now
        self._last_free_trigger_t = boot_now
        self._last_ambient_speech_t = boot_now - 90.0
        self._last_any_speech_t = boot_now - 30.0
        self.active_process = ""
        self._portal_hide_timer = None
        self.bughunt_game = None
        self.standby_window = None
        self.routine = read_json(self.paths.routine, default={"water_today": 0, "tasks": [], "arcade_records": {}})
        if not isinstance(self.routine, dict):
            self.routine = {"water_today": 0, "tasks": [], "arcade_records": {}}
        self.reminders = ReminderManager(self.paths.reminders)
        self.assistant_director = AssistantDirector(self.paths.assistant_state)
        if "modo_assistente" in self.perms:
            self.assistant_director.enabled = bool(self.perms.get("modo_assistente", True))
        self.plus_prefs = read_json(
            self.paths.plus_prefs,
            default={
                "theme": "dark",
                "sound_enabled": True,
                "sound_volume": 0.35,
                "day_night": True,
                "autonomy_level": "full",
                "wardrobe_locked": False,
                "custom_names": {},
            },
        )
        if not isinstance(self.plus_prefs, dict):
            self.plus_prefs = {
                "theme": "dark",
                "sound_enabled": True,
                "sound_volume": 0.35,
                "day_night": True,
                "autonomy_level": "full",
                "wardrobe_locked": False,
                "custom_names": {},
            }
        self.plus_prefs.setdefault("autonomy_level", "full")
        if "initiative_mode" not in self.plus_prefs and "creative_initiative" in self.plus_prefs:
            self.plus_prefs["initiative_mode"] = normalize_initiative_mode(self.plus_prefs["creative_initiative"])
        self.plus_prefs.setdefault("initiative_mode", "equilibrado")
        self.plus_prefs["creative_initiative"] = self.plus_prefs["initiative_mode"]
        self.plus_prefs.setdefault("voice_enabled", True)
        self.plus_prefs.setdefault("voice_engine", "auto")
        self.plus_prefs.setdefault("voice_dynamic_volume", True)
        self.plus_prefs.setdefault("voice_max_shout_cap", 0.85)
        self.plus_prefs.setdefault("voice_output_device", "")
        self.plus_prefs.setdefault("mic_enabled", False)
        self.plus_prefs.setdefault("mic_mode", "wake_word")
        self.plus_prefs.setdefault("music_folder", "")
        self.plus_prefs.setdefault("meme_folder", "")
        self.plus_prefs.setdefault("cuda_enabled", True)
        self.plus_prefs.setdefault("game_mode_guard", True)
        self.plus_prefs.setdefault("wardrobe_locked", False)
        if not isinstance(self.plus_prefs.get("custom_names"), dict):
            self.plus_prefs["custom_names"] = {}
        saved_custom = str(self.plus_prefs["custom_names"].get(self.pet_id, "") or "").strip()
        if saved_custom:
            self.nome = saved_custom[:28]
            self.pet_def["nome"] = self.nome
        self.refresh_owner_identity()
        self.sound = SoundEngine(
            enabled=bool(self.plus_prefs.get("sound_enabled", True)),
            volume=float(self.plus_prefs.get("sound_volume", 0.35)),
        )
        saved_sel = self.plus_prefs.get("audio_selected_ids", None)
        self.audio_analyzer = AudioAnalyzer(
            sensitivity=float(self.plus_prefs.get("audio_sensitivity", 1.0) or 1.0),
            enabled_ids=saved_sel if isinstance(saved_sel, list) else None,
        )
        self.audio_listener = SystemAudioListener()
        if self.perms.get("ouvir_audio", True) and self.perms.get("ativo", True):
            self.audio_listener.start()
        self._audio_state = self.audio_analyzer.state()
        self._last_audio_note_t = 0.0
        self.media_listener = MediaContextListener()
        if self.perms.get("identificar_midia", True) and self.perms.get("ativo", True):
            self.media_listener.start()
        self.media_tracker = MediaTracker()
        self.cursor_play = CursorPlayController()
        self.hide_ctl = HideBehindController()
        self.jetpack = JetpackFlight()
        self.browser_curiosity = BrowserCuriosityEngine()
        self.autonomy = AutonomyEngine()
        self.autonomy.seed_clock(boot_now)
        self.autonomy.last_card_at = boot_now - 480.0
        self.autonomy.last_free_expr_at = boot_now - 90.0
        self.autonomy.last_meme_at = boot_now - 180.0
        self.autonomy.last_browser_at = boot_now - 600.0
        self.speech_bubble = PetSpeechBubble()
        self.interactive_card = PetInteractiveCard()
        self.interactive_card.option_selected.connect(self._on_card_choice)
        self.interactive_card.dismissed.connect(self._on_card_dismissed)
        self.self_identity = AutonomousPreferenceEngine(
            self.pet_paths.base / "self_identity.json",
            pet_id=pet_id,
            seed=pet_def["seed"],
        )
        self.vector_memory = SemanticVectorMemory(self.pet_paths.base / "vector_rag.db", max_entries=50000)
        self.meme_engine = MemeEngine(
            self.pet_paths.base / "meme_state.json",
            memes_dir=self.pet_paths.base / "memes",
            pet_id=pet_id,
            bundled_memes_dir=self.conteudo.memes,
        )
        meme_dir_pref = self.plus_prefs.get("meme_folder") or self.plus_prefs.get("meme_gallery_folder")
        if meme_dir_pref:
            self.meme_engine.set_gallery_folder(str(meme_dir_pref))
        self.module_forge = SelfModuleForge(
            self.pet_paths.base / "self_modules",
            index_path=self.pet_paths.base / "self_modules_index.json",
        )
        self.cognitive.forged_modules_count = len(self.module_forge.modules)
        self.cognitive.vector_memories_count = int(self.vector_memory.stats().get("count", 0))
        self.meme_card = PetMemeCard(
            save_dir=self.pet_paths.base / "memes",
            art_dir=self.paths.art,
            pet_id=pet_id,
        )
        self.meme_card.feedback_given.connect(self._on_meme_feedback)
        self.meme_card.create_new_requested.connect(self.invent_new_meme_now)
        self.meme_card.next_meme_requested.connect(self.send_character_meme)
        self.meme_card.saved_png.connect(lambda p: self.say("Salvei o meme na nossa galeria! 💾", icon="🎨", duration=3.5, speak_voice=False))
        self.mic_listener = PetMicListener(
            mode=str(self.plus_prefs.get("mic_mode", "wake_word")),
            on_utterance=self._on_mic_utterance,
        )
        if bool(self.plus_prefs.get("mic_enabled", False)) and self.perms.get("ativo", True):
            self.mic_listener.start(preferred_name=str(self.plus_prefs.get("mic_device", "") or ""))
        self.voice_engine = PetVoiceEngine(
            audio_snapshot_fn=self.audio_listener.snapshot,
            on_speaking_changed=self._tts_speaking_sig.emit,
            enabled=bool(self.plus_prefs.get("voice_enabled", True)),
            engine_preference=str(self.plus_prefs.get("voice_engine", "auto")),
            allow_dynamic_volume=bool(self.plus_prefs.get("voice_dynamic_volume", True)),
            max_shout_cap=float(self.plus_prefs.get("voice_max_shout_cap", 0.85)),
            preferred_output=str(self.plus_prefs.get("voice_output_device", "")),
            pet_id=pet_id,
        )
        self.voice_engine.warmup_async()
        self.stt_service = LocalSpeechRecognitionService(vram_orchestrator=self.vram_orchestrator)
        self.music_player = PetMusicPlayer(
            audio_snapshot_fn=self.audio_listener.snapshot,
            on_playing_changed=self._music_playing_sig.emit,
            music_folder=str(self.plus_prefs.get("music_folder", "")),
            preferred_output=str(self.plus_prefs.get("voice_output_device", "")),
        )
        raw_ai_cfg = read_json(self.paths.ai_config, default={}) if hasattr(self.paths, "ai_config") else {}
        if not isinstance(raw_ai_cfg, dict):
            raw_ai_cfg = {}
        self.hybrid_cortex = HybridCortexService(
            vram_orchestrator=self.vram_orchestrator,
            vector_memory=self.vector_memory,
            self_identity=self.self_identity,
            module_forge=self.module_forge,
            meme_engine=self.meme_engine,
            ollama_url=str(raw_ai_cfg.get("ollama_url") or "http://127.0.0.1:11434"),
            chat_model=str(raw_ai_cfg.get("ollama_model") or "qwen3:latest"),
            ai_enabled=(str(raw_ai_cfg.get("mode", "off")).lower() == "ollama"),
        )
        cuda_pref = self.plus_prefs.get("cuda_enabled", self.plus_prefs.get("cuda_extreme_enabled", True))
        self.vram_orchestrator.enabled = bool(cuda_pref)
        self.vram_orchestrator.game_mode_guard_enabled = bool(self.plus_prefs.get("game_mode_guard", True))
        self.intensities = {}
        self.pulso_recusa = 0.0
        self.drives = Drives()
        self.drives.load(self.pet_paths.drives, self.prof)
        self.memory = EpisodicMemory(self.pet_paths.episodes, self.pet_paths.preferences)
        self.memory.load()
        self.emotion = EmotionState()
        self.pet_state = PetState()
        self.conditioning = Conditioning(self.pet_paths.conditioning, self.prof["cond_rate"])
        self.conditioning.load()
        self.prev_pet_dist = None
        self.protest = Protesto(self.conteudo.signs, self.pet_paths.protest)
        self.protest.load(self.prof)

        self.senses = senses.ComputerSenses()
        self.tracker = senses.ActivityTracker()
        self.activity = "IDLE"
        self.idle_seconds = 0.0
        self.fullscreen = False
        self.platforms = []
        self.keyboard_active = False
        self.last_cursor = (0, 0)
        self.mouse_moved_at = 0.0
        self.timeline = TimelineRecorder(self.paths.timeline, lambda: self.perms["rotina"])

        left, top, right, _bottom = self.bounds()
        self.pet = PetWindow(right - 220, top + 120, self.pet_state)
        self.pet.pet_id = self.pet_id
        self.pet.art_dir = self.paths.art
        self.pet.sprites_dir = self.conteudo.sprites
        self.pet.hd_art_enabled = bool(self.plus_prefs.get("hd_art", True))
        saved_ap = read_json(self.pet_paths.appearance, default=None)
        self.pet.aparencia = aparencia_de(saved_ap if isinstance(saved_ap, dict) else pet_def.get("aparencia"))
        self.pet.day_night_enabled = bool(self.plus_prefs.get("day_night", True))
        self.pet.audio_dance_enabled = bool(self.plus_prefs.get("audio_dance_react", True))
        self.pet.weather_fx_enabled = bool(self.perms.get("efeitos_climaticos", True))
        self.pet.has_umbrella = self.shop.has_item("guarda_chuva")
        self.pet.has_scarf = self.shop.has_item("cachecol")
        self.pet.star_fx_enabled = self.shop.has_item("efeito_estelar")
        if self.pet.hd_art_enabled and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            try:
                load_rig_parts(self.pet_id, self.paths.art)
            except Exception:
                pass
        self.duo = DuoController(
            self.paths,
            self.pet_id,
            self.nome,
            on_sfx=self.sound.play,
            worker_factory=NeuralWorker,
        )
        self.plus_hub = None
        self.pet_os_dialog = None
        self.brick_game = None
        self.slingshot_game = None
        self.pet.poked.connect(self.on_poke)
        self.pet.drag_started.connect(self.on_drag_started)
        self.pet.drag_ended.connect(lambda: self.senses.set_dragging(False))
        self.pet.thrown.connect(self.on_thrown)
        self.pet.menu_requested.connect(self.show_pet_menu)
        self.ball_stored = False
        self.mischief = MischiefEngine(self.conteudo)
        self.mischief.dismissed.connect(self.on_dismissed)
        self.behavior = Behavior(self.pet.body, self.pet_state, self.mischief)
        self.behavior.mobility_mode = normalize_mobility_mode(
            self.plus_prefs.get("mobility_mode", DEFAULT_MOBILITY_MODE)
        )
        self.behavior.next_roam = boot_now + 6.0

        self.sleep = SleepController(self.emotion, self.drives, self.memory, self.debugging)
        self.protest_ctl = ProtestController(self.protest, self.pet.body, self.behavior,
                                             self.senses, self.drives, self.pet_state, self.debugging)
        self.sad = Protesto(self.conteudo.signs, self.pet_paths.sad_protest, kind="tristeza")
        self.sad.load(self.prof)
        self.sad_ctl = ProtestController(self.sad, self.pet.body, self.behavior,
                                         self.senses, self.drives, self.pet_state, self.debugging)
        self.ball = Ball(left + (right - left) * 0.55, self.bounds()[3] - 40, sprite=load_sprite(self.conteudo.bolinha_tenis))
        self.play_weights = pet_def.get("brincadeira", None)
        self.behavior.ball = self.ball
        self.behavior.play = Play(self.play_weights)
        self.toy_tracker = ToyTracker()
        self.cursor_vel = (0.0, 0.0)
        self._prev_cursor = None
        self._prev_cursor_t = 0.0
        self.last_cursor_push = -1e9
        self.mischief_ctl = MischiefController(self.mischief, self.memory, self.drives, self.senses,
                                               self.behavior, self.emotion, self.debugging)
        self.floats = FloatManager(self)
        self.mischief_ctl.postit_weight = Play(self.play_weights).weight("postit")
        self.festa = FestaController(self.debugging)
        self.mesa = MesaController(self.debugging, self)
        self.mesa.caderno.set_theme(self.shop.notebook_theme)
        self.mesa.caderno.clicked.connect(lambda: self.open_pet_os(self.pet_computer_svc.active_app or "news"))
        self.toy_widgets = {}
        for legacy_tid in (
            "laser", "music_box", "treat", "yarn_ball", "bubble_wand",
            "paper_plane", "rubber_duck", "disco_ball", "sketchpad", "trampoline", "magic_dice",
        ):
            self.ensure_toy_widget(legacy_tid)
        self.laser_toy = self.toy_widgets["laser"]
        self.music_box_toy = self.toy_widgets["music_box"]
        self.treat_toy = self.toy_widgets["treat"]
        self.yarn_ball_toy = self.toy_widgets["yarn_ball"]
        self.bubble_wand_toy = self.toy_widgets["bubble_wand"]
        self.paper_plane_toy = self.toy_widgets["paper_plane"]
        self.rubber_duck_toy = self.toy_widgets["rubber_duck"]
        self.disco_ball_toy = self.toy_widgets["disco_ball"]
        self.sketchpad_toy = self.toy_widgets["sketchpad"]
        self.trampoline_toy = self.toy_widgets["trampoline"]
        self.magic_dice_toy = self.toy_widgets["magic_dice"]
        self.inventory_ctl = InventoryController(self)
        self.pet_computer_svc = PetComputerService(self)
        self.speech_bubble.action_clicked.connect(self.pet_computer_svc.on_headline_clicked)
        self.inventory_ctl.sync_initial_visibility()
        self.castigo = CastigoController(self, self.debugging)
        paper = load_sprite(self.conteudo.bolinha_papel)
        self.revolucao = RevolucaoController(self.behavior.play, self.debugging, sprite=paper)

        self.in_flight = False
        self.last_impact = 0.0
        self.last_poke = 0.0
        self.poke_probe = None
        self.last_poke_response = None

        self.settings = None
        self.emotion_debug_dialog = None
        self.tray = Tray(self.nome)
        self.tray.open_plus.connect(lambda: self.open_plus_hub(11))
        self.tray.open_reminders.connect(lambda: self.open_plus_hub(11))
        self.tray.open_emotion_debug.connect(self.open_emotion_debug)
        self.tray.open_pet_os.connect(lambda: self.open_pet_os("news"))
        self.tray.open_news.connect(lambda: self.open_plus_hub(9))
        self.tray.open_backpack.connect(lambda: self.open_plus_hub(10))
        self.tray.open_fun.connect(lambda: self.open_plus_hub(6))
        self.tray.open_brain_v3.connect(lambda: self.open_plus_hub(7))
        self.tray.open_bughunt.connect(self.open_bughunt)
        self.tray.open_standby.connect(self.open_standby)
        self.tray.switch_screen.connect(self.cycle_screen)
        self.tray.bring_to_front.connect(self.bring_to_front)
        self.tray.open_slingshot.connect(self.open_slingshot)
        self.tray.open_brick.connect(self.open_brick_game)
        self.tray.open_chat.connect(lambda: self.open_plus_hub(4))
        self.tray.open_teleport.connect(lambda: self.open_plus_hub(5))
        self.tray.open_settings.connect(self.open_settings)
        self.tray.open_monitor.connect(lambda: self.floats.open("neural"))
        self.tray.open_panel.connect(lambda: self.floats.open("greve"))
        self.tray.toggle_floating.connect(self.toggle_floating)
        self.tray.toggle_pause.connect(self.toggle_pause)
        self.tray.toggle_hidden.connect(self.toggle_hidden)
        self.tray.clear_things.connect(self.clear_things)
        self.tray.panic.connect(self.panic)
        self.tray.quit.connect(self.quit)
        self.hotkey = PanicHotkey()
        self.hotkey.pressed.connect(self.panic)
        self.wiping = False
        self.paused = False
        self._pausado_em = None
        self._ultimo_think = None
        self.hidden = False

        self.last_frame = time.monotonic()
        self.frame_timer = self._timer(16, self.frame)
        self.think_timer = self._timer(160, self.think)
        self.scan_timer = self._timer(850, self.scan_windows)
        self.sense_timer = self._timer(750, self.sense)
        self._timer(SAVE_EVERY_MS, self.save_async)
        self._timer(EVOLVE_EVERY_MS, self.periodic_evolve)
        qapp = QGuiApplication.instance()
        if qapp is not None:
            try:
                qapp.screenAdded.connect(self._on_screens_changed)
                qapp.screenRemoved.connect(self._on_screens_changed)
            except Exception:
                pass

        self._apply_settings()
        self.sense()
        self.scan_windows()
        problems = config.check_assets(self.conteudo)
        for text in problems:
            log(f"[assets] {text}")
        if self.aviso_migracao:
            problems.append(self.aviso_migracao)
        if not self.hotkey.ok:
            problems.append(f"atalho de pânico {config.PANIC_HOTKEY_TEXT} já está em uso por outro programa")
        if problems:
            self.tray.icon.showMessage(config.APP_NOME,"\n".join(problems), QSystemTrayIcon.Warning, 6000)
        if self.perms["ativo"]:
            self.tray.icon.showMessage(
                self.nome, f"Estou aqui. Pânico: {config.PANIC_HOTKEY_TEXT}",
                QSystemTrayIcon.Information, 3000,
            )

    def _timer(self, ms, slot):
        timer = QTimer(self)
        timer.timeout.connect(slot)
        timer.start(ms)
        self._timers.append(timer)
        return timer

    @property
    def asleep(self):
        return self.sleep.asleep


    def ensure_toy_widget(self, item_id: str):
        w = self.toy_widgets.get(item_id)
        if w is not None:
            return w
        l, t, _r, b = self.bounds()
        w = create_single_toy_widget(item_id, l, t, b)
        if w is None:
            return None
        self.toy_widgets[item_id] = w
        if item_id == "laser":
            w.toggled_off.connect(lambda: self.inventory.set_out("laser", False, auto=False))
        elif item_id == "music_box":
            w.clicked.connect(lambda: self.inventory_ctl.play_music_box())
        elif item_id == "bubble_wand":
            w.bubble_popped.connect(lambda n: (self.sound.play("pickup"), self.drives.stimulate("play", 0.2 * n), self.record_plus_event("toy_play", detail="Estourou bolhas")))
        elif item_id == "rubber_duck":
            w.quacked.connect(lambda: (self.sound.play("quack"), self.say("Quack! Eu e o Patinho Dev estamos de olho nesse código!", icon="🦆", duration=3.8, speak_voice=False)))
        elif item_id == "disco_ball":
            w.clicked.connect(lambda: (self.pet.start_dance(3.8), self.music_player.play_composed(style="animado", mood="empolgado")))
        elif item_id == "magic_dice":
            w.rolled.connect(lambda face, txt: self.say(f"Dado Mágico: {txt}", icon="🎲", duration=4.8))
        elif item_id == "mini_piano":
            w.note_triggered.connect(lambda notes: (not self.is_external_audio_playing()) and self.sound.play_notes(notes))
        elif item_id == "drum_kit":
            w.beat_hit.connect(lambda: ((not self.is_external_audio_playing()) and self.sound.play("drum"), self.pet.emit_particles("notes", 5)))
        elif item_id == "dj_turntable":
            w.scratched.connect(lambda: ((not self.is_external_audio_playing()) and self.sound.play("scratch"), self.pet.start_dance(3.2)))
        elif item_id == "confetti_cannon":
            w.fired.connect(lambda: (self.sound.play("confetti"), self.pet.emit_particles("confetti", 14)))
        elif item_id == "crystal_ball":
            w.prophesied.connect(lambda txt: self.say(f"Oráculo: {txt}", icon="🔮", duration=5.0, speak_voice=False, ambient=True))
        elif item_id == "basketball":
            w.scored.connect(lambda pts: (self.sound.play("win"), self.pet.emit_particles("stars", 8), self.record_plus_event("toy_play", detail=f"Cesta {pts} pts")))
        elif item_id == "plushie":
            w.hugged.connect(lambda: (self.sound.play("squeak"), self.pet.emit_particles("hearts", 8), self.sad.relieve(0.15)))
        elif item_id == "pizza_box":
            w.slice_eaten.connect(lambda: (self.sound.play("care"), self.pet.emit_particles("hearts", 8), self.care.act("snack")))
        if hasattr(w, "interacted"):
            w.interacted.connect(lambda tid_arg: (self.inventory_ctl.focus_toy(tid_arg), self.record_plus_event("toy_play", detail=f"Clicou em {tid_arg}")))
        return w

    def _on_async_bubble(self, text: str, icon: str, duration: float, ambient: bool = False):
        self.say(text, icon=icon, duration=duration, ambient=bool(ambient))

    def apply_notebook_theme(self, theme_id: str | None = None) -> str:
        if theme_id is not None:
            self.shop.equip_notebook_theme(str(theme_id))
        th = str(self.shop.notebook_theme or "classic")
        if hasattr(self, "mesa") and getattr(self.mesa, "caderno", None) is not None:
            self.mesa.caderno.set_theme(th)
        if hasattr(self, "pet"):
            self.pet.has_umbrella = self.shop.has_item("guarda_chuva")
            self.pet.has_scarf = self.shop.has_item("cachecol")
            self.pet.star_fx_enabled = self.shop.has_item("efeito_estelar")
            self.pet.update()
        self.save_plus_state()
        return th

    def schedule_teleport_hide(self, delay_ms: int = 950):
        if self._portal_hide_timer is None:
            self._portal_hide_timer = QTimer(self)
            self._portal_hide_timer.setSingleShot(True)
            self._portal_hide_timer.timeout.connect(
                lambda: self.apply_perms(dict(self.perms, ativo=False))
            )
        self._portal_hide_timer.start(max(50, int(delay_ms)))

    def is_awaiting_user_response(self, now: float | None = None) -> bool:
        if hasattr(self, "interactive_card") and self.interactive_card.isVisible():
            return True
        if hasattr(self, "meme_card") and self.meme_card.isVisible():
            return True
        if hasattr(self, "speech_bubble") and self.speech_bubble.isVisible():
            if getattr(self, "_bubble_expects_reply", False):
                return True
        if hasattr(self, "mic_listener") and self.mic_listener.enabled:
            try:
                if bool(self.mic_listener.snapshot().get("voice_active", False)):
                    return True
            except Exception:
                pass
        if self.plus_hub is not None and self.plus_hub.isVisible():
            tabs = getattr(self.plus_hub, "tabs", None)
            if tabs is not None and tabs.currentIndex() == 4:
                chat_inp = getattr(self.plus_hub, "txt_chat_msg", None)
                if chat_inp is not None and (chat_inp.hasFocus() or bool(chat_inp.text().strip())):
                    return True
        return False

    def _ambient_speech_cooldown_s(self) -> float:
        mode = normalize_initiative_mode(
            self.plus_prefs.get("initiative_mode")
            or self.plus_prefs.get("creative_initiative")
            or "equilibrado"
        )
        table = {"calmo": 320.0, "equilibrado": 180.0, "tagarela": 80.0, "caotico": 40.0}
        return float(table.get(mode, 180.0))

    def _can_speak_ambient(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else float(now)
        if (
            self.asleep
            or self.fullscreen
            or self.castigo.dentro
            or self.hide_ctl.hidden
            or self.focus_timer.running
            or self.keyboard_active
            or self.is_awaiting_user_response(t)
        ):
            return False
        if self.cognitive.attention_receptivity() < 0.35:
            return False
        if (t - self._last_any_speech_t) < 35.0:
            return False
        if (t - self._last_ambient_speech_t) < self._ambient_speech_cooldown_s():
            return False
        return True

    def _on_vision_note(self, text: str, kind: str):
        self.cognitive.shift_habit("observador", 1.2)
        self.cognitive.observe_interaction("screen_seen", reward=0.25)

    def refresh_owner_identity(self) -> str:
        if self.perms.get("ler_nome_usuario_pc", True):
            detected = detect_pc_user_name()
            self.cognitive.set_detected_owner_name(detected)
            return detected
        self.cognitive.set_detected_owner_name("")
        return ""

    def owner_name(self) -> str:
        return self.cognitive.get_owner_name()

    def set_owner_nickname(self, raw_name: str) -> str:
        clean = str(raw_name or "").strip()[:28]
        if clean:
            self.cognitive.remember_fact("apelido", clean)
        else:
            self.cognitive.owner_facts.pop("apelido", None)
            self.cognitive.dirty = True
            self.cognitive.save()
        if self.plus_hub is not None and self.plus_hub.isVisible():
            self.plus_hub.refresh_header()
        return self.owner_name()

    def rename_pet(self, new_name: str) -> str:
        clean = " ".join(str(new_name or "").strip().split())[:28]
        cnames = self.plus_prefs.setdefault("custom_names", {})
        if not isinstance(cnames, dict):
            cnames = {}
            self.plus_prefs["custom_names"] = cnames
        if clean:
            cnames[self.pet_id] = clean
            self.nome = clean
        else:
            cnames.pop(self.pet_id, None)
            base_def = config.load_pet(self.paths, self.pet_id)
            self.nome = str(base_def.get("nome") or self.pet_id.capitalize())
        self.pet_def["nome"] = self.nome
        if hasattr(self, "tray") and self.tray is not None and hasattr(self.tray, "set_pet_name"):
            self.tray.set_pet_name(self.nome)
        if hasattr(self, "duo") and self.duo is not None:
            self.duo.primary_name = self.nome
        if self.plus_hub is not None and self.plus_hub.isVisible():
            self.plus_hub.setWindowTitle(f"{config.APP_NOME}+ v{config.APP_VERSAO} • Central de {self.nome}")
            self.plus_hub.refresh_header()
        if self.pet_os_dialog is not None and self.pet_os_dialog.isVisible():
            self.pet_os_dialog.setWindowTitle(f"Notebook PawOS · {self.nome}")
        self.save_plus_state()
        return self.nome

    def set_autonomy_level(self, level: str) -> str:
        lvl = normalize_autonomy_level(level)
        self.plus_prefs["autonomy_level"] = lvl
        self.save_plus_state()
        if self.plus_hub is not None and self.plus_hub.isVisible():
            self.plus_hub.refresh_header()
        return lvl

    def show_interactive_card(self, kind: str | None = None, custom_card: dict | None = None) -> dict | None:
        if not self.perms.get("cartoes_interativos", True):
            return None
        if custom_card is not None:
            card = custom_card
        else:
            unlocked = ["oculos", "gravata", "laco", "barba", "faixa", "elmo_viking"] + self.progression.unlocked_accessories()
            owned_themes = self.shop.owned_notebook_themes()
            recent_topic = ""
            art = getattr(self.pet_computer_svc, "last_announced_article", None)
            if isinstance(art, dict):
                recent_topic = str(art.get("category", "") or "")
            card = generate_interactive_card(
                kind=kind,
                owner_name=self.owner_name(),
                pet_id=self.pet_id,
                unlocked_accessories=unlocked,
                owned_themes=owned_themes,
                recent_news_topic=recent_topic,
                custom_plays=self.meme_engine.custom_plays,
                recent_play_ids=tuple(self.meme_engine.recent_play_ids),
                cognitive=self.cognitive,
            )
        if not card:
            return None
        self.speech_bubble.hide()
        self.interactive_card.present(
            card,
            accent_color=self.pet.aparencia.moldura,
            theme=str(self.plus_prefs.get("theme", "dark")),
        )
        meme_rect = (
            (self.meme_card.x(), self.meme_card.y(), self.meme_card.width(), self.meme_card.height())
            if hasattr(self, "meme_card") and self.meme_card.isVisible()
            else None
        )
        self.interactive_card.follow(
            self.pet.body.x,
            self.pet.body.y,
            self.screens(),
            time.monotonic(),
            pet_visible=self.pet.isVisible(),
            hidden_behind=self.hide_ctl.hidden,
            avoid_rect=meme_rect,
        )
        self.sound.play("pickup")
        if hasattr(self.pet, "trigger_anim"):
            self.pet.trigger_anim("wave_hello", 1.5)
        self.ensure_overlays_on_top(force=True)
        return card

    def show_custom_poll(self, question: str, options: list[str]) -> dict | None:
        card = build_custom_poll(question, options, owner_name=self.owner_name())
        if card is None:
            return None
        return self.show_interactive_card(custom_card=card)

    def set_assistant_mode(self, enabled: bool):
        flag = bool(enabled)
        self.assistant_director.set_enabled(flag)
        self.perms["modo_assistente"] = flag
        self.store.save()
        if flag:
            self.say("Modo Assistente Pessoal ativado! Travessuras pausadas e lembretes de foco no comando.", icon="📋", duration=4.5)
        else:
            self.say("Modo Assistente Pessoal desligado — modo livre ativado!", icon="🐾", duration=3.8)

    def complete_reminder(self, reminder_id: str):
        rem = self.reminders.complete(reminder_id)
        if rem is None:
            return
        self.pet.emit_particles("stars", 8)
        self.sound.play("pickup")
        self.record_plus_event("task_done", detail=f"Lembrete concluído: {rem.title}")
        self.say(f"Boa! Lembrete concluído: {rem.title}!", icon="✅", duration=4.0)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_reminders_tab"):
            self.plus_hub._refresh_reminders_tab()

    def snooze_reminder(self, reminder_id: str, minutes: int = 10):
        rem = self.reminders.snooze(reminder_id, minutes=minutes)
        if rem is None:
            return
        self.sound.play("poke")
        self.say(f"Combinado! Vou lembrar de '{rem.title}' novamente em {int(minutes)} min.", icon="⏰", duration=4.2)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_reminders_tab"):
            self.plus_hub._refresh_reminders_tab()

    def fire_reminder_alert(self, rem):
        if rem is None:
            return
        self.sound.play("pickup")
        self.pet.emit_particles("stars", 10)
        if hasattr(self.pet, "trigger_anim"):
            self.pet.trigger_anim("wave_hello", 2.0)
        owner = self.owner_name()
        tag = f", {owner}" if owner else ""
        spoken = f"Ei{tag}! Hora do seu lembrete: {rem.title}!"
        if hasattr(self, "voice_engine") and self.voice_engine.enabled:
            self.voice_engine.speak(spoken, emotion="empolgado", delivery="normal")
        card = {
            "kind": "reminder_alert",
            "reminder_id": rem.id,
            "icon": "⏰",
            "title": "Lembrete do Assistente",
            "question": f"{rem.title} ({format_due_ptbr(rem.due_ts)})",
            "prompt": f"{rem.title} ({format_due_ptbr(rem.due_ts)})",
            "duration": 60.0,
            "options": [
                {"id": "done", "label": "Concluído ✅"},
                {"id": "snooze_10", "label": "Adiar 10 min ⏰"},
                {"id": "snooze_30", "label": "Adiar 30 min 💤"},
            ],
        }
        if self.pet.isVisible() and not self.hide_ctl.hidden:
            self.show_interactive_card(custom_card=card)
        else:
            self.say(spoken, icon="⏰", duration=7.0, speak_voice=False)

    def _on_card_choice(self, card: dict, option_id: str):
        if str(card.get("kind") or "") == "reminder_alert":
            rid = str(card.get("reminder_id") or "")
            if option_id == "done":
                self.complete_reminder(rid)
            elif option_id == "snooze_30":
                self.snooze_reminder(rid, 30)
            else:
                self.snooze_reminder(rid, 10)
            return
        res = resolve_card_choice(card, option_id, cognitive=self.cognitive, owner_name=self.owner_name())
        self._sensory_pulses["SOCIAL_CHAT"] = 0.95
        self.drives.touched("poll")
        self.drives.stimulate("poll")
        self.sad.relieve(0.22)
        if res.get("coins", 0) > 0:
            self.shop.coins += int(res["coins"])
            self.shop.total_earned += int(res["coins"])
            self.shop.dirty = True
        self.record_plus_event("chat", detail=f"Enquete: {res.get('choice_label', '')}")
        act = str(res.get("action") or "")
        if act.startswith("equip_accessory:"):
            acc = act.split(":", 1)[1]
            ap = aparencia_para_dict(self.pet.aparencia)
            accs = dict(ap.get("acessorios", {}))
            accs[acc] = accs.get(acc, "#ffd54f")
            ap["acessorios"] = accs
            self.apply_custom_appearance(ap)
        elif act.startswith("notebook_theme:"):
            th = act.split(":", 1)[1]
            self.shop.notebook_theme = th
            self.shop.dirty = True
            self.mesa.caderno.set_theme(th)
        elif act == "jetpack_fly":
            self.trigger_jetpack_flight(auto_equip=True)
        elif act.startswith("take:"):
            toy_id = act.split(":", 1)[1]
            self.inventory_ctl.request_take(toy_id, auto=False, announce=False)
        elif act == "dance":
            self.trigger_dance()
        elif act == "fireworks":
            self.festa.fogos.launch(self.pet.body.x, self.pet.body.y - 40)
        elif act == "ninja":
            self.trigger_ninja()
        elif act == "drama":
            self.trigger_drama()
        elif act == "cursor_chase":
            self.trigger_cursor_chase()
        elif act == "joke":
            self.trigger_joke()
        elif act == "roulette":
            self.trigger_roulette()
        elif act == "send_meme":
            self.send_character_meme()
        elif act == "invent_meme":
            self.invent_new_meme_now()
        elif act == "play_image":
            self.play_with_character_image()
        elif act == "draw_art":
            self.send_character_meme(template="pixel_art_canvas")
        elif act == "play_music":
            res_m = self.music_player.play_composed(style="lofi", mood=self.pet_state.emotion)
            self._sensory_pulses["MUSIC_PLAYING"] = 1.0
            self.pet.start_dance(min(5.0, float(res_m.get("duration_s", 4.0))))
        elif act == "water_done":
            self.routine["water_today"] = int(self.routine.get("water_today", 0) or 0) + 1
            self.record_plus_event("water", detail="Check-in de água")
        elif act == "open_chat":
            self.open_plus_hub(4)
        elif act.startswith("anim:"):
            self.trigger_living_anim(act.split(":", 1)[1], 1.7)
        if res.get("reply"):
            self.say(res["reply"], icon="💬", duration=5.5)
        self.save_plus_state()

    def _on_card_dismissed(self, card: dict):
        if hasattr(self.cognitive, "observe_attention"):
            self.cognitive.observe_attention(False, weight=0.8)
        if hasattr(self.cognitive, "record_contextual_feedback"):
            self.cognitive.record_contextual_feedback("card_kind", str(card.get("kind", "poll")), -0.25)

    def _tick_autonomy(self, now: float, motors: dict):
        if (now - self._last_autonomy_t) < 12.0:
            return
        self._last_autonomy_t = now
        if hasattr(self.cognitive, "update_cognition_v6"):
            self.cognitive.update_cognition_v6(
                neural_brain=self.brain,
                mood_label=self.pet_state.emotion,
                activity=self.activity,
                typing_rate=0.75 if self.keyboard_active else 0.0,
                idle_s=float(self.idle_seconds),
                dismiss_recent=1.0 if self.protest.grievance >= 0.35 else 0.0,
                caress_recent=1.0 if self.drives.contact <= 0.20 else 0.0,
                dt_s=12.0,
            )
            if not self.castigo.dentro:
                cur_goals = self.cognitive.goal_stack.completed_count()
                if cur_goals > self._last_cog_goal_count:
                    self._last_cog_goal_count = cur_goals
                    self.record_plus_event("goal_completed", detail="Meta própria concluída")
                cur_ins = int(self.cognitive.metacognition.insight_count)
                if cur_ins > self._last_cog_insight_count:
                    self._last_cog_insight_count = cur_ins
                    self.record_plus_event("metacog_insight", detail="Insight de metacognição")
        lvl = normalize_autonomy_level(self.plus_prefs.get("autonomy_level", "full"))
        awaiting = self.is_awaiting_user_response(now)
        if lvl == "manual" or self.castigo.dentro or self.fullscreen or awaiting:
            return
        ap = aparencia_para_dict(self.pet.aparencia)
        equipped_acc = list((ap.get("acessorios") or {}).keys())
        unlocked_acc = ["oculos", "gravata", "laco", "barba", "faixa", "elmo_viking"] + self.progression.unlocked_accessories()
        owned_themes = self.shop.owned_notebook_themes()
        w_act = self.autonomy.decide_wardrobe_action(
            now,
            level=lvl,
            wardrobe_locked=bool(self.plus_prefs.get("wardrobe_locked", False)),
            unlocked_accessories=unlocked_acc,
            equipped_accessories=equipped_acc,
            owned_themes=owned_themes,
            current_theme=self.shop.notebook_theme,
            weather_mood=str(self.pet.weather_fx or ""),
            activity=self.activity,
            emotion=self.pet_state.emotion,
            asleep=self.asleep,
            audio_groove=float(self._audio_state.get("groove", 0.0)),
            cognitive=self.cognitive,
        )
        if w_act:
            if w_act["kind"] == "equip_accessory":
                accs = dict(ap.get("acessorios", {}))
                accs[w_act["item"]] = accs.get(w_act["item"], "#ffd54f")
                ap["acessorios"] = accs
                self.apply_custom_appearance(ap, manual=False)
            elif w_act["kind"] == "unequip_accessory":
                accs = dict(ap.get("acessorios", {}))
                accs.pop(w_act["item"], None)
                ap["acessorios"] = accs
                self.apply_custom_appearance(ap, manual=False)
            elif w_act["kind"] == "notebook_theme":
                self.apply_notebook_theme(w_act["item"])
            if w_act.get("comment") and not self.asleep and self.cognitive.attention_receptivity() >= 0.4:
                self.say(w_act["comment"], icon="✨", duration=4.5, ambient=True)
            return
        if self.asleep:
            return

        desk_busy = bool(self.mesa.approaching or self.pet_computer_svc.is_reading_active(now))
        sp = self.autonomy.decide_spontaneous_action(
            now,
            level=lvl,
            emotion=self.pet_state.emotion,
            energy=self.drives.energy,
            hunger=self.care.hunger,
            treats_stock=self.shop.treats_stock,
            treat_locked=self.inventory.is_locked("treat"),
            asleep=self.asleep,
            blocked=(self.castigo.dentro or self.fullscreen or self.hide_ctl.hidden or desk_busy),
            at_desk=self.mesa.sentado,
            coins=self.shop.coins,
            receptivity=self.cognitive.attention_receptivity(),
            motor_rates=motors,
            pool_rates=self.brain.pool_rates(),
            cards_enabled=bool(self.perms.get("cartoes_interativos", True)),
            card_active=self.interactive_card.isVisible() or self.meme_card.isVisible(),
            memes_enabled=bool(self.perms.get("memes", True) and self.perms.get("travessuras", True)),
            notes_enabled=bool(self.perms.get("bilhetes", True) and self.perms.get("travessuras", True)),
            browser_enabled=bool(self.perms.get("abrir_navegador_autonomo", True)),
            game_running=self.is_game_active()[0],
            meme_gap_s=(35.0 if self.perms.get("modo_teste") else 270.0),
            browser_gap_s=(65.0 if self.perms.get("modo_teste") else 1260.0),
            cognitive=self.cognitive,
        )
        if not sp:
            pools_now = self.brain.pool_rates()
            init_mode = normalize_initiative_mode(
                self.plus_prefs.get("initiative_mode")
                or self.plus_prefs.get("creative_initiative")
                or "equilibrado"
            )
            if self.autonomy.should_trigger_free_expression(
                now,
                level=lvl,
                initiative_mode=init_mode,
                asleep=self.asleep,
                blocked=(self.castigo.dentro or self.fullscreen or self.hide_ctl.hidden or self.protest.stage >= 2 or desk_busy),
                focus_active=bool(self.focus_timer.running or getattr(self, "_focus_mode", False)),
                waiting_user=awaiting,
                user_busy=bool(self.keyboard_active or self.focus_timer.running),
                receptivity=self.cognitive.attention_receptivity(),
                agency_hz=float(pools_now.get("MOTOR_AGENCY", 0.0)),
            ):
                self.trigger_free_expression_now(user_initiated=False)
            elif (
                hasattr(self, "module_forge")
                and self.module_forge.active_count() > 0
                and (now - self._last_forge_tick_t) >= 45.0
                and not self.keyboard_active
            ):
                self._last_forge_tick_t = now
                if not getattr(self, "_forge_tick_inflight", False):
                    self._forge_tick_inflight = True
                    snap_owner = self.owner_name()
                    snap_emo = self.pet_state.emotion
                    snap_act = self.activity
                    snap_eng = self.drives.energy
                    snap_nm = self.brain.neuromodulator_rates()

                    def _run_forge():
                        return self.module_forge.tick_active_modules(
                            lambda st: PetSandboxAPI(
                                state_store=st,
                                owner_name=snap_owner,
                                emotion=snap_emo,
                                activity=snap_act,
                                energy=snap_eng,
                                neuromodulators=snap_nm,
                                search_fn=lambda q, top_k=4: self.hybrid_cortex.retrieve_semantic(q, top_k=top_k, allow_remote_embed=False),
                                remember_fn=lambda txt, tags="self_module": self.hybrid_cortex.remember_semantic_async(txt, kind="forged_mod", tags=tags),
                            ),
                            budget_ms=15.0,
                        )

                    def _done_forge(props):
                        self._forge_tick_inflight = False
                        if not shiboken6.isValid(self) or not isinstance(props, list):
                            return
                        for p in props[:1]:
                            if isinstance(p, dict) and p.get("action") in ("speak_free", "send_meme", "play_or_compose", "use_toy"):
                                self.free_intent_ready.emit(p)

                    if hasattr(self, "neural_worker") and self.neural_worker.active:
                        self.neural_worker.enqueue_call(_run_forge, on_done=_done_forge)
                    else:
                        try:
                            _done_forge(_run_forge())
                        except Exception:
                            self._forge_tick_inflight = False
            return
        if sp["kind"] == "eat_treat":
            self.inventory_ctl.request_take("treat", auto=True, announce=True)
        elif sp["kind"] == "share_dream":
            dream = sp.get("dream") or {}
            if dream.get("story"):
                self._sensory_pulses["DREAM_ECHO"] = 0.9
                self.record_plus_event("dream_recalled", detail=dream.get("title", "Sonho"))
                self.say(f"🌙 Acordei lembrando de um sonho ({dream.get('title', 'Sonho')}): {dream['story']}", icon="🌙", duration=7.5, ambient=True)
        elif sp["kind"] == "living_anim":
            if hasattr(self.pet, "trigger_anim"):
                self.pet.trigger_anim(sp["anim"], sp.get("duration", 1.8))
        elif sp["kind"] == "interactive_card":
            self.show_interactive_card()
        elif sp["kind"] == "desktop_meme":
            self.bring_desktop_meme(force=False)
        elif sp["kind"] == "desktop_postit":
            self.paste_desktop_postit(force=False)
        elif sp["kind"] == "meme_card":
            spec = self.meme_engine.generate_procedural(
                pet_name=self.nome,
                owner_name=self.owner_name(),
                emotion=self.pet_state.emotion,
                activity=self.activity,
            )
            self.present_meme(spec)
        elif sp["kind"] == "sign_message":
            self.raise_fun_sign()
        elif sp["kind"] == "browser_curiosity":
            self.trigger_browser_curiosity(force=False)
        elif sp["kind"] == "petos_check":
            self.pet_computer_svc.run_app_on_notebook(sp["app"], auto=True)
        elif sp["kind"] == "shop_suggestion":
            nt = f", {self.owner_name()}" if self.owner_name() else ""
            self.say(f"Ei{nt}, temos 40 brinquedos e itens livres na mochila! Bora testar o skate, o drone ou o globo de festa?", icon="🎒", duration=5.5, ambient=True)

    def _on_tts_speaking_changed(self, active: bool):
        self._tts_speaking = bool(active)
        if hasattr(self, "pet"):
            self.pet.speaking = self._tts_speaking
        if hasattr(self, "mic_listener"):
            self.mic_listener.set_suppressed(self._tts_speaking or self._music_playing)

    def _on_music_playing_changed(self, active: bool):
        self._music_playing = bool(active)
        if hasattr(self, "mic_listener"):
            self.mic_listener.set_suppressed(self._tts_speaking or self._music_playing)

    def _on_pet_audio_out_changed(self, active: bool):
        self._tts_speaking_sig.emit(bool(active))

    def _on_mic_utterance(self, pcm_i16, sr: int):
        res = self.stt_service.transcribe_pcm(pcm_i16, sample_rate=sr)
        if not res.get("ok") or not res.get("text"):
            return
        text = str(res["text"]).strip()
        if self.mic_listener.mode == "wake_word" and not matches_wake_word(text, self.nome):
            return
        self.mic_text_ready.emit(text)

    def _on_mic_transcript(self, text: str):
        self._sensory_pulses["MIC_VOICE"] = 1.0
        self.record_plus_event("mic_chat", detail="Conversou pelo microfone")
        parsed_rem = parse_reminder_command(text)
        if parsed_rem is not None:
            rem = self.reminders.add(
                parsed_rem["title"],
                parsed_rem["due_ts"],
                recurrence=parsed_rem["recurrence"],
                interval_min=parsed_rem["interval_min"],
            )
            self.pet.emit_particles("stars", 8)
            self.say(f"Lembrete criado por voz: {rem.title} ({format_due_ptbr(rem.due_ts)})!", icon="⏰", duration=5.5)
            if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_reminders_tab"):
                self.plus_hub._refresh_reminders_tab()
            return
        self.hybrid_cortex.remember_semantic_async(f"Humano disse no microfone: {text}", kind="voice_chat", tags="microfone")
        self.trigger_free_expression_now(user_request=f"O usuário falou no microfone para você: {text}")

    def _on_meme_feedback(self, spec: dict, liked: bool):
        tpl = str(spec.get("template", "classic_meme"))
        self.meme_engine.record_feedback(tpl, liked)
        self._sensory_pulses["MEME_FEEDBACK"] = 1.0 if liked else 0.4
        self.self_identity.reinforce_experience(
            "humor",
            "caos" if tpl in ("motivational_chaos", "bsod_humor") else "sarcasmo",
            valence=0.7 if liked else -0.5,
            neuromodulators=self.brain.neuromodulator_rates(),
            reason=f"Feedback em meme {tpl}",
        )
        self.cognitive.skill_tree.gain("criador_de_memes", 12 if liked else 4)
        self.record_plus_event("meme_sent", detail=f"Feedback meme ({'curtiu' if liked else 'meh'})")
        if liked:
            self.emotion.force("orgulhoso", 3.2, time.monotonic(), PRIORITY["livre"], reason="Você curtiu o meme que ele criou")
            self.pet.emit_particles("hearts", 8)
            self.say("Aêê!! Sabia que você ia curtir esse meme!", icon="😎", duration=4.0)
        else:
            self.emotion.force("envergonhado", 2.8, time.monotonic(), PRIORITY["livre"], reason="Você não curtiu o meme")
            self.say("Haha anotado! Da próxima eu acerto no seu estilo de humor!", icon="😅", duration=4.0)
        self.save_plus_state()

    def present_meme(self, spec: dict):
        if not isinstance(spec, dict) or not self.pet.isVisible() or self.hide_ctl.hidden:
            return
        self.meme_card.present(spec)
        self.meme_card.follow(
            self.pet.body.x,
            self.pet.body.y,
            self.screens(),
            time.monotonic(),
            pet_visible=self.pet.isVisible(),
            hidden_behind=self.hide_ctl.hidden,
        )
        if spec.get("template") in ("pixel_art_canvas", "vector_doodle"):
            self.sketchpad_toy.set_art(
                title=spec.get("title", "Arte do Pet"),
                pixel_grid=spec.get("pixel_grid"),
                primitives=spec.get("primitives"),
            )
            if hasattr(self, "inventory"):
                self.inventory.set_out("sketchpad", True, auto=True)
            self.record_plus_event("art_drawn", detail=spec.get("title", "Desenho"))
        else:
            self.record_plus_event("meme_sent", detail=spec.get("title", "Meme"))
        self.cognitive.skill_tree.gain("criador_de_memes", 8)

    def send_character_meme(self, template: str = "") -> dict:
        spec = self.meme_engine.generate_contextual_meme(
            emotion=self.pet_state.emotion,
            activity=self.activity,
            pet_name=self.nome,
            owner_name=self.owner_name(),
            template=template,
        )
        self.present_meme(spec)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_fun_tab"):
            self.plus_hub._refresh_fun_tab()
        return spec

    def invent_new_meme_now(self, topic_hint: str = "") -> dict:
        spec = self.meme_engine.invent_new_meme(
            pet_name=self.nome,
            owner_name=self.owner_name(),
            emotion=self.pet_state.emotion,
            activity=self.activity,
            topic_hint=topic_hint,
            save_to_catalog=True,
        )
        self.present_meme(spec)
        self.say(f"Acabei de inventar e salvar um meme novo! Agora tenho {self.meme_engine.catalog_count()} memes!", icon="✨", duration=4.5, speak_voice=False)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_fun_tab"):
            self.plus_hub._refresh_fun_tab()
        self.save_plus_state()
        return spec

    def create_custom_meme_now(
        self,
        *,
        top: str,
        bottom: str = "",
        title: str = "",
        template: str = "classic_meme",
        sticker: str = "sparkle",
        image_path: str = "",
    ) -> dict:
        spec = self.meme_engine.create_meme(
            top=top,
            bottom=bottom,
            title=title,
            template=template,
            sticker=sticker,
            image_path=image_path,
            emotion=self.pet_state.emotion,
            pet_name=self.nome,
            owner_name=self.owner_name(),
            created_by="user",
        )
        self.present_meme(spec)
        self.say(f"Adorei! Guardei esse meme novo na minha coleção ({self.meme_engine.catalog_count()} no total)!", icon="🎨", duration=4.5, speak_voice=False)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_fun_tab"):
            self.plus_hub._refresh_fun_tab()
        self.save_plus_state()
        return spec

    def play_with_character_image(self) -> dict | None:
        res = self.meme_engine.pick_play_image(
            emotion=self.pet_state.emotion,
            topic_hint=self.activity,
            pet_name=self.nome,
            owner_name=self.owner_name(),
        )
        if res is None:
            return None
        spec, info = res
        self.present_meme(spec)
        card = build_image_play_card(self.pet_id, info, owner_name=self.owner_name())
        self.show_interactive_card(custom_card=card)
        return {"meme": spec, "card": card}

    def start_character_play(self, category: str | None = None) -> dict | None:
        play = self.meme_engine.pick_play(category=category, owner_name=self.owner_name())
        return self.show_interactive_card(custom_card=play)

    def invent_new_play_now(self) -> dict | None:
        play = self.meme_engine.invent_new_play(owner_name=self.owner_name(), save_to_catalog=True)
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_fun_tab"):
            self.plus_hub._refresh_fun_tab()
        self.save_plus_state()
        return self.show_interactive_card(custom_card=play)

    def create_custom_play_now(
        self,
        title: str,
        question: str,
        options: list[str],
        *,
        category: str = "play_challenge",
        correct: str = "",
    ) -> dict | None:
        play = self.meme_engine.create_custom_play(
            title,
            question,
            options,
            category=category,
            correct=correct,
        )
        if play is None:
            return None
        if self.plus_hub is not None and hasattr(self.plus_hub, "_refresh_fun_tab"):
            self.plus_hub._refresh_fun_tab()
        self.save_plus_state()
        return self.show_interactive_card(custom_card=play)

    def trigger_free_expression_now(self, user_request: str = "", allow_llm: bool = True, user_initiated: bool = True) -> bool:
        direct = bool(user_request) or bool(user_initiated)

        def _emit(intent):
            if not shiboken6.isValid(self):
                return
            if isinstance(intent, dict) and direct:
                intent = dict(intent, _user_initiated=True)
            self.free_intent_ready.emit(intent)

        return self.hybrid_cortex.generate_free_expression_async(
            _emit,
            pet_name=self.nome,
            pet_id=self.pet_id,
            owner_name=self.owner_name(),
            emotion=self.pet_state.emotion,
            activity=self.activity,
            user_request=user_request,
            allow_llm=allow_llm,
        )

    def _on_module_forged(self, res: dict):
        if not isinstance(res, dict) or not res.get("ok"):
            return
        meta = res.get("meta") or {}
        title = str(meta.get("title") or "Novo Módulo")
        desc = str(meta.get("description") or "")
        self.cognitive.forged_modules_count = len(self.module_forge.modules)
        self.cognitive.autobiography.record(
            f"Módulo criado: {title}",
            desc,
            emotion="inspirado",
            tag="forge",
        )
        self.record_plus_event("module_forged", detail=title)
        self.say(f"Escrevi e ativei meu novo módulo: '{title}'!", icon="🧠", duration=5.5)
        self.save_plus_state()
        if self.plus_hub is not None and self.plus_hub.isVisible() and hasattr(self.plus_hub, "_refresh_brain_tab"):
            try:
                self.plus_hub._refresh_brain_tab()
            except Exception:
                pass

    def forge_module_now(self, goal_hint: str = "", allow_llm: bool = True) -> dict:
        res = self.hybrid_cortex.forge_autonomous_module(
            pet_name=self.nome,
            goal_hint=goal_hint,
            allow_llm=allow_llm,
        )
        if res.get("ok"):
            if threading.current_thread() is threading.main_thread():
                self._on_module_forged(res)
            else:
                self.module_forged_ready.emit(res)
        return res

    def forge_module_async(self, goal_hint: str = "", allow_llm: bool = True):
        if getattr(self, "wiping", False):
            return

        def _worker():
            try:
                if getattr(self, "wiping", False):
                    return
                res = self.hybrid_cortex.forge_autonomous_module(
                    pet_name=self.nome,
                    goal_hint=goal_hint,
                    allow_llm=allow_llm,
                )
                if getattr(self, "wiping", False):
                    return
                if isinstance(res, dict) and shiboken6.isValid(self):
                    self.module_forged_ready.emit(res)
            except Exception as err:
                log(f"[forge] erro ao criar módulo em segundo plano: {err}")

        threading.Thread(target=_worker, name="PawMindForge", daemon=True).start()

    def execute_free_intent(self, intent: dict, *, _depth: int = 0):
        if not isinstance(intent, dict) or _depth > 2:
            return
        act = str(intent.get("action") or "")
        em = str(intent.get("emotion") or self.pet_state.emotion)
        delivery = str(intent.get("delivery") or "normal")
        text = str(intent.get("text") or "").strip()
        is_direct = bool(intent.get("_user_initiated", False))
        now = time.monotonic()
        if not is_direct and self.is_awaiting_user_response(now):
            return
        if not is_direct and act == "speak_free" and not self._can_speak_ambient(now):
            return

        if em in (
            "feliz", "contente", "observando", "curioso", "bravo", "triste", "assustado", "dramatico",
            "apaixonado", "empolgado", "sarcastico", "entediado", "orgulhoso", "confuso",
            "envergonhado", "inspirado", "travesso",
        ):
            self.emotion.force(em, 5.5, now, PRIORITY["livre"], reason=f"Expressão livre ({act})")
            self.record_plus_event("emotion_expressed", detail=em)

        self._sensory_pulses["AGENCY_DRIVE"] = 0.85
        self.record_plus_event("free_expression", detail=f"Expressão livre: {act}")
        if text:
            self.hybrid_cortex.remember_semantic_async(
                f"{self.nome} ({act}): {text}",
                kind="free_expr",
                tags=act,
                on_done=lambda _rid: setattr(
                    self.cognitive,
                    "vector_memories_count",
                    int(self.vector_memory.stats().get("count", 0)),
                ),
            )

        if act == "compose_combo":
            if _depth >= 2:
                return
            for sub in list(intent.get("steps") or [])[:3]:
                if isinstance(sub, dict) and is_direct:
                    sub = dict(sub, _user_initiated=True)
                self.execute_free_intent(sub, _depth=_depth + 1)
            return
        if act == "speak_free":
            if text:
                self.say(text, icon="💬", duration=6.0, speak_voice=True, delivery=delivery, emotion_override=em, ambient=(not is_direct))
        elif act == "send_meme":
            spec = intent.get("meme_spec")
            if not isinstance(spec, dict):
                spec = self.meme_engine.build_spec(
                    template=str(intent.get("template", "classic_meme")),
                    title=str(intent.get("title", f"Meme de {self.nome}")),
                    top=str(intent.get("top", text)),
                    bottom=str(intent.get("bottom", "")),
                    sticker=str(intent.get("sticker", "sparkle")),
                    bars=intent.get("bars"),
                    emotion=em,
                    pet_name=self.nome,
                )
            self.present_meme(spec)
            if text:
                self.say(text, icon="🎨", duration=5.0, speak_voice=True, delivery=delivery, emotion_override=em, ambient=(not is_direct))
        elif act == "draw_image":
            spec = self.meme_engine.build_spec(
                template="pixel_art_canvas" if intent.get("pixel_grid") else "vector_doodle",
                title=str(intent.get("title", f"Desenho de {self.nome}")),
                bottom=str(intent.get("bottom", text or "Desenhei isso ao vivo!")),
                sticker="art",
                pixel_grid=intent.get("pixel_grid"),
                primitives=intent.get("primitives") or [
                    {"kind": "circle", "x": 0.5, "y": 0.45, "r": 0.25, "color": "#00e5ff", "fill": False},
                    {"kind": "circle", "x": 0.42, "y": 0.42, "r": 0.05, "color": "#ffd54f", "fill": True},
                    {"kind": "circle", "x": 0.58, "y": 0.42, "r": 0.05, "color": "#ffd54f", "fill": True},
                ],
                emotion="inspirado",
                pet_name=self.nome,
            )
            self.present_meme(spec)
            self.say(spec["bottom"], icon="🖌️", duration=5.0, speak_voice=True, delivery=delivery, emotion_override="inspirado", ambient=(not is_direct))
        elif act == "raise_sign":
            stxt = str(intent.get("sign_text") or text or "Olha meu cartaz!").strip()[:72] or "Olha meu cartaz!"
            from .world.cartazes import criar_cartaz
            sign = criar_cartaz({"texto": stxt, "estilo": "free", "bandeira": bool(intent.get("banner", False)), "escala": 1.0})
            if hasattr(self.mischief, "spawn_custom"):
                self.mischief.spawn_custom(
                    sign,
                    self.pet.body.x,
                    self.pet.body.y - 60,
                    bounds=self.current_screen_bounds(),
                    screens=self.screens(),
                )
            self.say(f"🪧 {stxt}", icon="🪧", duration=5.5, speak_voice=True, delivery=delivery, emotion_override=em, ambient=(not is_direct))
        elif act == "create_interaction":
            card = intent.get("card")
            if isinstance(card, dict) and not self.interactive_card.isVisible():
                self.show_interactive_card(custom_card=card)
                if text and (is_direct or self._can_speak_ambient(now)):
                    self.voice_engine.speak(text, emotion=em, delivery=delivery)
        elif act == "play_or_compose":
            if not is_direct and self.is_external_audio_playing():
                self.pet.start_dance(3.5)
                self.pet.emit_particles("notes", 5)
                if text:
                    self.say("Já tá tocando som bom aí — vou só dançar no ritmo!", icon="🎵", duration=4.2, speak_voice=False, ambient=True)
                return
            style = str(intent.get("style") or "lofi")
            res = self.music_player.play_composed(style=style, mood=em, title=str(intent.get("title", "")))
            self._sensory_pulses["MUSIC_PLAYING"] = 1.0
            self.cognitive.skill_tree.gain("critico_musical", 10)
            self.record_plus_event("music_played", detail=res.get("title", style))
            self.pet.start_dance(min(5.0, float(res.get("duration_s", 4.0))))
            self.say(text or f"Soltei minha música '{res.get('title')}'!", icon="🎵", duration=4.8, speak_voice=False, ambient=(not is_direct))
        elif act == "use_toy":
            toy = str(intent.get("toy") or "bubble_wand")
            self.inventory_ctl.request_take(toy, auto=True, announce=is_direct)
            if text and (is_direct or self._can_speak_ambient(now)):
                self.voice_engine.speak(text, emotion=em, delivery=delivery)
        elif act == "forge_module":
            self.forge_module_async(goal_hint=text)

    def say(
        self,
        text: str,
        icon: str = "",
        duration: float = 5.5,
        action_url: str = "",
        action_label: str = "",
        speak_voice: bool = True,
        delivery: str = "normal",
        emotion_override: str = "",
        ambient: bool = False,
        expects_reply: bool = False,
    ):
        if not text or not self.perms.get("balao_fala", True):
            return
        if not self.pet.isVisible() or self.hide_ctl.hidden:
            return
        now = time.monotonic()
        if ambient:
            if not self._can_speak_ambient(now):
                return
            self._last_ambient_speech_t = now
        self._last_any_speech_t = now
        self._bubble_expects_reply = bool(expects_reply or (not ambient and "?" in str(text)))
        self.speech_bubble.say(
            text,
            self.pet.aparencia.moldura,
            icon=icon,
            duration=duration,
            action_url=action_url,
            action_label=action_label,
        )
        self.speech_bubble.follow(
            self.pet.body.x,
            self.pet.body.y,
            self.screens(),
            now,
            pet_visible=self.pet.isVisible(),
            hidden_behind=self.hide_ctl.hidden,
        )
        if speak_voice and hasattr(self, "voice_engine") and self.voice_engine.enabled:
            em = emotion_override or self.pet_state.emotion
            ok_v = self.voice_engine.speak(text, emotion=em, delivery=delivery, priority=(not ambient))
            if ok_v:
                self.record_plus_event("voice_spoken", detail=f"Voz ({em}/{delivery})")
                if delivery in ("whisper", "shout"):
                    self.record_plus_event("voice_dynamic", detail=f"Voz dinâmica ({delivery})")

    def set_hd_art(self, enabled: bool):
        flag = bool(enabled)
        self.pet.hd_art_enabled = flag
        self.pet.update()
        if self.duo.active and self.duo.window is not None:
            self.duo.window.hd_art_enabled = flag
            self.duo.window.update()
        self.plus_prefs["hd_art"] = flag
        self.save_plus_state()

    def _exclude_hwnds(self) -> set[int]:
        return self.window_reg.exclude_hwnds()

    def media_state(self) -> dict:
        return self.media_vision.media_state()

    def comment_current_media(self, force: bool = False) -> dict | None:
        return self.media_vision.comment_current_media(force=force)

    def inspect_screen_now(self, use_ai: bool | None = None, silent_if_unchanged: bool = False) -> dict:
        return self.media_vision.inspect_screen_now(use_ai=use_ai, silent_if_unchanged=silent_if_unchanged)

    def toggle_hide_behind(self) -> bool:
        res = self.hide_ctl.toggle_manual(
            time.monotonic(),
            int(self.pet.winId()),
            self.pet.body,
            self.current_screen_bounds(),
            self._exclude_hwnds(),
            infos=self.monitor_infos(),
        )
        if res and res["action"] == "entered":
            self.cognitive.observe_hide_behind(res.get("app", ""))
            self.speech_bubble.hide()
            return True
        if res and res["action"] == "exited":
            self.ensure_overlays_on_top(force=True)
            self.say("Voltei pra frente! Tava só espiando!", icon="👀", duration=3.5)
        return False

    def ensure_overlays_on_top(self, force: bool = False):
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            return
        if not self.pet.isVisible() or self._congelado():
            return
        now = time.monotonic()
        if not force and (now - self._last_overlay_z_t) < 1.5:
            return
        self._last_overlay_z_t = now
        excl = self._exclude_hwnds()
        for hwnd in self.window_reg.overlay_hwnds():
            ensure_always_on_top(hwnd, force=force, exclude_hwnds=excl)
        if not self.hide_ctl.hidden:
            self.hide_ctl._last_top_guard = now

    def bring_to_front(self):
        now = time.monotonic()
        if self.hidden:
            self.hidden = False
            self.update_visibility()
        if self.hide_ctl.hidden:
            self.hide_ctl.exit_hide(now, int(self.pet.winId()), self.pet.body, hop=False)
        self.ensure_overlays_on_top(force=True)
        self.pet.update()

    def set_mobility_mode(self, mode: str) -> str:
        norm = normalize_mobility_mode(mode)
        self.behavior.mobility_mode = norm
        self.behavior.next_roam = min(self.behavior.next_roam, time.monotonic() + 0.4)
        self.plus_prefs["mobility_mode"] = norm
        self.save_plus_state()
        return norm

    def has_jetpack(self) -> bool:
        return "jetpack" in dict(self.pet.aparencia.acessorios)

    def toggle_jetpack(self, equip: bool | None = None, *, launch: bool = False, announce: bool = True) -> bool:
        ap = aparencia_para_dict(self.pet.aparencia)
        accs = dict(ap.get("acessorios", {}))
        currently = "jetpack" in accs
        want = (not currently) if equip is None else bool(equip)
        if want:
            accs["jetpack"] = accs.get("jetpack") or "#546e7a"
        else:
            accs.pop("jetpack", None)
            self.jetpack.stop(time.monotonic(), self.pet.body, cooldown=2.0)
            self.pet.jetpack_thrust = 0.0
            self.pet.jetpack_boost = 0.0
            self.pet.jetpack_flare = False
        ap["acessorios"] = accs
        self.apply_custom_appearance(ap)
        if hasattr(self, "inventory"):
            self.inventory.set_out("jetpack", want, auto=False)
        if want:
            self.sound.play("care")
            if launch and not self.castigo.dentro:
                self.trigger_jetpack_flight(auto_equip=False)
            elif announce:
                self.say("Jetpack equipado! Hora de testar as turbinas!", icon="🚀", duration=4.5)
        elif announce:
            self.say("Guardei o Jetpack por enquanto.", icon="🎒", duration=3.2)
        return want

    def trigger_jetpack_flight(
        self,
        auto_equip: bool = True,
        preferred_mode: str | None = None,
    ) -> dict | None:
        if self.castigo.dentro:
            return None
        if not self.has_jetpack():
            if not auto_equip:
                return None
            self.toggle_jetpack(True, launch=False, announce=False)
        now = time.monotonic()
        if self.jetpack.flying and preferred_mode is None:
            if self.jetpack.trigger_boost(now, duration=1.45):
                self.pet.jetpack_boost = self.jetpack.boost
                self.pet.emit_jetpack_exhaust(self.jetpack.thrust, boost=1.0, flare=False)
                self.sound.play("jetpack_boost")
                self.say("Afterburner turbo acionado! Segura essa velocidade!", icon="⚡", duration=3.5)
                return {"action": "boost", "mode": self.jetpack.mode, "fuel": self.jetpack.fuel}
        if self.asleep:
            self.sleep.wake(startled=False)
        if self.hide_ctl.hidden:
            self.hide_ctl.exit_hide(now, int(self.pet.winId()), self.pet.body, hop=False)
        if self.mesa.sentado or self.mesa.approaching:
            self.mesa.levantar_arrancado(now)
            self.pet_state.at_desk = False
            self.pet_state.going_to_desk = False
            self.pet_state.desk_top = None
            self.pet_computer_svc.cancel_pending_actions()
        self.pet.clear_drama()
        ev = self.jetpack.trigger_flight(
            now,
            self.pet.body,
            self.current_screen_bounds(),
            screens=self.screens(),
            platforms=self.platforms,
            cursor=cursor_pos(),
            mobility_mode=self.behavior.mobility_mode,
            manual=True,
            preferred_mode=preferred_mode,
        )
        self.hide_ctl.ensure_front(now, int(self.pet.winId()), force=True)
        self.pet.jetpack_thrust = self.jetpack.thrust
        self.pet.jetpack_boost = self.jetpack.boost
        self.pet.jetpack_fuel = self.jetpack.fuel
        self.pet.jetpack_flare = False
        self.pet.emit_jetpack_exhaust(self.jetpack.thrust, boost=self.jetpack.boost, flare=False)
        self.sound.play("jetpack")
        self.emotion.force("feliz", 3.5, now, PRIORITY["carinho"], reason="Voando animado com o Jetpack")
        self.record_plus_event("jetpack_flight", detail=f"Voo de Jetpack ({ev['mode']})")
        self.cognitive.observe_interaction("jetpack_flight", reward=0.65)
        self.say(ev["comment"], icon="🚀", duration=4.5)
        return ev

    def periodic_evolve(self, *, sync: bool = False) -> dict:
        if self._congelado():
            return {}
        if self.neural_worker.active and not sync:
            def _on_evolved(res):
                if isinstance(res, dict) and self.debugging():
                    log(f"[evolução] ciclo #{res.get('evolution_cycles')} · QI {res.get('iq')} · DNA {res.get('dna')}")
                if not getattr(self, "wiping", False) and not getattr(self, "_quitting", False) and shiboken6.isValid(self):
                    QTimer.singleShot(0, self, self.save_async)

            self.neural_worker.enqueue_call(
                lambda: self.cognitive.periodic_evolve(self.brain, elapsed_min=EVOLVE_EVERY_MS / 60_000.0),
                on_done=_on_evolved,
            )
            return {}
        res = self.neural_worker.sync_call(
            lambda: self.cognitive.periodic_evolve(self.brain, elapsed_min=EVOLVE_EVERY_MS / 60_000.0)
        )
        self.save_async()
        if self.debugging():
            log(f"[evolução] ciclo #{res['evolution_cycles']} · QI {res['iq']} · DNA {res['dna']}")
        return res

    def audio_state(self) -> dict:
        return self.media_vision.audio_state()

    def refresh_audio_outputs(self):
        self.media_vision.refresh_audio_outputs()

    def set_audio_prefs(self, sensitivity=None, dance_react=None, selected_ids="KEEP"):
        self.media_vision.set_audio_prefs(
            sensitivity=sensitivity,
            dance_react=dance_react,
            selected_ids=selected_ids,
        )

    def screens(self):
        return self.screen_svc.screens()

    def monitor_infos(self):
        return self.screen_svc.monitor_infos()

    def current_screen_index(self, x=None, y=None):
        return self.screen_svc.current_screen_index(x, y)

    def current_screen_bounds(self, x=None, y=None):
        return self.screen_svc.current_screen_bounds(x, y)

    def bounds(self):
        return self.screen_svc.bounds()

    def _move_pet_via_portal(self, x, y, dst_idx=None):
        self.screen_svc.move_pet_via_portal(x, y, dst_idx=dst_idx)

    def send_to_screen(self, screen_idx: int, instant: bool = False) -> bool:
        return self.screen_svc.send_to_screen(screen_idx, instant=instant)

    def cycle_screen(self, instant: bool = False) -> bool:
        return self.screen_svc.cycle_screen(instant=instant)

    def summon_to_cursor_screen(self, instant: bool = False) -> bool:
        return self.screen_svc.summon_to_cursor_screen(instant=instant)

    def _on_screens_changed(self, *_args):
        self.screen_svc.rescue_entities(invalidate=True)

    def scan_windows(self):
        self.window_reg.scan_windows()


    def sense(self):
        if self._congelado():
            return
        self.idle_seconds = senses.get_idle_seconds()
        app = senses.get_active_app()
        self.activity = senses.detect_activity(app, self.idle_seconds, self.prof["away_after"])
        events = self.tracker.observe(app, self.activity)
        self.senses.on_events(events)
        for event in events:
            if event == "APP_CHANGED":
                self.drives.stimulate("app")
            elif event in ("ACTIVITY_CHANGED", "USER_RETURNED"):
                self.drives.stimulate("novelty")
        if self.perms["rotina"]:
            self.timeline.observe(
                self.activity, self.idle_seconds, events, self.tracker.session_seconds, self.keyboard_active
            )
            now_mono = time.monotonic()
            if now_mono - self._last_routine_obs >= 60.0:
                self._last_routine_obs = now_mono
                cat_map = {
                    "PROGRAMMING": "trabalho",
                    "DESIGNING": "trabalho",
                    "GAMING": "jogo",
                    "MUSIC": "musica",
                    "MEDIA": "musica",
                    "SOCIAL": "social",
                    "BROWSING": "navegador",
                    "AWAY": "ocioso",
                }
                cat = cat_map.get(self.activity, "livre")
                if cat == "livre" and self._audio_state.get("groove", 0.0) >= 0.45:
                    cat = "musica"
                self.cognitive.observe_routine(cat)
                if self.cognitive._last_surprise >= 0.65:
                    self._sensory_pulses["SURPRISE"] = max(self._sensory_pulses["SURPRISE"], self.cognitive._last_surprise)
                    if hasattr(self.pet, "trigger_anim") and not self.asleep:
                        self.pet.trigger_anim("curious_tilt", 1.8)
                expected, conf = self.cognitive.predict_routine()
                if expected == cat and conf >= 0.5:
                    self._sensory_pulses["ROTINA"] = max(self._sensory_pulses["ROTINA"], 0.7)
        if "USER_RETURNED" in events and not self.asleep:
            self._sensory_pulses["SOCIAL_CHAT"] = 0.85
            if hasattr(self.pet, "trigger_anim"):
                self.pet.trigger_anim("wave_hello", 2.0)
            oname = self.owner_name()
            greet = f"E aí, {oname}! Bom te ver de volta!" if oname else "E aí! Bom te ver de volta!"
            self.say(greet, icon="👋", duration=4.5)
        if self.perms.get("identificar_midia", True) and not self.asleep:
            self.comment_current_media(force=False)
        now_s = time.monotonic()
        if "APP_CHANGED" in events and self.perms.get("visao_tela_local", True):
            self._pending_app_vision_t = now_s + 3.5
        want_app_vision = self._pending_app_vision_t > 0.0 and now_s >= self._pending_app_vision_t
        if (
            self.perms.get("visao_tela_local", True)
            and not self.asleep
            and not self.fullscreen
            and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
            and ((now_s - self._last_local_vision_t) >= 35.0 or want_app_vision)
        ):
            self._last_local_vision_t = now_s
            self._pending_app_vision_t = 0.0
            self.inspect_screen_now(use_ai=False, silent_if_unchanged=True)
        ai_vis_min = max(1, int(self.plus_prefs.get("vision_ai_interval_min", 5) or 5))
        if (
            self.perms.get("visao_ia_tela", False)
            and not self.asleep
            and not self.fullscreen
            and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
            and (now_s - self._last_ai_vision_t) >= ai_vis_min * 60.0
        ):
            self._last_ai_vision_t = now_s
            self.inspect_screen_now(use_ai=True, silent_if_unchanged=True)
        auto_sb = int(self.plus_prefs.get("standby_ocioso_min", 0) or 0)
        media_active = self.media_tracker.current.get("kind", "none") != "none"
        if (
            auto_sb > 0
            and not self.fullscreen
            and not media_active
            and self.idle_seconds >= auto_sb * 60.0
            and self.standby_window is None
            and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
        ):
            self.open_standby()
        if (
            self.perms.get("lockscreen_auto")
            and time.monotonic() - self._last_lockscreen_sync >= 900.0
            and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
        ):
            self._last_lockscreen_sync = time.monotonic()
            self.update_lockscreen_wallpaper(apply_os=True, async_apply=True)
        if "APP_CHANGED" in events:
            infos = self.monitor_infos()
            rect = senses.foreground_rect(infos[0]["dpr"])
            if rect:
                fl, ft, fr, fb = physical_to_logical_rect(rect, infos)
                self.behavior.look_at((fl + fr) / 2.0, (ft + fb) / 2.0, time.monotonic())
        fullscreen = senses.is_fullscreen()
        fs_changed = fullscreen != self.fullscreen
        if fs_changed:
            self.fullscreen = fullscreen
            self.update_visibility()
        fg_hwnd = get_foreground_hwnd()
        excl = self._exclude_hwnds()
        fg_changed = bool(fg_hwnd and fg_hwnd != self._last_fg_hwnd and fg_hwnd not in excl)
        if fg_hwnd:
            self._last_fg_hwnd = fg_hwnd
        if fg_changed or ("APP_CHANGED" in events) or fs_changed:
            self.ensure_overlays_on_top(force=True)
        else:
            self.ensure_overlays_on_top(force=False)
        self.pet_computer_svc.tick_periodic(time.monotonic())
        if self.perms.get("lembretes_ativos", True):
            for due_rem in self.reminders.pop_due():
                self.fire_reminder_alert(due_rem)
        nudge = self.assistant_director.tick(
            time.monotonic(),
            activity=self.activity,
            owner_name=self.owner_name(),
            pet_id=self.pet_id,
            asleep=self.asleep,
            fullscreen=self.fullscreen,
        )
        if nudge and self.pet.isVisible() and not self.hide_ctl.hidden:
            self.say(nudge["text"], icon=nudge.get("icon", "📋"), duration=6.5)

    def think(self):
        if self._congelado():
            return
        now = time.monotonic()
        dt = min(MAX_DT, max(0.0, now - self._ultimo_think)) if self._ultimo_think is not None else 0.1
        self._ultimo_think = now
        st = self.pet_state
        body = self.pet.body
        caressing = self.perms["carinho"] and self.pet.isVisible() and st.caressing(now)

        idle = senses.get_idle_seconds()
        cursor = cursor_pos()
        if abs(cursor[0] - self.last_cursor[0]) + abs(cursor[1] - self.last_cursor[1]) > 2:
            self.mouse_moved_at = now
        self.last_cursor = cursor
        mouse_moving = now - self.mouse_moved_at < MOUSE_QUIET
        self.keyboard_active = idle < 0.3 and not mouse_moving and not caressing

        moving = min(1.0, abs(body.vx) / 200.0 + (0.0 if body.grounded else 1.0))
        self.drives.update(dt, self.prof, self.asleep, moving, self.emotion.arousal,
                           self.activity == "AWAY", engaged=self.activity in ("PROGRAMMING", "DESIGNING"),
                           preso=self.castigo.dentro, visitado=self.castigo.visita > 0.5)
        self.care.tick(dt)
        self.castigo.tick_lento(dt)
        if caressing:
            self.pet.clear_drama()
            self.drives.stimulate("caress", dt)
            self.drives.touched("caress", dt)
            self.memory.on_interaction()
            self.cognitive.observe_interaction("caress", reward=0.2 * dt)
            if int(now * 2) != getattr(self, "_last_caress_fx", -1):
                self._last_caress_fx = int(now * 2)
                self.pet.emit_particles("hearts", 2)

        intensities = self.senses.update(
            self.activity,
            idle,
            self.drives.channels(),
            caressing,
            mouse_moving,
            audio_level=self._audio_state.get("level", 0.0) if self.perms.get("ouvir_audio", True) else 0.0,
            audio_beat=self._audio_state.get("beat", 0.0) if self.perms.get("ouvir_audio", True) else 0.0,
        )
        dist = math.hypot(cursor[0] - body.x, cursor[1] - body.y)
        approaching = (self.prev_pet_dist is not None and dist < 220
                       and dt > 0 and (self.prev_pet_dist - dist) / dt > 500)
        self.prev_pet_dist = dist
        self.conditioning.set_cue("PRESS", st.pressing, now)
        self.conditioning.set_cue("APPROACH", approaching, now)
        self.conditioning.set_cue("PLACA", self.castigo.perto_da_placa(body), now)
        self.conditioning.tick(now)
        intensities["ANTICIPATE"] = self.conditioning.strength()
        intensities["ANTECIPA_PLACA"] = self.conditioning.strength(cues=("PLACA",))
        ball_xy = (self.ball.body.x, self.ball.body.y)
        taken, near = self.toy_tracker.update(ball_xy, (body.x, body.y), self.ball.handled_by_user(now))
        if taken and self.perms["bolinha"] and not self.ball_stored:
            self.senses.kick("TOY_TAKEN", 0.9)
        intensities["TOY_NEAR"] = near if self.perms["bolinha"] and not self.ball_stored else 0.0
        intensities["PEDIDO"] = self.mesa.intensidade_pedido(now)
        intensities.update(self.castigo.sinais(body))
        intensities["RECUSA"] = self.pulso_recusa
        self.pulso_recusa = 0.0
        hour_now = datetime.now().hour
        in_castigo = bool(self.castigo.dentro or self.castigo.entrada_pendente is not None or self.castigo.perto_da_placa(body))
        intensities["MADRUGADA"] = 0.75 if (0 <= hour_now <= 5 and not in_castigo) else 0.0
        intensities["CIRCADIAN_NIGHT"] = 0.0 if in_castigo else (0.75 if (hour_now >= 22 or hour_now <= 5) else (0.25 if hour_now >= 20 else 0.0))
        wellness = max(0.0, min(1.0, 1.0 - 0.5 * (self.care.hunger + self.care.illness)))
        intensities["CARE_WELLNESS"] = 0.0 if in_castigo else round(wellness * 0.28, 3)
        intensities["BOND_WARMTH"] = 0.85 if caressing else 0.0
        intensities["STRESS_LOAD"] = max(0.0, min(1.0, self.protest.grievance * 0.65))
        om_state = getattr(getattr(self.cognitive, "owner_model", None), "state", "relaxado")
        intensities["OWNER_FOCUS"] = 0.45 if om_state == "focado" else 0.0
        intensities["OWNER_STRESS"] = 0.55 if om_state == "estressado" else 0.0
        intensities["OWNER_RELAXED"] = 0.14 if (om_state in ("relaxado", "interativo") and self.protest.stage == 0 and not in_castigo) else 0.0
        intensities["GOAL_DRIVE"] = 0.18 if (getattr(getattr(self.cognitive, "goal_stack", None), "active", None) and not in_castigo) else 0.0
        mc_load = float(getattr(getattr(self.cognitive, "metacognition", None), "cognitive_load", 0.2))
        intensities["METACOG_DOUBT"] = max(0.0, min(1.0, (mc_load - 0.35) * 0.85))
        intensities["CURIOSITY_PEAK"] = max(0.0, min(1.0, float(self.cognitive._last_surprise or 0.0)))
        intensities["PLAY_RUSH"] = 0.75 if (self.activity == "GAMING" or self.pet.is_cursor_chasing(now)) else 0.0
        if self.pet.weather_fx in ("rain", "storm", "hot", "cold"):
            intensities["WEATHER_MOOD"] = 0.65
        any_game = bool(
            (self.brick_game and self.brick_game.isVisible())
            or (self.slingshot_game and self.slingshot_game.isVisible())
            or (self.bughunt_game and self.bughunt_game.isVisible())
        )
        if any_game:
            self._sensory_pulses["JOGO_ATIVO"] = 0.85
        for p_key in list(self._sensory_pulses.keys()):
            val = float(self._sensory_pulses[p_key])
            if not (in_castigo and p_key in ("CONQUISTA", "HUMOR", "CREATIVE", "PLAY_RUSH")):
                if p_key in intensities:
                    intensities[p_key] = max(float(intensities[p_key]), max(0.0, min(1.0, val)))
                else:
                    intensities[p_key] = max(0.0, min(1.0, val))
            self._sensory_pulses[p_key] = max(0.0, val - dt * 0.35)

        reward = 0.0
        if self.perms["carinho"]:
            if caressing:
                reward += CARESS_REWARD
            if not self.protest.stage and self.mischief_ctl.penalty_active(now):
                reward += DISMISS_PENALTY
        reward += self.castigo.punicao(now)

        if self.neural_worker.active:
            max_step = 72 if (self.asleep or self.idle_seconds > 12.0) else 120
            step_ms = min(max_step, max(16, round(dt * 1000)))
            self.neural_worker.submit(intensities, step_ms, reward, dt, self.prof["learn_rate"])
            motor = self.brain.motor_activity()
        else:
            total_ms = min(1000, max(1, round(dt * 1000)))
            while total_ms > 0:
                chunk = min(100, total_ms)
                self.brain.stimulate(intensities)
                self.brain.step(chunk)
                total_ms -= chunk
            self.brain.learn(reward, dt, self.prof["learn_rate"])
            motor = self.brain.motor_activity()

        self.intensities = intensities
        self._last_motor_activity = motor
        st.tone.update(motor, dt)
        self._tick_autonomy(now, motor)

        change = self.protest_ctl.tick(dt, st.tone, self.prof, caressing, now)
        if change:
            self.protest_ctl.on_stage(*change)
            if change[0] >= 1 and change[1] == 0:
                self.record_plus_event("protest_calmed", detail="Protesto acalmado")
        sad_change = self.sad_ctl.tick(dt, st.tone, self.prof, caressing, now,
                                       self.drives.channels()["LONELY"])
        if sad_change:
            self.sad_ctl.on_stage(*sad_change)
            if sad_change[0] >= 1 and sad_change[1] == 0:
                self.record_plus_event("protest_calmed", detail="Tristeza aliviada")
        if self.asleep:
            st.protest_stage = 0
        elif self.protest.stage:
            st.protest_stage = self.protest.stage
        else:
            st.protest_stage = 3 if self.sad.stage >= 2 else 0
        if self.poke_probe and now >= self.poke_probe[0]:
            self.poke_reflex(motor["CHEER"] - self.poke_probe[1])

        if self.in_flight:
            if body.grounded:
                self.in_flight = False
            else:
                rates = self.brain.pool_rates()
                reflex, hz = max(
                    (("feliz", rates["PLAYFUL"]), ("assustado", rates["ALERT"]), ("bravo", rates["FRUSTRATION"])),
                    key=lambda item: item[1],
                )
                if hz < REFLEX_MIN_HZ:
                    reflex = "feliz"
                self.emotion.force(reflex, 0.3, now, PRIORITY["voo"], reason=f"Reflexo durante voo ({reflex})")
        if caressing:
            self.emotion.force("contente", 0.6, now, PRIORITY["carinho"], reason="Recebendo carinho agora")
            self.timeline.note_interaction(dt)
            self.drives.touched("caress", dt * 0.4)
            self.sad.relieve(0.18 * dt)

        self.sleep.tick(now, body, self.in_flight, self.protest.stage, self.behavior.mission)
        if self.asleep and not self._was_asleep:
            self._was_asleep = True
            mood_now = self.pet_state.emotion
            if self.neural_worker.active:
                self.neural_worker.enqueue_call(
                    lambda: self.cognitive.consolidate_sleep(self.brain, mood_label=mood_now)
                )
            else:
                self.neural_worker.sync_call(
                    lambda: self.cognitive.consolidate_sleep(self.brain, mood_label=mood_now)
                )
            self.record_plus_event("sleep_consolidate", detail="Consolidação sináptica e sonho v6")
            self.record_plus_event("dream_recalled", detail="Sonho gerado no descanso")
        elif not self.asleep:
            if self._was_asleep and hasattr(self.pet, "trigger_anim"):
                self.pet.trigger_anim("stretch_yawn", 2.2)
            self._was_asleep = False

        nm_rates = self.brain.neuromodulator_rates() if hasattr(self.brain, "neuromodulator_rates") else None
        emotion = self.emotion.update(motor, dt, self.prof, neuromodulators=nm_rates)
        if not caressing and self.protest.stage >= 2 and not self.asleep:
            self.emotion.force("bravo", 0.3, now, PRIORITY["protesto"], reason=f"Protesto de raiva ativo (estágio {self.protest.stage})")
            emotion = self.emotion.update(motor, 0.0, self.prof, neuromodulators=nm_rates)
        elif not caressing and self.sad.stage >= 2 and not self.asleep:
            self.emotion.force("triste", 0.3, now, PRIORITY["protesto"], reason=f"Saudade/tristeza acumulada (estágio {self.sad.stage})")
            emotion = self.emotion.update(motor, 0.0, self.prof, neuromodulators=nm_rates)
        if (now - self._last_vram_eval_t) >= 8.0:
            self._last_vram_eval_t = now
            active_proc = ""
            try:
                active_proc = senses.get_active_app()
            except Exception:
                active_proc = ""
            self.active_process = active_proc
            if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
                snap_v = self.vram_orchestrator.evaluate(
                    fullscreen=self.fullscreen,
                    activity=self.activity,
                    active_process=active_proc,
                    now=now,
                )
                if snap_v.get("gpu_active"):
                    self.record_plus_event("cuda_active", detail="CUDA Extremo ativo")
            else:
                self.vram_orchestrator.evaluate_async(
                    fullscreen=self.fullscreen,
                    activity=self.activity,
                    active_process=active_proc,
                )
                snap_v = self.vram_orchestrator.snapshot_fast()
                if snap_v.get("gpu_active"):
                    self.record_plus_event("cuda_active", detail="CUDA Extremo ativo")
        if hasattr(self, "mic_listener") and self.mic_listener.enabled:
            ms = self.mic_listener.snapshot()
            if ms.get("voice_active"):
                self._sensory_pulses["MIC_VOICE"] = max(self._sensory_pulses["MIC_VOICE"], 0.85)
                self._sensory_pulses["MIC_ENERGY"] = max(self._sensory_pulses["MIC_ENERGY"], float(ms.get("energy", 0.0)))
        if hasattr(self, "music_player") and self.music_player.playing:
            self._sensory_pulses["MUSIC_PLAYING"] = max(self._sensory_pulses["MUSIC_PLAYING"], 0.75)
        self.timeline.note_emotion(emotion, dt)
        self.festa.tick(now, motor, emotion, self.pet.body, self._pode_soltar_fogo(), dt)
        self._atualizar_mesa(now)
        self.memory.tick(now, self.prof["episode_ok"], self.prof["episode_window"])
        st.emotion = emotion
        self.behavior.on_emotion(emotion, time.monotonic())
        if self.duo.active:
            self.duo.think(
                dt,
                body,
                emotion,
                now,
                screens=self.screens(),
                audio_level=self._audio_state.get("level", 0.0) if self.perms.get("ouvir_audio", True) else 0.0,
                audio_beat=self._audio_state.get("beat", 0.0) if self.perms.get("ouvir_audio", True) else 0.0,
                audio_groove=self._audio_state.get("groove", 0.0) if self.perms.get("ouvir_audio", True) else 0.0,
            )
        self._adapt_think_rate()

    def _adapt_think_rate(self):
        tt = getattr(self, "think_timer", None)
        st = getattr(self, "sense_timer", None)
        sct = getattr(self, "scan_timer", None)
        if not self.pet.isVisible() or self.paused or self.fullscreen or self.asleep:
            want_ms, want_sense, want_scan = 450, 1500, 1800
        elif self.idle_seconds > 12.0 and self.pet.body.grounded and abs(self.pet.body.vx) < 4.0:
            want_ms, want_sense, want_scan = 260, 1100, 1400
        else:
            want_ms, want_sense, want_scan = 160, 750, 850
        if tt is not None and tt.interval() != want_ms:
            tt.setInterval(want_ms)
        if st is not None and st.interval() != want_sense:
            st.setInterval(want_sense)
        if sct is not None and sct.interval() != want_scan:
            sct.setInterval(want_scan)

    def frame(self):
        now = time.monotonic()
        dt = min(0.05, max(0.0, now - self.last_frame))
        self.last_frame = now
        if not self.pet.isVisible() or self.paused or self.wiping:
            self._adapt_frame_rate(now, self.pet.body)
            return

        if self.perms.get("ouvir_audio", True):
            raw_aud = self.audio_listener.snapshot()
            st_aud = self.audio_analyzer.update(
                raw_aud.get("devices", []),
                dt,
                now,
                suppress_self=(
                    self.sound.is_playing(now)
                    or bool(getattr(self, "voice_engine", None) and self.voice_engine.speaking)
                    or bool(getattr(self, "music_player", None) and self.music_player.playing)
                ),
            )
            self._audio_state = st_aud
            self.pet.set_audio_level(st_aud["level"], st_aud["beat"], st_aud["groove"])
            if (
                st_aud["beat_hit"]
                and st_aud["groove"] >= 0.30
                and self.pet.audio_dance_enabled
                and not self.asleep
                and not self.castigo.dentro
                and (now - self._last_audio_note_t) >= 0.95
            ):
                self._last_audio_note_t = now
                self.pet.emit_particles("notes", 1)
            if (
                st_aud["loud_spike"]
                and not self.asleep
                and not self.castigo.dentro
                and not self.pet.body.held
            ):
                self.senses.kick("MOTION", 0.55)
                if self.pet.body.grounded:
                    self.pet.body.jump(0.0, -210.0)
                self.pet.emit_particles("sparks", 4)
        else:
            self.audio_analyzer.reset()
            self._audio_state = self.audio_analyzer.state()
            self.pet.set_audio_level(0.0, 0.0, 0.0)

        raw_screens = self.screens()
        if len(raw_screens) <= 1:
            bounds = self.bounds()
            screens = [bounds]
        else:
            screens = raw_screens
            bounds = screen_for_point(self.pet.body.x, self.pet.body.y, screens)
        cursor = cursor_pos()
        body = self.pet.body
        awaiting_user = self.is_awaiting_user_response(now)
        self.pet_state.waiting_user = awaiting_user
        self.pet_state.user_busy = bool(self.keyboard_active or self.focus_timer.running)
        self.pet_state.going_to_desk = bool(self.mesa.approaching)
        if (awaiting_user or self.mesa.approaching) and (self.jetpack.flying or self.jetpack.landing):
            self.jetpack.stop(now, body, cooldown=3.0)
        motores = self._last_motor_activity or self.brain.motor_activity()
        jp_ev = self.jetpack.tick(
            dt,
            now,
            body,
            bounds,
            screens=screens,
            platforms=self.platforms,
            cursor=cursor,
            equipped=self.has_jetpack(),
            mobility_mode=self.behavior.mobility_mode,
            emotion=self.pet_state.emotion,
            drive=self.pet_state.tone.drive(),
            wander_hz=motores.get("WANDER", 0.0),
            cheer_hz=motores.get("CHEER", 0.0),
            asleep=self.asleep,
            blocked=(self.castigo.dentro or self.mesa.sentado or self.mesa.approaching or self.hide_ctl.hidden or self.fullscreen or awaiting_user),
        )
        self.pet.jetpack_thrust = self.jetpack.thrust
        self.pet.jetpack_boost = self.jetpack.boost
        self.pet.jetpack_fuel = self.jetpack.fuel
        self.pet.jetpack_flare = bool(self.jetpack._flare_active and self.jetpack.landing)
        if self.jetpack.thrust > 0.10:
            self.pet.emit_jetpack_exhaust(
                self.jetpack.thrust,
                boost=self.jetpack.boost,
                flare=self.pet.jetpack_flare,
            )
        if jp_ev and jp_ev["action"] == "takeoff":
            self.sound.play("jetpack")
            self.record_plus_event("jetpack_flight", detail=f"Voo autônomo ({jp_ev['mode']})")
            self.cognitive.observe_interaction("jetpack_flight", reward=0.5)
            self.say(jp_ev["comment"], icon="🚀", duration=4.2, ambient=True)
        elif jp_ev and jp_ev["action"] == "flying" and jp_ev.get("boost_triggered"):
            self.sound.play("jetpack_boost")
        elif jp_ev and jp_ev["action"] == "landed":
            self.pet.jetpack_flare = False
            self.pet.jetpack_boost = 0.0
            self.sound.play("jetpack_land")
            if hasattr(self.pet, "emit_landing_burst"):
                self.pet.emit_landing_burst()
            else:
                self.pet.emit_particles("smoke", 5)
                self.pet.emit_particles("sparks", 4)
        if (
            self.has_jetpack()
            and not self.jetpack.flying
            and not self.jetpack.landing
            and not self.inventory.is_locked("jetpack")
            and (
                self.mesa.sentado
                or self.asleep
                or self.castigo.dentro
                or self.jetpack.should_auto_stow(now, equipped=True, locked=False, idle_limit_s=22.0)
            )
        ):
            self.inventory_ctl.request_stow("jetpack", auto=True, walk_first=False, announce=False)
        if self.mesa.approaching and not self.hide_ctl.hidden and not body.held and not self.asleep and not self.castigo.dentro:
            desk_tx, desk_ty = self.mesa.desk_target_xy(body)
            self.behavior.look_at(desk_tx, desk_ty, now)
            ap_state = self.mesa.step_approach(dt, now, body, bounds, screens=screens)
            if ap_state == "arrived":
                self.pet_state.going_to_desk = False
                self.pet_state.at_desk = True
                self.pet_state.sitting = True
                self.pet_state.desk_top = self.mesa.caderno.y()
                self.mesa.pin(body, now, dt=dt)
                self.pet.animate(now)
                self.pet_computer_svc.on_pet_seated(now)
            elif ap_state == "cancelled":
                self.pet_state.going_to_desk = False
                self.pet_computer_svc.cancel_pending_actions()
        cur_sidx = screen_index_for_point(body.x, body.y, screens)
        want_step_jump = False
        if len(screens) > 1:
            if self.mesa.approaching:
                want_step_jump = True
            elif self.behavior.travel_target_screen is not None and self.behavior.travel_target_screen != cur_sidx:
                want_step_jump = True
            elif self.behavior.mission is not None:
                want_step_jump = True
            elif self.behavior.target_x is not None and screen_index_for_point(self.behavior.target_x, body.y, screens) != cur_sidx:
                want_step_jump = True
            elif self.pet.is_cursor_chasing(now) and screen_index_for_point(cursor[0], cursor[1], screens) != cur_sidx:
                want_step_jump = True
        if not self.hide_ctl.hidden and not self.mesa.sentado:
            body.step(dt, bounds, self.platforms, screens=screens, allow_step_jump=want_step_jump)
        new_sidx = screen_index_for_point(body.x, body.y, screens)
        if new_sidx != self._last_screen_idx:
            self._last_screen_idx = new_sidx
            self.pet.emit_particles("stars", 6)
            self.drives.stimulate("novelty")
            if self.debugging():
                log(f"[telas] {self.nome} foi para a tela {new_sidx + 1}")
        bounds = screens[new_sidx]
        if self.mesa.approaching and not body.held and not self.asleep and not self.castigo.dentro:
            if self.mesa.check_arrival(now, body):
                self.pet_state.going_to_desk = False
                self.pet_state.at_desk = True
                self.pet_state.sitting = True
                self.pet_state.desk_top = self.mesa.caderno.y()
                self.mesa.pin(body, now, dt=dt)
                self.pet.animate(now)
                self.pet_computer_svc.on_pet_seated(now)
        if self.pet.is_cursor_chasing(now) and not body.held and not self.asleep and not awaiting_user and not self.mesa.approaching and not self.mesa.sentado:
            if body.grounded and not body.upright():
                body.jump(0.0, -480.0, -wrap_angle(body.angle) * 2.0)
            else:
                dx = cursor[0] - body.x
                dy = cursor[1] - body.y
                dist_c = math.hypot(dx, dy)
                if dist_c > 34.0:
                    body.vx += (dx / dist_c) * 900.0 * dt
                    body.vx = max(-420.0, min(420.0, body.vx))
                    if dy < -45.0 and body.grounded:
                        body.jump(0.0, -340.0)
        if not body.held and self.mesa.pin(body, now, dt=dt) == "arrancado":
            self.arrancar_notebook(now)
        if self.mesa.sentado:
            self.pet_computer_svc.tick_seated(now)
        self.pet_state.going_to_desk = bool(self.mesa.approaching)
        speed = max(body.pop_impacts(), default=0.0)
        if speed >= HARD_IMPACT and now - self.last_impact >= IMPACT_COOLDOWN:
            self.last_impact = now
            self.senses.impact(min(1.0, 0.3 + (speed - HARD_IMPACT) / 1500.0))
            if self.asleep:
                self.sleep.wake(startled=True)
            if speed >= DIZZY_IMPACT:
                self.pet_state.dizzy_until = now + DIZZY_SECONDS
        self.behavior.canto = motores["CANTO"] >= LIMIAR_CANTO_HZ
        self.pet_state.playing_toy = self.inventory_ctl.is_actively_playing(now)
        if not self.hide_ctl.hidden:
            self.behavior.tick(dt, now, cursor, bounds, self.prof, self.platforms, screens=screens)
        if self.behavior.pending_portal_target is not None:
            dst_idx, tx, ty = self.behavior.pending_portal_target
            self.behavior.pending_portal_target = None
            self._move_pet_via_portal(tx, ty, dst_idx=dst_idx)
        need_z = self.hide_ctl.hidden or (now - self.hide_ctl._last_top_guard) >= 0.45
        hide_ev = self.hide_ctl.tick(
            now,
            int(self.pet.winId()),
            body,
            cursor,
            bounds,
            self._exclude_hwnds() if need_z else set(),
            emotion=self.pet_state.emotion,
            protest_stage=self.protest.stage,
            ninja_active=(now < self.pet._ninja_until),
            hide_motor_hz=motores.get("HIDE_BEHIND", 0.0),
            allow_hide=bool(self.perms.get("esconder_janelas", False)),
            asleep=self.asleep,
            blocked=(self.castigo.dentro or self.mesa.sentado or self.mesa.approaching or self.fullscreen),
            flying=(self.jetpack.flying or self.jetpack.landing),
            idle_seconds=self.idle_seconds,
            dt=dt,
            infos=self.monitor_infos() if need_z else None,
        )
        if hide_ev and hide_ev["action"] == "entered":
            self.cognitive.observe_hide_behind(hide_ev.get("app", ""))
            self.speech_bubble.hide()
        elif hide_ev and hide_ev["action"] == "exited":
            self.ensure_overlays_on_top(force=True)
            self.say("Achou! Voltei pra frente!", icon="👀", duration=3.5, ambient=True)
        if not self.hide_ctl.hidden:
            cp_ev = self.cursor_play.tick(
                now,
                body,
                cursor,
                self.cursor_vel,
                cursor_poke_hz=motores.get("CURSOR_POKE", 0.0),
                emotion=self.pet_state.emotion,
                allow_visual=bool(self.perms.get("interagir_cursor", True)),
                allow_real_nudge=bool(self.perms.get("brincar_cursor_real", False)),
                idle_seconds=self.idle_seconds,
                keyboard_active=self.keyboard_active,
                fullscreen=self.fullscreen,
                gaming=(self.activity == "GAMING"),
                asleep=self.asleep,
                blocked=(self.castigo.dentro or self.mesa.sentado or self.mesa.approaching or awaiting_user),
            )
            if cp_ev:
                self._sensory_pulses["CURSOR_PLAY"] = max(self._sensory_pulses["CURSOR_PLAY"], cp_ev["sensory"])
                self.cognitive.observe_cursor_play()
                self.pet.emit_particles("stars", 4)
                if cp_ev.get("comment"):
                    self.say(cp_ev["comment"], icon="🖱", duration=4.0, ambient=True)
        castigo_bounds = bounds
        if self.castigo.plaquinha is not None:
            px = self.castigo.plaquinha.x() + self.castigo.plaquinha.width() / 2.0
            py = self.castigo.plaquinha.y() + self.castigo.plaquinha.height() / 2.0
            castigo_bounds = screen_for_point(px, py, screens)
        self.castigo.act(now, body, castigo_bounds, cursor, self.pet_state, motores, asleep=self.asleep)
        preso = self.castigo.dentro
        if self.protest.stage == 0:
            self.sad_ctl.carry(now, self.asleep or preso, screens=screens)
        else:
            self.sad_ctl.drop_sign()
        self.protest_ctl.carry(now, self.asleep or preso, screens=screens)
        self.ball.step(dt, bounds, screens=screens)
        self.revolucao.tick(
            now, dt, bounds, cursor, self.cursor_vel, self.pet.body, self.pet.isVisible(),
            revoltado=self.protest.stage == 4 and not self.asleep and not preso and self.pet.isVisible(),
            papel_hz=motores["PAPEL"],
            obstaculos=self._obstaculos_da_mesa(),
            screens=screens,
        )
        if self._prev_cursor is not None and now > self._prev_cursor_t:
            k = now - self._prev_cursor_t
            self.cursor_vel = ((cursor[0] - self._prev_cursor[0]) / k, (cursor[1] - self._prev_cursor[1]) / k)
        self._prev_cursor, self._prev_cursor_t = cursor, now
        self.last_cursor_push = push_from_cursor(self.ball, cursor, self.cursor_vel, now, self.last_cursor_push)
        bounce_off(self.ball, [(g.x(), g.y(), g.width(), g.height())
                               for g in (t.geometry() for t in self.mischief.things if not t.carried)])
        self.behavior.toy = (self.ball.body.x, self.ball.body.y) if self.ball.isVisible() else None
        self.inventory_ctl.tick_frame(dt, now, bounds, screens)
        self.mischief.tick(dt, bounds[3], screens=screens, bounds=bounds)
        self.pet.animate(now)
        self.speech_bubble.follow(
            body.x,
            body.y,
            screens,
            now,
            pet_visible=self.pet.isVisible(),
            hidden_behind=self.hide_ctl.hidden,
        )
        if hasattr(self, "meme_card"):
            self.meme_card.follow(
                body.x,
                body.y,
                screens,
                now,
                pet_visible=self.pet.isVisible(),
                hidden_behind=self.hide_ctl.hidden,
            )
        meme_rect = (
            (self.meme_card.x(), self.meme_card.y(), self.meme_card.width(), self.meme_card.height())
            if hasattr(self, "meme_card") and self.meme_card.isVisible()
            else None
        )
        self.interactive_card.follow(
            body.x,
            body.y,
            screens,
            now,
            pet_visible=self.pet.isVisible(),
            hidden_behind=self.hide_ctl.hidden,
            avoid_rect=meme_rect,
        )
        if self.duo.active:
            self.duo.frame(dt, bounds, self.platforms, body, self.ball.body, self.ball.isVisible(), now, screens=screens)
        if not self.assistant_director.should_suppress_mischief():
            self.maybe_mischief(now, dt, bounds, cursor, motores, screens=screens, friendly_only=False)
        elif self.assistant_director.allows_friendly_memes_and_notes(focus_active=self.focus_timer.running):
            self.maybe_mischief(now, dt, bounds, cursor, motores, screens=screens, friendly_only=True)
        self._adapt_frame_rate(now, body)

    def _adapt_frame_rate(self, now: float, body):
        ft = getattr(self, "frame_timer", None)
        if ft is None:
            return
        high_motion = (
            body.held
            or not body.grounded
            or abs(body.vx) > 4.0
            or abs(body.vy) > 4.0
            or getattr(self.pet, "_walk_blend", 0.0) > 0.02
            or self.jetpack.flying
            or self.jetpack.landing
            or self.duo.active
            or bool(self.revolucao.papeis)
            or (self.ball.isVisible() and (abs(self.ball.body.vx) > 4.0 or abs(self.ball.body.vy) > 4.0))
            or now < getattr(self.pet, "_dance_until", 0.0)
            or now < getattr(self.pet, "_ninja_until", 0.0)
            or now < getattr(self.pet, "_portal_until", 0.0)
            or self.pet.is_cursor_chasing(now)
            or self.laser_toy.isVisible()
            or self.treat_toy.isVisible()
            or self.inventory_ctl.mission is not None
            or self.inventory_ctl.is_actively_playing(now)
            or self.mesa.approaching
        )
        mid_motion = (
            bool(getattr(self.pet, "speaking", False))
            or float(self._audio_state.get("groove", 0.0)) >= 0.12
            or now < getattr(self.pet, "_anim_until", 0.0)
            or bool(getattr(self.pet, "_particles", None))
            or self.inventory_ctl.has_visible_animated_toy()
        )
        if not self.pet.isVisible() or self.paused or self.fullscreen:
            want_ms = 220
        elif self.asleep or self.hide_ctl.hidden:
            want_ms = 140
        elif high_motion:
            want_ms = 16
        elif mid_motion:
            want_ms = 33
        else:
            want_ms = 66
        if ft.interval() != want_ms:
            ft.setInterval(want_ms)

    def _atualizar_mesa(self, now):
        rates = self.brain.pool_rates()
        motores = self.brain.motor_activity()
        pode_sentar = (
            not self.asleep
            and self.pet.body.grounded
            and not self.pet.body.held
            and not self.behavior.mission
            and not self.in_flight
            and not self.castigo.dentro
            and self.castigo.fuga is None
        )
        reading_active = self.pet_computer_svc.is_reading_active(now)
        near_desk = self.mesa.is_near_desk(self.pet.body)
        mudanca = self.mesa.tick(
            now,
            rates,
            motores["SENTAR"],
            pode_sentar,
            self.behavior.play,
            focus_active=bool(self.focus_timer.running),
            near_desk=near_desk,
            body=self.pet.body,
            reading_active=reading_active,
        )
        self.pet_state.going_to_desk = bool(self.mesa.approaching)
        self.pet_state.at_desk = self.mesa.sentado
        self.pet_state.desk_top = self.mesa.caderno.y() if self.mesa.sentado else None
        if mudanca == (False, True):
            self.pet_state.sitting = True
            self.mesa.pin(self.pet.body, now, dt=0.016)
            self.pet_computer_svc.on_pet_seated(now)
        elif mudanca == (True, False):
            self.pet.body.jump(-120.0 if self.pet.body.x > self.current_screen_bounds()[0] + 220 else 120.0, -240.0)
            self.behavior.next_roam = min(self.behavior.next_roam, now + 0.4)
        self.behavior.play_pull = pull(rates)
        if self.mesa.pop_recusa():
            self.pulso_recusa = min(1.0, 0.4 + 0.2 * self.mesa.pedidos_recentes())
            if self.debugging():
                log(f"[notebook] recusou o pedido (pedidos recentes: {self.mesa.pedidos_recentes()})")

    def _pode_soltar_fogo(self):
        return self.perms["fogos"] and not self.asleep and self.pet.isVisible()

    def _obstaculos_da_mesa(self):
        return [(g.x(), g.y(), g.width(), g.height())
                for g in (t.geometry() for t in self.mischief.things if not t.carried)]

    def maybe_mischief(self, now, dt, bounds, cursor, motores, screens=None, friendly_only=False):
        if self.castigo.dentro:
            return
        self.mischief_ctl.maybe_act(
            now, dt, bounds, cursor, self.pet.body, motores=motores,
            activity=self.activity, emotion=self.pet_state.emotion, perms=self.perms, prof=self.prof,
            fullscreen=self.fullscreen, asleep=self.asleep, protest_stage=self.protest.stage,
            working=self.activity in ("PROGRAMMING", "DESIGNING") and not self.mesa.sentado,
            screens=screens,
            friendly_only=friendly_only,
        )

    def is_external_audio_playing(self) -> bool:
        own_music = bool(getattr(self, "music_player", None) and getattr(self.music_player, "playing", False))
        media_kind = str(self.media_tracker.current.get("kind", "none"))
        if media_kind in ("music", "youtube_video", "video", "voice_call", "whatsapp_audio", "telegram_audio"):
            return True
        if hasattr(self, "media_listener"):
            try:
                msnap = self.media_listener.snapshot()
                gsmtc = msnap.get("gsmtc") or {}
                if str(gsmtc.get("status", "")).lower() == "playing":
                    return True
                for sess in msnap.get("sessions") or ():
                    if float(sess.get("peak", 0.0) or 0.0) >= 0.015:
                        return True
            except Exception:
                pass
        if own_music:
            return False
        groove = float(self._audio_state.get("groove", 0.0))
        level = float(self._audio_state.get("level", 0.0))
        return groove >= 0.16 or level >= 0.14

    def is_game_active(self) -> tuple[bool, str]:
        fg_proc = ""
        try:
            fg_proc = senses.get_active_app()
        except Exception:
            fg_proc = ""
        vram_game = bool(
            getattr(self, "vram_orchestrator", None) is not None
            and getattr(self.vram_orchestrator, "mode", "") == "GAME_GUARD_CPU"
        )
        running = processos_ativos_nomes(ttl=5.0)
        return is_game_running(
            fullscreen=self.fullscreen,
            activity=self.activity,
            foreground_proc=fg_proc,
            running_procs=running,
            vram_game=vram_game,
        )

    def trigger_browser_curiosity(self, force: bool = False) -> dict:
        now = time.monotonic()
        fg_proc = ""
        try:
            fg_proc = senses.get_active_app()
        except Exception:
            fg_proc = ""
        vram_game = bool(
            getattr(self, "vram_orchestrator", None) is not None
            and getattr(self.vram_orchestrator, "mode", "") == "GAME_GUARD_CPU"
        )
        ok, reason = self.browser_curiosity.can_search_now(
            now,
            enabled=bool(self.perms.get("abrir_navegador_autonomo", True)),
            fullscreen=self.fullscreen,
            activity=self.activity,
            foreground_proc=fg_proc,
            running_procs=processos_ativos_nomes(ttl=5.0),
            vram_game=vram_game,
            focus_active=bool(self.focus_timer.running),
            keyboard_active=bool(self.keyboard_active),
            asleep=bool(self.asleep),
            castigo=bool(self.castigo.dentro),
            waiting_user=self.is_awaiting_user_response(now),
            force=bool(force),
            test_mode=bool(self.perms.get("modo_teste", False)),
        )
        if not ok:
            return {"opened": False, "reason": reason, "url": "", "query": ""}
        mem_topics = []
        if hasattr(self, "vector_memory"):
            try:
                recent = self.vector_memory.recent(limit=4)
                mem_topics = [str(m.get("tags", "")) for m in recent if isinstance(m, dict) and m.get("tags")]
            except Exception:
                mem_topics = []
        plan = self.browser_curiosity.pick_curiosity(
            self.pet_id,
            pet_name=self.nome,
            owner_name=self.owner_name(),
            self_identity=getattr(self, "self_identity", None),
            memory_topics=mem_topics,
        )
        url = str(plan.get("url", ""))
        if not url:
            return {"opened": False, "reason": "empty_url", "url": "", "query": ""}
        self.browser_curiosity.mark_executed(now, plan["query"], test_mode=bool(self.perms.get("modo_teste", False)))
        self.pet.emit_particles("stars", 6)
        if hasattr(self.pet, "trigger_anim"):
            self.pet.trigger_anim("curious_tilt", 1.6)
        self.say(plan["comment"], icon="🌐", duration=5.5, ambient=False)
        opened = True
        if os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            try:
                opened = bool(webbrowser.open_new_tab(url))
            except Exception:
                opened = False
        self.record_plus_event("browser_curiosity", detail=f"Pesquisou: {plan['query'][:48]}")
        return {**plan, "opened": opened, "reason": "ok"}

    def bring_desktop_meme(self, force: bool = True) -> bool:
        if self.castigo.dentro or self.asleep or (self.fullscreen and not self.perms.get("tela_cheia")):
            return False
        if not force and (self.mesa.approaching or self.pet_computer_svc.is_reading_active(time.monotonic())):
            return False
        if not force and (not self.perms.get("memes", True) or len(self.mischief.things) >= self.prof["max_objects"]):
            return False
        if self.behavior.mission is not None and not force:
            return False
        plan = self.mischief.plan("meme", self.pet_state.emotion)
        if not plan:
            return False
        if self.mesa.sentado:
            self.menu_levantar_notebook(cooldown_s=25.0)
        screens = self.screens()
        bounds = screen_for_point(self.pet.body.x, self.pet.body.y, screens) if len(screens) > 1 else self.bounds()
        self.behavior.start_mission(plan, bounds, cursor_pos(), time.monotonic(), screens=screens if len(screens) > 1 else None)
        self.pet.emit_particles("stars", 5)
        self.record_plus_event("meme_sent", detail="Trouxe meme em imagem na tela")
        return True

    def paste_desktop_postit(self, force: bool = True) -> bool:
        if self.castigo.dentro or self.asleep or (self.fullscreen and not self.perms.get("tela_cheia")):
            return False
        if not force and (self.mesa.approaching or self.pet_computer_svc.is_reading_active(time.monotonic())):
            return False
        if not force and (not self.perms.get("bilhetes", True) or len(self.mischief.things) >= self.prof["max_objects"]):
            return False
        if self.behavior.mission is not None and not force:
            return False
        kind = "bilhete_triste" if self.pet_state.emotion == "triste" else "bilhete"
        plan = self.mischief.plan(kind, self.pet_state.emotion)
        if not plan and kind == "bilhete_triste":
            plan = self.mischief.plan("bilhete", self.pet_state.emotion)
        if not plan:
            return False
        if self.mesa.sentado:
            self.menu_levantar_notebook(cooldown_s=25.0)
        screens = self.screens()
        bounds = screen_for_point(self.pet.body.x, self.pet.body.y, screens) if len(screens) > 1 else self.bounds()
        self.behavior.start_mission(plan, bounds, cursor_pos(), time.monotonic(), screens=screens if len(screens) > 1 else None)
        self.pet.emit_particles("hearts", 4)
        self.record_plus_event("postit_pasted", detail="Colou Post-it na tela")
        return True

    def raise_fun_sign(self, text: str = "") -> bool:
        if self.castigo.dentro or self.asleep:
            return False
        from .world.cartazes import criar_cartaz
        clean = str(text or "").strip()
        if not clean:
            clean = self.mischief.notes.pick() or f"{self.nome} passando na sua tela!"
        sign = criar_cartaz({"texto": clean[:72], "estilo": "free", "bandeira": False, "escala": 1.0})
        screens = self.screens()
        bounds = screen_for_point(self.pet.body.x, self.pet.body.y, screens) if len(screens) > 1 else self.bounds()
        self.mischief.spawn_custom(sign, self.pet.body.x, self.pet.body.y - 72.0, bounds=bounds, screens=screens)
        self.pet.emit_particles("stars", 5)
        self.record_plus_event("sign_raised", detail="Ergueu placa na tela")
        return True


    def open_plus_hub(self, tab_index: int = 0):
        if self.plus_hub is not None:
            try:
                if self.plus_hub.isVisible():
                    self.plus_hub.tabs.setCurrentIndex(tab_index)
                    self.plus_hub.refresh_all()
                    self.plus_hub.raise_()
                    return
                self.plus_hub.close()
                self.plus_hub.deleteLater()
            except Exception:
                pass
            self.plus_hub = None
        self.plus_hub = PlusHubDialog(self, initial_tab=tab_index)
        self.plus_hub.show()

    def open_pet_os(self, initial_app: str = "news"):
        if self.pet_os_dialog is not None:
            try:
                if self.pet_os_dialog.isVisible():
                    self.pet_os_dialog._refresh_all()
                    self.pet_os_dialog.raise_()
                    return
                self.pet_os_dialog.close()
                self.pet_os_dialog.deleteLater()
            except Exception:
                pass
            self.pet_os_dialog = None
        self.pet_os_dialog = PawOSDialog(self, initial_app=initial_app)
        self.pet_os_dialog.show()

    def buy_shop_item(self, item_id: str) -> dict:
        res = self.shop.buy(item_id, inventory=self.inventory)
        if res.get("ok"):
            self.sound.play("coin")
            self.mesa.caderno.set_theme(self.shop.notebook_theme)
            self.pet.has_umbrella = self.shop.has_item("guarda_chuva")
            self.pet.has_scarf = self.shop.has_item("cachecol")
            self.pet.star_fx_enabled = self.shop.has_item("efeito_estelar")
            self.pet.emit_particles("stars", 10)
            self.pet.update()
            self.record_plus_event("shop_buy", detail=res.get("message", ""))
            self.save_plus_state()
        return res

    def open_brick_game(self):
        if self.brick_game is not None and self.brick_game.isVisible():
            self.brick_game.raise_()
            return
        recs = self.routine.setdefault("arcade_records", {})
        best = int(recs.get(f"brick_{self.pet_id}", 0))
        self.brick_game = BrickGameWindow(
            self.pet.aparencia,
            self.nome,
            best,
            on_sfx=self.sound.play,
            pet_id=self.pet_id,
            hd_art=self.pet.hd_art_enabled,
            art_dir=self.paths.art,
        )
        self.brick_game.brick_hit.connect(lambda _s: self.record_plus_event("game_brick"))
        self.brick_game.level_won.connect(lambda _s: self.record_plus_event("game_win", detail="Venceu fase Quebra-blocos"))

        def _on_close(new_best):
            recs[f"brick_{self.pet_id}"] = max(best, int(new_best))
            self.save_plus_state()

        self.brick_game.game_closed.connect(_on_close)
        self.brick_game.destroyed.connect(lambda _obj=None: setattr(self, "brick_game", None))
        self.brick_game.show()

    def open_slingshot(self):
        if self.slingshot_game is not None and self.slingshot_game.isVisible():
            self.slingshot_game.raise_()
            return
        recs = self.routine.setdefault("arcade_records", {})
        best = int(recs.get(f"slingshot_{self.pet_id}", 0))
        self.slingshot_game = SlingshotGameWindow(
            self.pet.aparencia,
            self.nome,
            best,
            on_sfx=self.sound.play,
            pet_id=self.pet_id,
            hd_art=self.pet.hd_art_enabled,
            art_dir=self.paths.art,
            screen_rect=self.current_screen_bounds(),
        )
        self.slingshot_game.target_hit.connect(lambda _s: self.record_plus_event("slingshot_hit"))
        self.slingshot_game.level_won.connect(lambda _s: self.record_plus_event("slingshot_win", detail="Venceu fase Estilingue"))

        def _on_close(new_best):
            recs[f"slingshot_{self.pet_id}"] = max(best, int(new_best))
            self.save_plus_state()

        self.slingshot_game.game_closed.connect(_on_close)
        self.slingshot_game.destroyed.connect(lambda _obj=None: setattr(self, "slingshot_game", None))
        self.slingshot_game.show()

    def open_bughunt(self):
        if self.bughunt_game is not None and self.bughunt_game.isVisible():
            self.bughunt_game.raise_()
            return
        self._sensory_pulses["JOGO_ATIVO"] = 1.0
        self.bughunt_game = BugHuntWindow(
            self.pet.aparencia,
            self.nome,
            on_sfx=self.sound.play,
            screen_rect=self.current_screen_bounds(),
            pet_id=self.pet_id,
            hd_art=self.pet.hd_art_enabled,
            art_dir=self.paths.art,
        )
        self.bughunt_game.bug_caught.connect(lambda _pts: self.record_plus_event("bug_caught", detail="Bug capturado"))

        def _on_done(score, caught):
            self.cognitive.observe_interaction("bughunt", reward=min(1.0, caught / 10.0))
            recs = self.routine.setdefault("arcade_records", {})
            recs[f"bughunt_{self.pet_id}"] = max(int(recs.get(f"bughunt_{self.pet_id}", 0)), int(score))
            self.save_plus_state()

        self.bughunt_game.game_finished.connect(_on_done)
        self.bughunt_game.destroyed.connect(lambda _obj=None: setattr(self, "bughunt_game", None))
        self.bughunt_game.show()

    def open_standby(self):
        if self.standby_window is not None and self.standby_window.isVisible():
            self.standby_window.raise_()
            return
        bs = self.brain.brain_stats()
        quote = smart_commentary(self.pet_id, self.activity, self.pet_state.emotion, self.cognitive)
        nm_cnt = len(self.brain.neuromodulator_rates()) if hasattr(self.brain, "neuromodulator_rates") else 14
        status = f"{self.nome} · QI {self.cognitive.iq_score()} ({self.cognitive.cognitive_stage()}) · {bs['synapses']:,} sinapses · {nm_cnt} neuromoduladores".replace(",", ".")
        self.standby_window = StandbyScreenWindow(
            self.nome,
            self.pet.aparencia,
            initial_quote=quote,
            status_line=status,
            pet_id=self.pet_id,
            hd_art=self.pet.hd_art_enabled,
            art_dir=self.paths.art,
        )

        def _on_action(act):
            if act == "caress":
                self.perform_care("snack")
            elif act == "joke":
                j = self.trigger_joke()
                if self.standby_window:
                    self.standby_window.set_quote(j["texto"])
            elif act == "dance":
                self.trigger_dance()
            elif act == "roulette":
                r = self.trigger_roulette()
                if self.standby_window:
                    self.standby_window.set_quote(f"{r['title']} — {r['message']}")

        self.standby_window.action_triggered.connect(_on_action)
        self.standby_window.closed.connect(lambda: setattr(self, "standby_window", None))
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            self.standby_window.resize(800, 600)
            self.standby_window.show()
        else:
            sl, st, _sr, _sb = self.current_screen_bounds()
            self.standby_window.move(int(sl), int(st))
            self.standby_window.showFullScreen()

    def emotion_debug_report(self) -> dict:
        now = time.monotonic()
        st = self.pet_state
        caressing = bool(self.perms.get("carinho", True) and self.pet.isVisible() and st.caressing(now))
        report = build_emotion_debug_report(
            pet_name=self.nome,
            owner_name=self.owner_name() if hasattr(self, "owner_name") else "",
            emotion_state=self.emotion,
            current_emotion=st.emotion,
            brain=self.brain,
            drives=self.drives,
            care=self.care,
            protest=self.protest,
            sad=self.sad,
            intensities=getattr(self, "intensities", {}),
            motor_activity=getattr(self, "_last_motor_activity", None) or self.brain.motor_activity(),
            activity=self.activity,
            asleep=self.asleep,
            caressing=caressing,
            at_desk=bool(getattr(self.mesa, "sentado", False)),
            in_corner=bool(getattr(self.castigo, "dentro", False)),
            in_flight=bool(self.in_flight),
            cognitive=self.cognitive,
            autonomy_level=normalize_autonomy_level(self.plus_prefs.get("autonomy_level", "full")),
            now=now,
        )
        if hasattr(self, "cuda_backend") and getattr(self.cuda_backend, "gpu_active", False):
            bs = report.setdefault("brain_scale", {})
            bs["gpu_active"] = True
            bs["gpu_synapses"] = int(getattr(self.cuda_backend, "gpu_synapses", 0) or 0)
            bs["gpu_neurons"] = int(getattr(self.cuda_backend, "gpu_neurons", 0) or 0)
            bs["gpu_backend"] = str(getattr(self.cuda_backend, "backend_name", "cuda"))
        return report

    def open_emotion_debug(self):
        if self.emotion_debug_dialog is not None:
            try:
                if self.emotion_debug_dialog.isVisible():
                    self.emotion_debug_dialog.refresh()
                    self.emotion_debug_dialog.raise_()
                    self.emotion_debug_dialog.activateWindow()
                    return
                self.emotion_debug_dialog.close()
                self.emotion_debug_dialog.deleteLater()
            except Exception:
                pass
            self.emotion_debug_dialog = None
        self.emotion_debug_dialog = EmotionDebugDialog(self)
        self.emotion_debug_dialog.show()
        self.emotion_debug_dialog.raise_()
        self.record_plus_event("metacog_insight", detail="Inspeção no Modo Debug")

    def toggle_emotion_debug(self):
        if self.emotion_debug_dialog is not None and self.emotion_debug_dialog.isVisible():
            self.emotion_debug_dialog.hide()
            return
        self.open_emotion_debug()

    def trigger_dance(self):
        if self.mesa.sentado:
            self.menu_levantar_notebook(cooldown_s=35.0)
        self.pet.clear_drama()
        self.pet.start_dance(5.5)
        self.sound.play("dance")
        self._sensory_pulses["HUMOR"] = 0.95
        self.drives.touched("dance")
        self.drives.stimulate("dance")
        self.sad.relieve(0.18)
        self.emotion.force("feliz", 4.0, time.monotonic(), PRIORITY["carinho"], reason="Dançando e se divertindo")
        self.cognitive.observe_interaction("dance", reward=0.6)
        self.record_plus_event("show_anim", detail="Show de Dança & Karaokê")

    def trigger_living_anim(self, anim_name: str, duration: float = 1.8):
        self.pet.clear_drama()
        if hasattr(self.pet, "trigger_anim"):
            self.pet.trigger_anim(anim_name, duration)
        if anim_name in ("celebrate", "joy_bounce", "wave_hello", "wiggle_excite", "purr_glow"):
            self.drives.touched("play", 0.5)
            self.drives.stimulate("play", 0.5)
            self.sad.relieve(0.15)
            self.emotion.force("feliz", 2.2, time.monotonic(), PRIORITY["carinho"], reason=f"Animação alegre ({anim_name})")
        elif anim_name == "curious_tilt":
            self.emotion.force("curioso", 2.0, time.monotonic(), 18, reason="Observando curioso (cabecinha inclinada)")
        if anim_name == "celebrate":
            self.sound.play("achievement")
        elif anim_name in ("joy_bounce", "wave_hello", "purr_glow"):
            self.sound.play("caress")
        if hasattr(self.cognitive, "observe_anim"):
            self.cognitive.observe_anim(anim_name, reward=0.35)
        self.record_plus_event("show_anim", detail=f"Animação: {anim_name}")

    def trigger_ninja(self):
        self.pet.clear_drama()
        self.pet.start_ninja(4.5)
        self.sound.play("ninja")
        self._sensory_pulses["HUMOR"] = 0.85
        self.cognitive.observe_interaction("ninja", reward=0.5)
        self.record_plus_event("show_anim", detail="Modo Ninja")

    def trigger_drama(self):
        self.pet.start_drama(6.0)
        self.sound.play("drama")
        self._sensory_pulses["HUMOR"] = 0.8
        self.emotion.force("dramatico", 4.5, time.monotonic(), PRIORITY["carinho"])
        self.cognitive.observe_interaction("drama", reward=0.5)
        self.record_plus_event("show_anim", detail="Fingiu de Morto (Drama)")

    def trigger_cursor_chase(self):
        if self.mesa.sentado:
            self.menu_levantar_notebook(cooldown_s=35.0)
        self.pet.clear_drama()
        self.pet.start_cursor_chase(7.0)
        self.sound.play("launch")
        self._sensory_pulses["JOGO_ATIVO"] = 0.9
        self.cognitive.observe_interaction("poke", reward=0.4)
        self.record_plus_event("show_anim", detail="Perseguindo Cursor")

    def trigger_joke(self, style: str | None = None) -> dict:
        res = tell_joke(self.pet_id, self.cognitive, style=style)
        self._last_joke_style = res["estilo"]
        self._sensory_pulses["HUMOR"] = 0.9
        self.pet.emit_particles("stars", 6)
        self.sound.play("caress")
        self.record_plus_event("joke", detail=f"Piada ({res['estilo']})")
        if self.tray and self.tray.icon:
            self.tray.icon.showMessage(f"{self.nome} · Piada", res["texto"], QSystemTrayIcon.Information, 4500)
        self.say(res["texto"], icon="😄", duration=5.5)
        return res

    def give_joke_feedback(self, positive: bool):
        self.cognitive.record_feedback(self._last_joke_style, 0.85 if positive else -0.75)
        self.brain.learn(0.35 if positive else -0.25, 1.0, self.prof["learn_rate"])
        if positive:
            self.pet.emit_particles("hearts", 8)
            self.sound.play("caress")
        self.save_plus_state()

    def trigger_roulette(self) -> dict:
        res = spin_chaos_wheel(self.pet_id, self.cognitive)
        self.sound.play("roulette")
        self._sensory_pulses["HUMOR"] = 1.0
        self.record_plus_event("roulette", detail=res["title"])
        act = res["action"]
        if act == "dance":
            self.trigger_dance()
        elif act == "ninja":
            self.trigger_ninja()
        elif act == "drama":
            self.trigger_drama()
        elif act == "fireworks":
            self.festa.fogos.launch(self.pet.body.x, self.pet.body.y - 40)
        elif act == "random_accessory":
            unlocked = ["oculos", "gravata", "laco", "barba", "faixa", "elmo_viking"] + self.progression.unlocked_accessories()
            chosen = random.choice(unlocked)
            ap = aparencia_para_dict(self.pet.aparencia)
            accs = dict(ap.get("acessorios", {}))
            accs[chosen] = accs.get(chosen, "#ffd54f")
            ap["acessorios"] = accs
            self.apply_custom_appearance(ap)
        elif act == "bughunt":
            self.open_bughunt()
        if self.tray and self.tray.icon:
            self.tray.icon.showMessage(f"Roleta · {res['title']}", res["message"], QSystemTrayIcon.Information, 4500)
        return res

    def execute_trick_action(self, action: str, response: str = ""):
        self._sensory_pulses["TRUQUE"] = 1.0
        self.record_plus_event("trick", detail=f"Truque: {action}")
        if action == "dance":
            self.trigger_dance()
        elif action == "ninja":
            self.trigger_ninja()
        elif action == "drama":
            self.trigger_drama()
        elif action == "fireworks":
            self.festa.fogos.launch(self.pet.body.x, self.pet.body.y - 40)
        elif action == "joke":
            self.trigger_joke()
        elif action == "note":
            self.paste_desktop_postit(force=True)
        elif action == "spin":
            self.pet.body.omega += 480.0
            if self.pet.body.grounded:
                self.pet.body.jump(0.0, -320.0)
        elif action == "caress":
            self.pet.emit_particles("hearts", 10)
            self.sound.play("caress")
        if response and self.tray and self.tray.icon:
            self.tray.icon.showMessage(f"{self.nome} · Truque!", response, QSystemTrayIcon.Information, 3500)

    def consolidate_brain_now(self) -> dict:
        res = self.cognitive.consolidate_sleep(self.brain, mood_label=self.pet_state.emotion)
        self._sensory_pulses["CONQUISTA"] = 0.85
        self._sensory_pulses["DREAM_ECHO"] = 0.90
        self.record_plus_event("sleep_consolidate", detail=f"Consolidação #{res['consolidations']}")
        self.record_plus_event("dream_recalled", detail=(res.get("dream") or {}).get("title", "Sonho"))
        self.pet.emit_particles("stars", 10)
        self.sound.play("achievement")
        self.save()
        return res

    def update_lockscreen_wallpaper(self, apply_os: bool = True, async_apply: bool = False) -> tuple[bool, str, str]:
        bs = self.brain.brain_stats()
        quote = smart_commentary(self.pet_id, self.activity, self.pet_state.emotion, self.cognitive)
        img_path = render_lockscreen_image(
            self.paths.lockscreen_image,
            pet_name=self.nome,
            aparencia=self.pet.aparencia,
            emotion=self.pet_state.emotion,
            quote=quote,
            iq=self.cognitive.iq_score(),
            stage=self.cognitive.cognitive_stage(),
            level=self.progression.level,
            neurons=bs["neurons"],
            synapses=bs["synapses"],
            pet_id=self.pet_id,
            hd_art=self.pet.hd_art_enabled,
            art_dir=self.paths.art,
        )
        if not apply_os:
            return True, f"Prévia da tela bloqueada gerada em {img_path.name}", str(img_path)
        if async_apply:
            def _bg_lockscreen():
                try:
                    apply_windows_lockscreen_wallpaper(img_path)
                except Exception as err:
                    log(f"[lockscreen] falha ao atualizar em segundo plano: {err}")

            threading.Thread(target=_bg_lockscreen, name="lockscreen-worker", daemon=True).start()
            return True, "Atualizando tela de bloqueio em segundo plano...", str(img_path)
        ok, msg = apply_windows_lockscreen_wallpaper(img_path)
        return ok, msg, str(img_path)

    def get_horoscope_text(self) -> str:
        return horoscope(self.pet_id, cognitive=self.cognitive)

    def get_advice_text(self) -> str:
        return absurd_advice(self.pet_id, cognitive=self.cognitive)

    def toggle_duo(self, buddy_id: str | None = None):
        if self.duo.active and buddy_id is None:
            self.duo.stop()
            return False
        if not buddy_id:
            candidates = [pid for pid in config.list_pets(self.paths) if pid != self.pet_id]
            if not candidates:
                return False
            buddy_id = candidates[0]
        ok = self.duo.start(buddy_id, self.bounds(), visible=self.pet.isVisible(), hd_art=self.pet.hd_art_enabled)
        if ok:
            self.record_plus_event("duo_start", detail=f"Modo Duo com {buddy_id}")
            self.sound.play("achievement")
        return ok

    def perform_care(self, action: str):
        msg = self.care.act(action)
        if msg:
            self._sensory_pulses["CARE_WELLNESS"] = 0.95
            self.drives.stimulate("care")
            self.drives.touched("care")
            self.sad.relieve(0.25)
            self.protest.relieve(0.15)
            self.emotion.force("contente", 2.4, time.monotonic(), PRIORITY["carinho"])
            self.pet.emit_particles("hearts", 6)
            if hasattr(self.pet, "trigger_anim"):
                self.pet.trigger_anim("joy_bounce", 1.1)
            self.sound.play("care")
            self.record_plus_event("care", detail=msg)
            self.save_plus_state()
        return msg

    def apply_custom_appearance(self, ap_dict: dict, manual: bool = True):
        self.pet.aparencia = aparencia_de(ap_dict)
        self.pet.update()
        write_json(self.pet_paths.appearance, aparencia_para_dict(self.pet.aparencia))
        if manual and hasattr(self, "autonomy"):
            self.autonomy.note_manual_wardrobe_override(time.monotonic())

    def record_plus_event(self, event_name: str, count: int = 1, detail: str = "") -> dict:
        res = self.progression.record_event(event_name, count=count, detail=detail)
        if hasattr(self, "shop"):
            gained_coins = self.shop.earn(event_name, count=count)
            if gained_coins > 0:
                res["coins_gained"] = gained_coins
                res["coins"] = self.shop.coins
        if res.get("leveled_up") or res.get("new_achievements") or res.get("completed_missions"):
            if not self.castigo.dentro:
                self._sensory_pulses["CONQUISTA"] = 1.0
                self.pet.emit_particles("stars", 12)
                self.sound.play("achievement")
            if self.tray and self.tray.icon:
                notes = [a["titulo"] for a in res.get("new_achievements", [])]
                notes += [f"Missão: {m['titulo']}" for m in res.get("completed_missions", [])]
                if res.get("leveled_up"):
                    notes.insert(0, f"Nível {res['level']}!")
                self.tray.icon.showMessage(
                    f"{config.APP_NOME} · {self.nome}", " • ".join(notes), QSystemTrayIcon.Information, 3500
                )
        return res

    def save_plus_state(self):
        self.persistence.save_plus_state()

    def build_unified_bundle(self, scope: str = "full") -> dict:
        return self.persistence.build_unified_bundle(scope=scope)

    def restore_unified_bundle(self, bundle: dict):
        self.persistence.restore_unified_bundle(bundle)
