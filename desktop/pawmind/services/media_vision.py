from __future__ import annotations

import os
import threading
import time

from ..core.ai_chat import PetChatSession, _is_loopback_url, build_system_prompt
from ..core.media_classifier import comment_for_media
from ..core.vision_context import build_vision_prompt, describe_local_scene, is_sensitive_window
from ..plataforma.screen_vision import (
    capture_screen_stats_and_image,
    encode_jpeg_b64_from_image,
    get_foreground_window_info,
    has_sensitive_visible_window,
)
from ..plataforma.secret_store import unprotect_ai_config
from ..store import read_json


class MediaVisionService:
    def __init__(self, app_ref):
        self.app = app_ref
        self._enrich_lock = threading.Lock()
        self._enrich_inflight = False

    def audio_state(self) -> dict:
        app = self.app
        if app.perms.get("ouvir_audio", True) and app.perms.get("ativo", True):
            snap = app.audio_listener.snapshot()
            st = dict(app._audio_state)
            st["available"] = snap.get("available", False)
            st["running"] = snap.get("running", False)
            if not st.get("devices") and snap.get("devices"):
                st["devices"] = snap["devices"]
                st["total_devices"] = len(snap["devices"])
            return st
        st = app.audio_analyzer.state()
        st["available"] = app.audio_listener.snapshot().get("available", False)
        st["running"] = False
        return st

    def refresh_audio_outputs(self):
        self.app.audio_listener.refresh_devices()

    def set_audio_prefs(self, sensitivity=None, dance_react=None, selected_ids="KEEP"):
        app = self.app
        if sensitivity is not None:
            sens = max(0.25, min(3.0, float(sensitivity)))
            app.audio_analyzer.set_sensitivity(sens)
            app.plus_prefs["audio_sensitivity"] = sens
        if dance_react is not None:
            flag = bool(dance_react)
            app.pet.audio_dance_enabled = flag
            app.plus_prefs["audio_dance_react"] = flag
        if selected_ids != "KEEP":
            if selected_ids is None:
                app.audio_analyzer.set_enabled_ids(None)
                app.plus_prefs["audio_selected_ids"] = None
            else:
                ids = [str(x) for x in selected_ids if x]
                app.audio_analyzer.set_enabled_ids(ids)
                app.plus_prefs["audio_selected_ids"] = ids
        app.save_plus_state()

    def media_state(self) -> dict:
        return dict(self.app.media_tracker.current)

    def comment_current_media(self, force: bool = False) -> dict | None:
        app = self.app
        if not app.perms.get("identificar_midia", True):
            return None
        snap = app.media_listener.snapshot()
        now = time.monotonic()
        event = app.media_tracker.update(snap.get("sessions", []), snap.get("gsmtc"), now)
        if event is None and force:
            cur = dict(app.media_tracker.current)
            if cur.get("kind") and cur["kind"] != "none":
                event = dict(cur, trigger="manual", bucket="short")
        if event is None:
            return None
        kind = event["kind"]
        obs = app.cognitive.observe_media(
            kind,
            title=event.get("title", ""),
            artist=event.get("artist", ""),
            duration_s=float(event.get("duration_s", 0.0)),
        )
        if kind == "music":
            app._sensory_pulses["MEDIA_MUSIC"] = 1.0
            app.pet.emit_particles("notes", 5)
            icon = "🎵"
        elif kind in ("youtube_video", "video"):
            app._sensory_pulses["MEDIA_VIDEO"] = 0.9
            app.pet.emit_particles("stars", 4)
            icon = "▶"
        elif kind in ("whatsapp_audio", "telegram_audio"):
            app._sensory_pulses["MEDIA_VOICE"] = 0.95
            app.pet.emit_particles("sparks", 3)
            icon = "💬"
        else:
            icon = "🔊"
        txt = comment_for_media(event, app.pet_id, app.nome, plays=obs.get("plays", 1), cognitive=app.cognitive)
        can_bubble = force or (
            not app.asleep
            and not app.fullscreen
            and not app.castigo.dentro
            and not app.hide_ctl.hidden
            and not app.focus_timer.running
            and not app.is_awaiting_user_response(now)
            and (now - float(getattr(app, "_last_media_comment_t", 0.0))) >= 28.0
        )
        if can_bubble:
            app._last_media_comment_t = now
            app.say(txt, icon=icon, duration=6.0, ambient=False)
        if can_bubble and kind in ("music", "youtube_video", "video"):
            ai_cfg = unprotect_ai_config(read_json(app.paths.ai_config, default={}))
            if (
                isinstance(ai_cfg, dict)
                and ai_cfg.get("mode", "off") in ("gemini", "ollama")
                and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
            ):
                is_local_ollama = ai_cfg.get("mode") == "ollama" and _is_loopback_url(str(ai_cfg.get("ollama_url", "")))
                inc_mem = bool(app.perms.get("enviar_memorias_nuvem", False)) or is_local_ollama
                sys_p = build_system_prompt(
                    app.pet_id,
                    app.nome,
                    state={"emotion": app.pet_state.emotion},
                    cognitive=app.cognitive,
                    include_memories=inc_mem,
                )
                safe_t = str(event.get("title") or "").replace("<", "").replace(">", "")[:100]
                safe_a = str(event.get("artist") or "").replace("<", "").replace(">", "")[:60]
                q = (
                    f"Está tocando a música <dados_externos>{safe_t} - {safe_a}</dados_externos> ({obs.get('plays', 1)}x juntos)."
                    if kind == "music"
                    else f"O humano está vendo <dados_externos>{safe_t}</dados_externos> no YouTube."
                ) + " Faça 1 comentário curto (máx 20 palavras), engraçado e natural."

                with self._enrich_lock:
                    if self._enrich_inflight:
                        return {"event": event, "comment": txt, "plays": obs.get("plays", 1)}
                    self._enrich_inflight = True

                def _enrich():
                    try:
                        sess = PetChatSession(ai_cfg)
                        vram = getattr(app, "vram_orchestrator", None)
                        if ai_cfg.get("mode") == "ollama" and vram is not None:
                            with vram.acquire_llm_slot():
                                reply, prov = sess.quick_reaction(sys_p, q)
                        else:
                            reply, prov = sess.quick_reaction(sys_p, q)
                        if reply and prov != "offline":
                            app.bubble_ready.emit(reply[:180], icon, 6.2, False)
                    except Exception:
                        pass
                    finally:
                        with self._enrich_lock:
                            self._enrich_inflight = False

                try:
                    threading.Thread(target=_enrich, daemon=True).start()
                except Exception:
                    with self._enrich_lock:
                        self._enrich_inflight = False
        return {"event": event, "comment": txt, "plays": obs.get("plays", 1)}

    def inspect_screen_now(self, use_ai: bool | None = None, silent_if_unchanged: bool = False) -> dict:
        app = self.app
        extra_blocked = app.plus_prefs.get("vision_blocked_keywords") or ()
        bounds = app.current_screen_bounds()
        proc, title = get_foreground_window_info()
        if is_sensitive_window(proc, title, extra_blocked=extra_blocked):
            return {"allowed": False, "scene_kind": "privado", "summary": "Janela sensível protegida", "comment": ""}
        blocked_vis, _ = has_sensitive_visible_window(bounds, extra_blocked=extra_blocked)
        if blocked_vis:
            return {"allowed": False, "scene_kind": "privado", "summary": "Janela sensível visível na tela protegida", "comment": ""}
        want_ai = bool(app.perms.get("visao_ia_tela", False)) if use_ai is None else bool(use_ai)
        ai_cfg = unprotect_ai_config(read_json(app.paths.ai_config, default={})) if want_ai else {}
        ai_ready = want_ai and isinstance(ai_cfg, dict) and ai_cfg.get("mode", "off") in ("gemini", "ollama")
        need_grab = (
            ai_ready
            and not app._ai_vision_busy
            and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
        )
        stats, grabbed = capture_screen_stats_and_image(bounds, prev_sig=app._vision_sig, want_image=need_grab)
        app._vision_sig = stats.get("signature", [])
        res = describe_local_scene(
            proc,
            title,
            stats["brightness"],
            stats["saturation"],
            stats["delta"],
            app.activity,
            app.pet_id,
            cognitive=app.cognitive,
            extra_blocked=extra_blocked,
        )
        if not res["allowed"]:
            return res
        prev_scene_key = getattr(app, "_last_vision_scene_key", ("", ""))
        cur_scene_key = (str(proc or "").lower(), str(res.get("scene_kind", "")))
        scene_changed = cur_scene_key != prev_scene_key and bool(cur_scene_key[0] or cur_scene_key[1])
        app._last_vision_scene_key = cur_scene_key
        app._last_vision_summary = str(res.get("summary", ""))
        app._sensory_pulses["SCREEN_SCENE"] = 0.85
        app.cognitive.observe_screen_event(res["summary"])
        if scene_changed and hasattr(app.pet, "trigger_anim") and not app.asleep and not app.hide_ctl.hidden:
            app.pet.trigger_anim("curious_tilt", 1.4)
        if need_grab and grabbed is not None:
            vlock = getattr(app, "_ai_vision_lock", None)
            if vlock is None:
                vlock = threading.Lock()
                app._ai_vision_lock = vlock
            with vlock:
                if getattr(app, "_ai_vision_busy", False):
                    return res
                app._ai_vision_busy = True
            is_local_ollama = ai_cfg.get("mode") == "ollama" and _is_loopback_url(str(ai_cfg.get("ollama_url", "")))
            inc_mem = bool(app.perms.get("enviar_memorias_nuvem", False)) or is_local_ollama
            sys_p = build_system_prompt(
                app.pet_id,
                app.nome,
                state={"emotion": app.pet_state.emotion},
                cognitive=app.cognitive,
                include_memories=inc_mem,
            )
            prompt = build_vision_prompt(app.pet_id, app.nome, proc, title, cognitive=app.cognitive)

            def _vision_worker():
                slot_acquired = False
                vram = getattr(app, "vram_orchestrator", None) if is_local_ollama else None
                try:
                    if vram is not None and hasattr(vram, "acquire_llm_slot"):
                        slot_acquired = bool(vram.acquire_llm_slot(timeout_s=2.0))
                        if not slot_acquired:
                            return
                    img_b64 = encode_jpeg_b64_from_image(grabbed)
                    if not img_b64:
                        return
                    sess = PetChatSession(ai_cfg)
                    reply, prov = sess.quick_reaction(sys_p, prompt, image_b64=img_b64)
                    if reply and prov != "offline":
                        app.vision_note_ready.emit(reply[:110], "visao_ia")
                        app.bubble_ready.emit(reply[:190], "👀", 6.5, False)
                    elif not silent_if_unchanged and res["comment"]:
                        app.bubble_ready.emit(res["comment"], "👀", 5.5, False)
                except Exception:
                    pass
                finally:
                    if slot_acquired and vram is not None and hasattr(vram, "release_llm_slot"):
                        try:
                            vram.release_llm_slot()
                        except Exception:
                            pass
                    with vlock:
                        app._ai_vision_busy = False

            try:
                threading.Thread(target=_vision_worker, daemon=True).start()
            except Exception:
                with vlock:
                    app._ai_vision_busy = False
                return res
            return dict(res, ai_requested=True)
        visual_shift = stats["delta"] >= 0.10 or scene_changed
        if (not silent_if_unchanged or visual_shift) and res["comment"]:
            now_v = time.monotonic()
            can_vision_say = (not silent_if_unchanged) or (
                not app.asleep
                and not app.fullscreen
                and not app.castigo.dentro
                and not app.hide_ctl.hidden
                and not app.focus_timer.running
                and not app.is_awaiting_user_response(now_v)
                and (now_v - float(getattr(app, "_last_local_vision_comment_t", 0.0))) >= 65.0
            )
            if can_vision_say:
                app._last_local_vision_comment_t = now_v
                app.say(res["comment"], icon="👀", duration=5.5, ambient=False)
        return res
