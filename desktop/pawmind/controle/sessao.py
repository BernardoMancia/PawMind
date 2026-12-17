import os
from .. import log as log_module
from ..log import log
import time
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from .. import config
from ..plataforma.autostart import is_autostart_enabled, set_autostart
from ..ui.ui import SettingsDialog


class SessaoMixin:
    def _congelado(self):
        return self.paused or not self.perms["ativo"] or self.wiping

    def apply_perms(self, new):
        was_active = bool(self.perms.get("ativo", True))
        was_routine = self.perms["rotina"]
        was_autostart = bool(self.perms.get("iniciar_windows", False))
        was_multi = bool(self.perms.get("multi_monitor", True))
        was_audio = bool(self.perms.get("ouvir_audio", True))
        was_media = bool(self.perms.get("identificar_midia", True))
        was_hide = bool(self.perms.get("esconder_janelas", False))
        was_asst = bool(self.perms.get("modo_assistente", True))
        self.store.update(new)
        now_active = bool(self.perms.get("ativo", True))
        if was_routine and not self.perms["rotina"]:
            self.timeline.close()
        now_autostart = bool(self.perms.get("iniciar_windows", False))
        if os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            if now_autostart != was_autostart or now_autostart != is_autostart_enabled():
                set_autostart(now_autostart)
        now_asst = bool(self.perms.get("modo_assistente", True))
        if hasattr(self, "assistant_director") and (now_asst != was_asst or now_asst != bool(self.assistant_director.enabled)):
            self.assistant_director.set_enabled(now_asst)
            hub = getattr(self, "plus_hub", None)
            if hub is not None and hasattr(hub, "_refresh_reminders_tab"):
                try:
                    hub._refresh_reminders_tab()
                except Exception:
                    pass
        now_audio = bool(self.perms.get("ouvir_audio", True)) and now_active
        if (now_audio != (was_audio and was_active)) and hasattr(self, "audio_listener"):
            if now_audio:
                self.audio_listener.start()
            else:
                self.audio_listener.stop()
                self.audio_analyzer.reset()
                self.pet.set_audio_level(0.0, 0.0, 0.0)
        now_media = bool(self.perms.get("identificar_midia", True)) and now_active
        if (now_media != (was_media and was_active)) and hasattr(self, "media_listener"):
            if now_media:
                self.media_listener.start()
            else:
                self.media_listener.stop()
        if hasattr(self, "mic_listener"):
            want_mic = now_active and bool(getattr(self, "plus_prefs", {}).get("mic_enabled", False))
            if want_mic and not self.mic_listener.enabled:
                self.mic_listener.start(str(getattr(self, "plus_prefs", {}).get("mic_device", "") or ""))
            elif not want_mic and self.mic_listener.enabled:
                self.mic_listener.stop()
        now_hide = bool(self.perms.get("esconder_janelas", False))
        if was_hide and not now_hide and hasattr(self, "hide_ctl") and self.hide_ctl.hidden:
            self.hide_ctl.exit_hide(time.monotonic(), int(self.pet.winId()), self.pet.body, hop=False)
            if hasattr(self, "ensure_overlays_on_top"):
                self.ensure_overlays_on_top(force=True)
        now_multi = bool(self.perms.get("multi_monitor", True))
        if was_multi and not now_multi and hasattr(self, "screen_svc"):
            self.screen_svc.rescue_entities(invalidate=False)
        if hasattr(self, "refresh_owner_identity"):
            self.refresh_owner_identity()
        if not was_active and now_active:
            ft = getattr(self, "frame_timer", None)
            if ft is not None and not ft.isActive() and not self._congelado():
                self.last_frame = time.monotonic()
                ft.start(16)
        self.prof = config.profile(self.perms)
        self.conditioning.rate = self.prof["cond_rate"]
        self._apply_settings()

    def _apply_settings(self):
        st = self.pet_state
        st.show_label = self.perms["modo_teste"] and self.perms["mostrar_emocao"]
        st.allow_drag = self.perms["arrastar"]
        st.allow_poke = self.perms["cutucar"]
        self.pet.weather_fx_enabled = bool(self.perms.get("efeitos_climaticos", True))
        self.update_visibility()

    def floats_allowed(self):
        return self.perms["modo_teste"] and self.floats_base()

    def floats_base(self):
        return (self.perms["ativo"] and not self.hidden
                and (not self.fullscreen or self.perms["tela_cheia"]))

    def update_visibility(self):
        visible = (
            self.perms["ativo"]
            and not self.hidden
            and (not self.fullscreen or self.perms["tela_cheia"])
        )
        if visible != self.pet.isVisible():
            self.pet.setVisible(visible)
            if not visible:
                self.behavior.drop_carried()
                self.pet.cancel_interaction()
                self.senses.set_dragging(False)
        self.mischief.set_visible(visible)
        if not self.perms["travessuras"] and self.mischief.things:
            self.clear_things()
        self.mesa.set_visible(visible)
        self.castigo.set_visible(visible)
        if not visible:
            self.revolucao.esconder()
        self.floats.sync(self.floats_allowed(), self.floats_base())
        self.protest_ctl.set_visible(visible, self.asleep)
        self.sad_ctl.set_visible(visible, self.asleep)
        if not visible:
            self.castigo.pausar(self.pet_state)
        bola_visivel = visible and self.perms["bolinha"] and not self.ball_stored
        if not bola_visivel:
            self.ball.cancel_drag()
        self.ball.setVisible(bola_visivel)
        if not visible or not self.perms["fogos"]:
            self.festa.fogos.recolher()
        if hasattr(self, "duo") and self.duo.active:
            self.duo.set_visible(visible)
        if not visible and hasattr(self, "speech_bubble"):
            self.speech_bubble.hide()
        if not visible and hasattr(self, "interactive_card"):
            self.interactive_card.hide()
        if not visible and hasattr(self, "meme_card"):
            self.meme_card.hide()
        tw = getattr(self, "toy_widgets", None)
        if isinstance(tw, dict):
            toy_pairs = list(tw.items())
        else:
            toy_pairs = [
                (tid, getattr(self, attr, None))
                for tid, attr in (
                    ("laser", "laser_toy"),
                    ("music_box", "music_box_toy"),
                    ("treat", "treat_toy"),
                    ("yarn_ball", "yarn_ball_toy"),
                    ("bubble_wand", "bubble_wand_toy"),
                    ("paper_plane", "paper_plane_toy"),
                    ("rubber_duck", "rubber_duck_toy"),
                    ("disco_ball", "disco_ball_toy"),
                    ("sketchpad", "sketchpad_toy"),
                    ("trampoline", "trampoline_toy"),
                    ("magic_dice", "magic_dice_toy"),
                )
            ]
        if not visible:
            for _tid, w in toy_pairs:
                if w is not None:
                    w.hide()
        else:
            if hasattr(self, "inventory"):
                for tid, w in toy_pairs:
                    if tid == "treat":
                        continue
                    if w is not None and self.inventory.is_out(tid):
                        w.show()
        self.tray.set_state(self.paused, self.hidden, self.perms["modo_teste"])
        if visible and hasattr(self, "ensure_overlays_on_top"):
            self.ensure_overlays_on_top(force=True)

    def open_settings(self):
        if self.settings and self.settings.isVisible():
            self.settings.raise_()
            return
        self.settings = SettingsDialog(self.perms, self.paths, first_run=False)
        self.settings.changed.connect(self.apply_perms)
        self.settings.wipe_all.connect(self.wipe_all_data)
        self.settings.history_wiped.connect(self.timeline.discard)
        self.settings.show()

    def toggle_floating(self):
        self.floats.toggle_tray(self.floats_allowed(), self.floats_base())

    def toggle_pause(self):
        self.paused = not self.paused
        now = time.monotonic()
        if self.paused:
            self._pausado_em = now
        else:
            if self._pausado_em is not None:
                parado = now - self._pausado_em
                self.memory.deslocar(parado)
                self.castigo.deslocar(parado)
                self.mesa.deslocar(parado)
                self._pausado_em = None
            self._ultimo_think = now
        self.festa.fogos.pausar(self.paused)
        ft = getattr(self, "frame_timer", None)
        if ft is not None:
            if self._congelado():
                ft.stop()
            elif not ft.isActive():
                self.last_frame = time.monotonic()
                ft.start(16)
        self.update_visibility()

    def menu_close(self):
        self.hidden = True
        self.update_visibility()

    def toggle_hidden(self):
        self.hidden = not self.hidden
        self.update_visibility()

    def clear_things(self):
        self.mischief_ctl.clear()

    def panic(self):
        self.store.panic()
        if hasattr(self, "audio_listener"):
            self.audio_listener.stop()
            if hasattr(self, "audio_analyzer"):
                self.audio_analyzer.reset()
            self.pet.set_audio_level(0.0, 0.0, 0.0)
        if hasattr(self, "media_listener"):
            self.media_listener.stop()
        if hasattr(self, "voice_engine"):
            self.voice_engine.stop()
        if hasattr(self, "mic_listener"):
            self.mic_listener.stop()
        if hasattr(self, "music_player"):
            self.music_player.stop()
        if hasattr(self, "jetpack") and (self.jetpack.flying or self.jetpack.landing):
            self.jetpack.stop(time.monotonic(), self.pet.body, cooldown=2.0)
            self.pet.jetpack_thrust = 0.0
            self.pet.jetpack_boost = 0.0
            self.pet.jetpack_flare = False
        if hasattr(self, "hide_ctl") and self.hide_ctl.hidden:
            self.hide_ctl.exit_hide(time.monotonic(), int(self.pet.winId()), self.pet.body, hop=False)
        self.pet.cancel_interaction()
        self.clear_things()
        self.protest_ctl.drop_sign()
        self.sad_ctl.drop_sign()
        if self.settings:
            self.settings.set_active(False)
        self.update_visibility()
        for timer in list(getattr(self, "_timers", ())):
            try:
                timer.stop()
            except Exception:
                pass
        if hasattr(self, "focus_timer"):
            try:
                self.focus_timer.stop()
            except Exception:
                pass
        ft = getattr(self, "frame_timer", None)
        if ft is not None:
            ft.stop()
        self.tray.icon.showMessage(
            config.APP_NOME, f"Pânico: {config.APP_NOME} desligado. Religue em Configurações.",
            QSystemTrayIcon.Warning, 4000,
        )

    def _stop_background_services(self):
        for timer in list(getattr(self, "_timers", ())):
            try:
                timer.stop()
            except Exception:
                pass
        if hasattr(self, "neural_worker"):
            try:
                self.neural_worker.stop()
            except Exception:
                pass
        if hasattr(self, "focus_timer"):
            try:
                self.focus_timer.stop()
            except Exception:
                pass
        if hasattr(self, "persistence"):
            try:
                self.persistence.shutdown()
            except Exception:
                pass
        if hasattr(self, "hybrid_cortex"):
            try:
                self.hybrid_cortex.shutdown(wait=True)
            except Exception:
                pass
        if hasattr(self, "pet_computer_svc"):
            try:
                self.pet_computer_svc.shutdown(save_state=not self.wiping, wait=bool(self.wiping))
            except Exception:
                pass
        for svc_attr in ("audio_listener", "media_listener", "voice_engine", "mic_listener", "music_player"):
            svc = getattr(self, svc_attr, None)
            if svc is not None:
                try:
                    svc.stop()
                except Exception:
                    pass
        if hasattr(self, "cuda_backend"):
            try:
                self.cuda_backend.release_vram()
            except Exception:
                pass
        if hasattr(self, "vector_memory"):
            try:
                self.vector_memory.close()
            except Exception:
                pass
        if hasattr(self, "central_bridge") and self.central_bridge is not None:
            try:
                log_module.set_sink(None)
                self.central_bridge.stop()
            except Exception:
                pass
        if hasattr(self, "sound"):
            try:
                self.sound.close()
            except Exception:
                pass

    def wipe_all_data(self):
        import shutil
        self.wiping = True
        self._stop_background_services()
        log_module.desligar_arquivo()
        falhas = []
        if self.paths.memory.exists():
            shutil.rmtree(self.paths.memory, onerror=lambda _f, caminho, _e: falhas.append(caminho))
        if falhas or self.paths.memory.exists():
            print(f"[dados] não consegui apagar tudo: {falhas or self.paths.memory}")
        else:
            print("[dados] tudo apagado pelo usuário")
        self.quit()

    def save_async(self):
        self.persistence.save_async()

    def save(self):
        self.persistence.save()

    def quit(self):
        if getattr(self, "_quitting", False):
            return
        self._quitting = True
        try:
            for timer in list(getattr(self, "_timers", ())):
                try:
                    timer.stop()
                except Exception:
                    pass
            pht = getattr(self, "_portal_hide_timer", None)
            if pht is not None:
                try:
                    pht.stop()
                except Exception:
                    pass
            if hasattr(self, "neural_worker"):
                try:
                    self.neural_worker.stop()
                except Exception:
                    pass
            if not self.wiping:
                try:
                    self.save()
                except Exception as err:
                    log(f"[app] erro ao salvar no encerramento: {err}")
            self._stop_background_services()
            try:
                from ..plataforma import parar_atalho
                parar_atalho()
            except Exception:
                pass
            for attr in (
                "pet", "ball",
                "speech_bubble", "interactive_card", "meme_card", "plus_hub", "emotion_debug_dialog", "pet_os_dialog",
                "laser_toy", "music_box_toy", "treat_toy", "yarn_ball_toy", "bubble_wand_toy", "paper_plane_toy",
                "rubber_duck_toy", "disco_ball_toy", "sketchpad_toy", "trampoline_toy", "magic_dice_toy",
                "brick_game", "slingshot_game", "bughunt_game", "standby_window", "settings",
            ):
                w = getattr(self, attr, None)
                if w is not None:
                    try:
                        w.close()
                    except Exception:
                        pass
            tw_close = getattr(self, "toy_widgets", None)
            if isinstance(tw_close, dict):
                for w in list(tw_close.values()):
                    if w is not None:
                        try:
                            w.close()
                        except Exception:
                            pass
            if hasattr(self, "floats") and hasattr(self.floats, "windows"):
                for fw in list(self.floats.windows.values()):
                    try:
                        fw.close()
                    except Exception:
                        pass
                self.floats.windows.clear()
            qapp = QApplication.instance()
            if qapp is not None and hasattr(self, "_on_screens_changed"):
                for sig_name in ("screenAdded", "screenRemoved"):
                    try:
                        getattr(qapp, sig_name).disconnect(self._on_screens_changed)
                    except Exception:
                        pass
            if hasattr(self, "castigo"):
                for c_attr in ("plaquinha", "cartaz"):
                    cw = getattr(self.castigo, c_attr, None)
                    if cw is not None:
                        try:
                            cw.close()
                        except Exception:
                            pass
            if hasattr(self, "duo"):
                try:
                    if getattr(self.duo, "bubble", None) is not None:
                        self.duo.bubble.close()
                    self.duo.stop()
                except Exception:
                    pass
            for ctrl_name, m_name in (("mesa", "fechar"), ("festa", "fechar"), ("revolucao", "fechar")):
                ctrl = getattr(self, ctrl_name, None)
                if ctrl is not None:
                    try:
                        getattr(ctrl, m_name)()
                    except Exception:
                        pass
            if not self.wiping:
                try:
                    self.protest_ctl.drop_sign()
                    self.sad_ctl.drop_sign()
                    if self.perms["rotina"]:
                        self.timeline.close()
                    self.mischief.clear()
                except Exception:
                    pass
        finally:
            try:
                self.tray.icon.hide()
            except Exception:
                pass
            QApplication.quit()
