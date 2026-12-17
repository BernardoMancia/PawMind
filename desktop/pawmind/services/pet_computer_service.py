from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Signal

from ..core.news_radar import NewsRadarState, comment_headline
from ..core.pet_computer import (
    PETOS_APPS,
    DailyReportStore,
    build_daily_report,
    compose_melody,
    evaluate_system_health,
    fetch_quotes_brl,
    fetch_weather_open_meteo,
    parse_and_run_command,
    search_city_open_meteo,
)
from ..log import log


class PetComputerService(QObject):
    news_updated = Signal(dict)
    weather_updated = Signal(dict)
    quotes_updated = Signal(dict)
    health_updated = Signal(dict)
    petos_output = Signal(str, str)

    def __init__(self, app_ref):
        super().__init__()
        self.app = app_ref
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="pawmind-pawos")
        self.news_radar = NewsRadarState(app_ref.paths.news_cache)
        self.daily_reports = DailyReportStore(app_ref.pet_paths.daily_reports)
        self.active_app = ""
        self.pending_notebook_task = False
        self.weather: dict = {}
        self.quotes: dict = {}
        self.health: dict = {}
        self.last_melody: dict = {}
        self._busy_news = False
        self._busy_weather = False
        self._busy_quotes = False
        self._busy_health = False
        self._pending_seated_actions: list[dict] = []
        self._pending_fetch_announce: set[str] = set()
        self._pending_fetch_deadline = 0.0
        boot_t = time.monotonic()
        self._last_health_t = boot_t - 75.0
        self._last_weather_t = 0.0
        self._last_news_poll_t = boot_t - 165.0
        self._last_news_eval_t = boot_t
        self._last_health_alert_t = 0.0
        self.last_announced_article: dict | None = None
        self._closed = False
        self.news_updated.connect(self._on_news_ready)
        self.weather_updated.connect(self._on_weather_ready)
        self.quotes_updated.connect(self._on_quotes_ready)
        self.health_updated.connect(self._on_health_ready)

    def _is_offscreen(self) -> bool:
        return os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"

    def _estimate_read_duration(self, text: str, base_duration: float = 5.5) -> float:
        clean = str(text or "").strip()
        words = max(1, len(clean.split())) if clean else 1
        by_words = 2.2 + words * 0.42
        by_chars = 2.2 + len(clean) / 15.0
        return max(float(base_duration), min(24.0, max(by_words, by_chars)))

    def has_pending_work(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else float(now)
        if self._pending_fetch_announce and self._pending_fetch_deadline > 0.0 and t >= self._pending_fetch_deadline:
            self._pending_fetch_announce.clear()
            self.pending_notebook_task = False
        return bool(self.pending_notebook_task or self._pending_seated_actions or self._pending_fetch_announce)

    def _is_voice_busy(self) -> bool:
        app = self.app
        ve = getattr(app, "voice_engine", None)
        return bool(
            getattr(app, "_tts_speaking", False)
            or (ve is not None and (getattr(ve, "is_busy", False) or getattr(ve, "speaking", False)))
        )

    def is_reading_active(self, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else float(now)
        app = self.app
        speaking = self._is_voice_busy()
        bubble = getattr(app, "speech_bubble", None)
        bubble_vis = bool(bubble is not None and bubble.isVisible())
        pending = self.has_pending_work(t)
        return app.mesa.is_reading_locked(
            t,
            speaking=speaking,
            bubble_visible=bubble_vis,
            pending_work=pending,
        )

    def cancel_pending_actions(self):
        self._pending_seated_actions.clear()
        self._pending_fetch_announce.clear()
        self.pending_notebook_task = False
        self._pending_fetch_deadline = 0.0

    def _prepare_petos_walk(self, app_id: str, *, auto: bool = False) -> tuple[bool, bool]:
        app = self.app
        if self._closed or app.castigo.dentro:
            return False, False
        if auto and app.mesa.escondido and app.inventory.is_locked("notebook"):
            return False, False
        now = time.monotonic()
        was_same = (self.active_app == app_id) and (app.mesa.approaching or app.mesa.sentado)
        self.active_app = app_id
        app.mesa.caderno.set_active_app(app_id)
        if app.mesa.escondido:
            app.mesa.alternar_notebook()
        if not app.inventory.is_out("notebook"):
            app.inventory.set_out("notebook", True, auto=auto)
            app.update_visibility()
        if app.asleep:
            app.sleep.wake(startled=False)
        if hasattr(app, "hide_ctl") and app.hide_ctl.hidden:
            app.hide_ctl.exit_hide(now, int(app.pet.winId()), app.pet.body, hop=False)
        if hasattr(app, "jetpack") and (app.jetpack.flying or app.jetpack.landing):
            app.jetpack.stop(now, app.pet.body, cooldown=4.0)
            app.pet.jetpack_thrust = 0.0
        if hasattr(app, "inventory_ctl"):
            app.inventory_ctl.play_focus = None
            app.inventory_ctl.note_notebook_activity(now)
        if hasattr(app, "behavior"):
            app.behavior.target_x = None
            app.behavior.travel_target_screen = None
            app.behavior._walk_deadline = 0.0
        app._bubble_expects_reply = False
        already_seated = app.mesa.request_approach(
            now,
            body=app.pet.body,
            required=True,
            max_sit_s=24.0,
        )
        app.pet_state.going_to_desk = app.mesa.approaching
        if not was_same:
            app.record_plus_event("petos_app", detail=f"PawOS: {PETOS_APPS.get(app_id, {}).get('nome', app_id)}")
        return True, already_seated

    def _run_when_seated(
        self,
        app_id: str,
        action_fn,
        *,
        read_text: str = "",
        min_duration: float = 5.0,
        leave_after: bool = True,
        auto: bool = False,
        dedupe_key: str = "",
    ) -> bool:
        ok, already_seated = self._prepare_petos_walk(app_id, auto=auto)
        if not ok:
            return False
        now = time.monotonic()
        read_s = self._estimate_read_duration(read_text, base_duration=min_duration)
        if already_seated and self.app.mesa.sentado:
            self.app.mesa.begin_reading(now, min_duration=read_s, leave_after=leave_after)
            action_fn()
            return True
        if dedupe_key:
            self._pending_seated_actions = [
                it for it in self._pending_seated_actions if it.get("dedupe_key") != dedupe_key
            ]
        self._pending_seated_actions.append(
            {
                "app_id": app_id,
                "fn": action_fn,
                "read_s": read_s,
                "leave_after": bool(leave_after),
                "dedupe_key": dedupe_key,
                "created_at": now,
            }
        )
        if len(self._pending_seated_actions) > 6:
            self._pending_seated_actions = self._pending_seated_actions[-6:]
        return False

    def on_pet_seated(self, now: float | None = None):
        if self._closed or not self.app.mesa.sentado:
            return
        t = time.monotonic() if now is None else float(now)
        if self._pending_seated_actions:
            act = self._pending_seated_actions.pop(0)
            self.active_app = act["app_id"]
            self.app.mesa.caderno.set_active_app(act["app_id"])
            self.app.mesa.begin_reading(t, min_duration=act["read_s"], leave_after=act["leave_after"])
            if hasattr(self.app, "inventory_ctl"):
                self.app.inventory_ctl.note_notebook_activity(t)
            act["fn"]()
        elif self._pending_fetch_announce or self.pending_notebook_task:
            self.app.mesa.begin_reading(t, min_duration=2.5, leave_after=True)

    def tick_seated(self, now: float):
        app = self.app
        if self._closed or not app.mesa.sentado:
            return
        speaking = self._is_voice_busy()
        bubble = getattr(app, "speech_bubble", None)
        if app.mesa._reading_session and speaking and bubble is not None and bubble.isVisible():
            bubble._until = max(float(bubble._until), now + 0.65)
        bubble_vis = bool(bubble is not None and bubble.isVisible())
        if self._pending_seated_actions and not speaking and not bubble_vis and now >= app.mesa._reading_until:
            self.on_pet_seated(now)
            return
        pending = self.has_pending_work(now)
        focus_on = bool(getattr(app, "focus_timer", None) and app.focus_timer.running)
        if app.mesa.should_leave_after_reading(
            now,
            speaking=speaking,
            bubble_visible=bubble_vis,
            pending_work=pending,
            focus_active=focus_on,
        ):
            app.mesa.levantar(now, cooldown_s=28.0)
            app.pet_state.at_desk = False
            app.pet_state.going_to_desk = False
            app.pet_state.desk_top = None
            app.pet_state.sitting = False
            left_x = app.current_screen_bounds()[0] + 220.0
            app.pet.body.jump(-120.0 if app.pet.body.x > left_x else 120.0, -240.0)
            app.behavior.next_roam = min(app.behavior.next_roam, now + 0.5)

    def save(self):
        if self.news_radar.dirty:
            self.news_radar.save()
        if self.daily_reports.dirty:
            self.daily_reports.save()

    def reload_for_pet(self):
        self.daily_reports = DailyReportStore(self.app.pet_paths.daily_reports)

    def shutdown(self, save_state: bool = True, wait: bool = False):
        self._closed = True
        self.cancel_pending_actions()
        if save_state and not getattr(self.app, "wiping", False):
            try:
                self.save()
            except Exception:
                pass
        try:
            self.executor.shutdown(wait=bool(wait), cancel_futures=True)
        except Exception:
            pass

    def _activate_notebook(self, app_id: str, *, auto: bool = False):
        self._prepare_petos_walk(app_id, auto=auto)

    def refresh_news_async(self, announce: bool = False):
        if self._closed or self._busy_news or not self.app.perms.get("noticias_ptbr", True):
            return
        if announce:
            ok, _seated = self._prepare_petos_walk("news", auto=False)
            if not ok:
                return
            self._pending_fetch_announce.add("news")
            self._pending_fetch_deadline = time.monotonic() + 25.0
            self.pending_notebook_task = True
        self._busy_news = True

        def _work():
            try:
                res = self.news_radar.refresh()
                if not self._closed and not getattr(self.app, "wiping", False):
                    self.news_radar.save()
                res["announce"] = announce
                if not self._closed:
                    self.news_updated.emit(res)
            except Exception as err:
                log(f"[petos] erro ao buscar notícias PT-BR: {err}")
                if not self._closed:
                    self.news_updated.emit({"ok": False, "error": str(err), "announce": announce})
            finally:
                self._busy_news = False

        try:
            self.executor.submit(_work)
        except RuntimeError:
            self._busy_news = False
            self._pending_fetch_announce.discard("news")
            self.pending_notebook_task = False

    def _on_news_ready(self, res: dict):
        self._pending_fetch_announce.discard("news")
        self.pending_notebook_task = False
        if res.get("ok") and res.get("announce"):
            self.announce_next_headline(force=True)
        if self.app.plus_hub is not None and self.app.plus_hub.isVisible():
            self.app.plus_hub._refresh_news_tab()

    def announce_next_headline(self, force: bool = False, reason: str = "", *, auto: bool = False) -> dict | None:
        if not self.app.perms.get("noticias_ptbr", True):
            return None
        cog = getattr(self.app, "cognitive", None)
        art = self.news_radar.next_unread(force=force, cognitive=cog)
        if art is None:
            return None
        owner = cog.get_owner_name() if cog is not None and hasattr(cog, "get_owner_name") else ""
        msg = comment_headline(
            art,
            pet_id=self.app.pet_id,
            pet_name=self.app.nome,
            owner_name=owner,
            autonomous_reason=reason,
        )

        def _deliver():
            self.news_radar.mark_shown(art)
            self.app.save_plus_state()
            self.last_announced_article = dict(art)
            self.app.sound.play("news")
            self.app.mesa.caderno.set_active_app("news")
            if hasattr(self.app.pet, "trigger_anim"):
                self.app.pet.trigger_anim("curious_tilt", 2.0)
            self.app.record_plus_event("news_read", detail=art.get("title", "")[:60])
            self.app.say(
                msg,
                icon="📰",
                duration=9.0,
                action_url=art.get("link", ""),
                action_label="Clique para abrir matéria PT-BR ↗",
                ambient=False,
            )

        self._run_when_seated(
            "news",
            _deliver,
            read_text=msg,
            min_duration=9.0,
            leave_after=True,
            auto=auto,
            dedupe_key="news_headline",
        )
        return art

    def on_headline_clicked(self, url: str):
        art = self.last_announced_article
        cog = getattr(self.app, "cognitive", None)
        if art is None or cog is None:
            return
        if art.get("link") == url:
            if hasattr(cog, "learn_concepts_from_text"):
                cog.learn_concepts_from_text(f"{art.get('title', '')} {art.get('category', '')}", weight=1.4)
            if hasattr(cog, "record_contextual_feedback"):
                cog.record_contextual_feedback("news_cat", str(art.get("category", "")).lower(), 0.85)
            if hasattr(cog, "observe_attention"):
                cog.observe_attention(True, weight=1.5)
            if hasattr(self.app, "brain"):
                nw = getattr(self.app, "neural_worker", None)
                lr = self.app.prof["learn_rate"]
                if nw is not None and getattr(nw, "active", False):
                    nw.enqueue_call(lambda: self.app.brain.learn(0.30, 1.0, lr))
                else:
                    self.app.brain.learn(0.30, 1.0, lr)

    def refresh_weather_async(self, city_query: str = "", announce: bool = False):
        if self._closed or self._busy_weather or not self.app.perms.get("clima_tempo_real", True):
            return
        if announce:
            ok, _seated = self._prepare_petos_walk("weather", auto=False)
            if not ok:
                return
            self._pending_fetch_announce.add("weather")
            self._pending_fetch_deadline = time.monotonic() + 25.0
        self._busy_weather = True
        prefs = self.app.plus_prefs
        city = str(city_query or prefs.get("weather_city") or "São Paulo").strip()
        lat = float(prefs.get("weather_lat", -23.5505) or -23.5505)
        lon = float(prefs.get("weather_lon", -46.6333) or -46.6333)
        do_geocode = bool(city_query.strip())

        def _work():
            nonlocal city, lat, lon
            try:
                if do_geocode:
                    found = search_city_open_meteo(city)
                    if not found:
                        if not self._closed:
                            self.weather_updated.emit({"ok": False, "error": f"Cidade '{city}' não encontrada.", "announce": announce})
                        return
                    city = found["name"]
                    lat = found["lat"]
                    lon = found["lon"]
                data = fetch_weather_open_meteo(lat, lon, city_name=city)
                data["ok"] = True
                data["announce"] = announce
                if not self._closed:
                    self.weather_updated.emit(data)
            except Exception as err:
                log(f"[petos] erro ao consultar clima: {err}")
                if not self._closed:
                    self.weather_updated.emit({"ok": False, "error": str(err), "announce": announce})
            finally:
                self._busy_weather = False

        try:
            self.executor.submit(_work)
        except RuntimeError:
            self._busy_weather = False
            self._pending_fetch_announce.discard("weather")

    def _on_weather_ready(self, data: dict):
        self._pending_fetch_announce.discard("weather")
        if not data.get("ok"):
            if data.get("announce"):
                err_txt = data.get("error", "Não consegui ver o clima agora.")
                self._run_when_seated(
                    "weather",
                    lambda: self.app.say(err_txt, icon="⛅", duration=4.5),
                    read_text=err_txt,
                    min_duration=4.5,
                    leave_after=True,
                    dedupe_key="weather",
                )
            return
        self.weather = dict(data)
        self.app.plus_prefs["weather_city"] = data["city"]
        self.app.plus_prefs["weather_lat"] = data["lat"]
        self.app.plus_prefs["weather_lon"] = data["lon"]
        self.app.pet.weather_fx = data.get("mood", "")
        self.app.pet.weather_fx_enabled = bool(self.app.perms.get("efeitos_climaticos", True))
        self.app.pet.has_umbrella = self.app.shop.has_item("guarda_chuva")
        self.app.pet.has_scarf = self.app.shop.has_item("cachecol")
        self.app.pet.update()
        self.app.save_plus_state()
        summary = data.get("summary", "")
        self.petos_output.emit("weather", summary)
        if data.get("announce"):
            def _deliver():
                self.app.sound.play("weather")
                self.app.say(summary, icon="⛅", duration=6.5)

            self._run_when_seated(
                "weather",
                _deliver,
                read_text=summary,
                min_duration=6.5,
                leave_after=True,
                dedupe_key="weather",
            )

    def refresh_quotes_async(self, announce: bool = False):
        if self._closed or self._busy_quotes or not self.app.perms.get("cotacoes_mercado", True):
            return
        if announce:
            ok, _seated = self._prepare_petos_walk("markets", auto=False)
            if not ok:
                return
            self._pending_fetch_announce.add("markets")
            self._pending_fetch_deadline = time.monotonic() + 25.0
        self._busy_quotes = True

        def _work():
            try:
                data = fetch_quotes_brl()
                data["ok"] = True
                data["announce"] = announce
                if not self._closed:
                    self.quotes_updated.emit(data)
            except Exception as err:
                log(f"[petos] erro ao consultar cotações: {err}")
                if not self._closed:
                    self.quotes_updated.emit({"ok": False, "error": str(err), "announce": announce})
            finally:
                self._busy_quotes = False

        try:
            self.executor.submit(_work)
        except RuntimeError:
            self._busy_quotes = False
            self._pending_fetch_announce.discard("markets")

    def _on_quotes_ready(self, data: dict):
        self._pending_fetch_announce.discard("markets")
        if not data.get("ok"):
            if data.get("announce"):
                err_txt = data.get("error", "Cotações indisponíveis agora.")
                self._run_when_seated(
                    "markets",
                    lambda: self.app.say(err_txt, icon="💱", duration=4.5),
                    read_text=err_txt,
                    min_duration=4.5,
                    leave_after=True,
                    dedupe_key="markets",
                )
            return
        self.quotes = dict(data)
        summary = data.get("summary", "")
        self.petos_output.emit("markets", summary)
        if data.get("announce"):
            def _deliver():
                self.app.sound.play("coin")
                self.app.say(summary, icon="💱", duration=6.5)

            self._run_when_seated(
                "markets",
                _deliver,
                read_text=summary,
                min_duration=6.5,
                leave_after=True,
                dedupe_key="markets",
            )

    def _collect_health_sample(self) -> dict:
        cpu_pct = ram_pct = disk_pct = battery_pct = None
        plugged = None
        try:
            import psutil
            cpu_pct = float(psutil.cpu_percent(interval=None))
            ram_pct = float(psutil.virtual_memory().percent)
            disk_pct = float(psutil.disk_usage(os.path.abspath(os.sep)).percent)
            bat = psutil.sensors_battery()
            if bat is not None:
                battery_pct = float(bat.percent)
                plugged = bool(bat.power_plugged)
        except Exception:
            pass
        return evaluate_system_health(
            cpu_pct=cpu_pct,
            ram_pct=ram_pct,
            disk_pct=disk_pct,
            battery_pct=battery_pct,
            plugged=plugged,
        )

    def check_health_async(self, announce_alerts: bool = False):
        if self._closed or self._busy_health:
            return
        self._busy_health = True

        def _work():
            try:
                data = self._collect_health_sample()
                data["_announce_alerts"] = bool(announce_alerts)
                if not self._closed:
                    self.health_updated.emit(data)
            except Exception:
                pass
            finally:
                self._busy_health = False

        try:
            self.executor.submit(_work)
        except RuntimeError:
            self._busy_health = False

    def check_health_now(self, announce_alerts: bool = False) -> dict:
        data = self._collect_health_sample()
        self.health = data
        self.health_updated.emit(data)
        now = time.monotonic()
        if announce_alerts and data["alerts"] and (now - self._last_health_alert_t >= 300.0):
            self._last_health_alert_t = now
            alert_txt = data["alerts"][0]

            def _deliver():
                self.app.sound.play("alert")
                self.app.say(alert_txt, icon="💻", duration=6.0)

            self._run_when_seated(
                "health",
                _deliver,
                read_text=alert_txt,
                min_duration=6.0,
                leave_after=True,
                auto=True,
                dedupe_key="health_alert",
            )
        return data

    def _on_health_ready(self, data: dict):
        if isinstance(data, dict):
            announce = bool(data.pop("_announce_alerts", False))
            self.health = data
            self.petos_output.emit("health", data.get("summary", ""))
            now = time.monotonic()
            if announce and data.get("alerts") and (now - self._last_health_alert_t >= 300.0):
                self._last_health_alert_t = now
                alert_txt = data["alerts"][0]

                def _deliver():
                    self.app.sound.play("alert")
                    self.app.say(alert_txt, icon="💻", duration=6.0)

                self._run_when_seated(
                    "health",
                    _deliver,
                    read_text=alert_txt,
                    min_duration=6.0,
                    leave_after=True,
                    auto=True,
                    dedupe_key="health_alert",
                )

    def compose_and_play(self, *, announce_text: str = "", auto: bool = False) -> dict:
        mel = compose_melody(mood=self.app.pet_state.emotion)
        self.last_melody = mel

        def _deliver():
            self.app.sound.play_notes(mel["notes"])
            self.app.pet.emit_particles("notes", 8)
            self.app.pet.start_dance(3.0)
            if self.app.music_box_toy.isVisible():
                self.app.music_box_toy.mark_playing(3.0)
            if announce_text:
                self.app.say(announce_text, icon="🎵", duration=4.8)

        self._run_when_seated(
            "studio",
            _deliver,
            read_text=announce_text or mel["title"],
            min_duration=4.8 if announce_text else 3.5,
            leave_after=True,
            auto=auto,
            dedupe_key="studio",
        )
        return mel

    def generate_daily_report(self) -> dict:
        app = self.app
        tasks = app.routine.get("tasks", [])
        done = sum(1 for t in tasks if isinstance(t, dict) and t.get("done"))
        top_track = ""
        tracks = (app.cognitive.media_memory.get("tracks") or {})
        if tracks:
            top_track = max(tracks.items(), key=lambda kv: kv[1].get("plays", 0))[0]
        report = build_daily_report(
            pet_name=app.nome,
            level=app.progression.level,
            xp=app.progression.xp,
            coins=app.shop.coins,
            iq=app.cognitive.iq_score(),
            emotion=app.pet_state.emotion,
            water_today=int(app.routine.get("water_today", 0) or 0),
            tasks_done=done,
            tasks_total=len(tasks),
            news_read=self.news_radar.total_read,
            focus_sessions=int(app.progression.stats.get("focus_done", 0)),
            favorite_track=top_track,
            weather_summary=self.weather.get("summary", ""),
        )
        self.daily_reports.add_report(report)
        self.daily_reports.save()
        app.record_plus_event("daily_report", detail="Gerou Cápsula Diária")
        return report

    def run_app_on_notebook(self, app_id: str, arg: str = "", *, auto: bool = False) -> str:
        ok, _already_seated = self._prepare_petos_walk(app_id, auto=auto)
        if not ok:
            return "Não foi possível usar o notebook PawOS agora."
        if app_id == "news":
            if self.news_radar.articles:
                art = self.announce_next_headline(force=True, auto=auto)
                if art:
                    return f"{art['publisher']}: {art['title']}\n{art['link']}"
            if not self._is_offscreen():
                self.refresh_news_async(announce=True)
            return "Indo até o notebook buscar notícias atualizadas em português..."
        if app_id == "health":
            h = self.check_health_now(announce_alerts=False)
            say_txt = f"Saúde do PC: {h['summary']}"
            self._run_when_seated(
                "health",
                lambda: self.app.say(say_txt, icon="💻", duration=5.5),
                read_text=say_txt,
                min_duration=5.5,
                leave_after=True,
                auto=auto,
                dedupe_key="health",
            )
            extra = ("\nAlertas:\n• " + "\n• ".join(h["alerts"])) if h["alerts"] else "\nTudo estável!"
            return f"{h['summary']}{extra}"
        if app_id == "weather":
            if not self._is_offscreen():
                self.refresh_weather_async(city_query=arg, announce=True)
            if self.weather and not arg:
                summary = self.weather.get("summary", "")
                if self._is_offscreen() and summary:
                    self._run_when_seated(
                        "weather",
                        lambda: (self.app.sound.play("weather"), self.app.say(summary, icon="⛅", duration=6.5)),
                        read_text=summary,
                        min_duration=6.5,
                        leave_after=True,
                        auto=auto,
                        dedupe_key="weather",
                    )
                return summary
            return f"Consultando clima em tempo real para '{arg or self.app.plus_prefs.get('weather_city', 'São Paulo')}'..."
        if app_id == "markets":
            if not self._is_offscreen():
                self.refresh_quotes_async(announce=True)
            if self.quotes:
                summary = self.quotes.get("summary", "")
                if self._is_offscreen() and summary:
                    self._run_when_seated(
                        "markets",
                        lambda: (self.app.sound.play("coin"), self.app.say(summary, icon="💱", duration=6.5)),
                        read_text=summary,
                        min_duration=6.5,
                        leave_after=True,
                        auto=auto,
                        dedupe_key="markets",
                    )
                return summary
            return "Consultando cotações Dólar, Euro e Bitcoin em BRL..."
        if app_id == "focus":
            mins = 25
            if arg.isdigit():
                mins = max(5, min(90, int(arg)))
            ft = self.app.focus_timer
            if ft.running:
                ft.stop()
                txt = "Sessão de foco pausada no notebook!"
                self._run_when_seated(
                    "focus",
                    lambda: self.app.say(txt, icon="⏱", duration=4.0),
                    read_text=txt,
                    min_duration=4.0,
                    leave_after=True,
                    auto=auto,
                    dedupe_key="focus",
                )
                return "Sessão de foco pausada."
            ft.start(mins)
            txt = f"Foco Pomodoro de {mins} min iniciado no notebook!"
            self._run_when_seated(
                "focus",
                lambda: self.app.say(txt, icon="⏱", duration=4.5),
                read_text=txt,
                min_duration=4.5,
                leave_after=False,
                auto=auto,
                dedupe_key="focus",
            )
            return f"Foco Pomodoro iniciado ({mins} min)."
        if app_id == "studio":
            mel = compose_melody(mood=self.app.pet_state.emotion)
            self.last_melody = mel
            say_txt = f"Compus '{mel['title']}' no Estúdio PawOS!"

            def _deliver_studio():
                self.app.sound.play_notes(mel["notes"])
                self.app.pet.emit_particles("notes", 8)
                self.app.pet.start_dance(3.0)
                if self.app.music_box_toy.isVisible():
                    self.app.music_box_toy.mark_playing(3.0)
                self.app.say(say_txt, icon="🎵", duration=4.8)

            self._run_when_seated(
                "studio",
                _deliver_studio,
                read_text=say_txt,
                min_duration=4.8,
                leave_after=True,
                auto=auto,
                dedupe_key="studio",
            )
            return f"Tocando composição original: {mel['title']} ({len(mel['notes'])} notas)."
        return "App PawOS desconhecido."

    def execute_terminal_command(self, line: str) -> dict:
        app = self.app

        def _backpack_summary(_arg: str) -> str:
            rows = []
            for it in app.inventory.catalog_status():
                if not it["owned"]:
                    st = "Bloqueado (Loja)"
                else:
                    st = "Na tela" if it["out"] else "Na mochila"
                lk = " [Travado]" if it["locked"] else ""
                rows.append(f"- {it['nome']} ({it['id']}): {st}{lk}")
            return "\n".join(rows)

        def _take(item_id: str) -> str:
            _ok, msg = app.inventory_ctl.request_take(item_id, auto=False, announce=True)
            return msg

        def _stow(item_id: str) -> str:
            _ok, msg = app.inventory_ctl.request_stow(item_id, auto=False, walk_first=True, announce=True)
            return msg

        handlers = {
            "news": lambda a: self.run_app_on_notebook("news", a),
            "weather": lambda a: self.run_app_on_notebook("weather", a),
            "markets": lambda a: self.run_app_on_notebook("markets", a),
            "health": lambda a: self.run_app_on_notebook("health", a),
            "focus": lambda a: self.run_app_on_notebook("focus", a),
            "studio": lambda a: self.run_app_on_notebook("studio", a),
            "report": lambda _a: self.generate_daily_report()["text"],
            "backpack": _backpack_summary,
            "take": _take,
            "stow": _stow,
            "coins": lambda _a: f"Saldo atual: {app.shop.coins} PawCoins (Total ganho: {app.shop.total_earned} · Petiscos: {app.shop.treats_stock})",
        }
        return parse_and_run_command(line, handlers)

    def tick_periodic(self, now: float):
        app = self.app
        if self._closed or app.asleep or app.fullscreen:
            return
        if app.perms.get("monitor_saude_pc", True) and (now - self._last_health_t >= 90.0):
            self._last_health_t = now
            if self._is_offscreen():
                self.check_health_now(announce_alerts=True)
            else:
                self.check_health_async(announce_alerts=True)
        if self._is_offscreen():
            return
        if app.perms.get("clima_tempo_real", True) and (now - self._last_weather_t >= 1800.0):
            self._last_weather_t = now
            self.refresh_weather_async(announce=False)
        if app.perms.get("noticias_ptbr", True):
            refresh_gap = 1500.0 if self.news_radar.read_mode == "autonomous" else max(600.0, float(self.news_radar.interval_min) * 60.0)
            if now - self._last_news_poll_t >= refresh_gap or (not self.news_radar.articles and now - self._last_news_poll_t >= 180.0):
                self._last_news_poll_t = now
                self.refresh_news_async(announce=False)
            elif self.news_radar.auto_announce and self.news_radar.articles and (now - self._last_news_eval_t >= 15.0):
                self._last_news_eval_t = now
                autonomy_lvl = str(app.plus_prefs.get("autonomy_level", "full"))
                if autonomy_lvl == "manual" and self.news_radar.read_mode == "autonomous":
                    return
                cog = getattr(app, "cognitive", None)
                art_cand, rel = self.news_radar.pick_best_unread(cognitive=cog, force=False)
                if art_cand is not None:
                    rates = app.brain.pool_rates() if hasattr(app, "brain") else {}
                    cur_hz = float(rates.get("CURIOSITY_NET", 0.0)) + float(rates.get("CURIOUS", 0.0)) * 0.5
                    bored = float(app.drives.channels().get("BOREDOM", 0.0)) if hasattr(app, "drives") else 0.0
                    recep = cog.attention_receptivity() if cog is not None and hasattr(cog, "attention_receptivity") else 0.65
                    nerd = float(cog.traits.get("nerd", 50.0)) if cog is not None else 50.0
                    focus_on = bool(getattr(app, "focus_timer", None) and app.focus_timer.running)
                    decision = self.news_radar.evaluate_autonomous_read(
                        curiosity_hz=cur_hz,
                        boredom=bored,
                        receptivity=recep,
                        nerd_trait=nerd,
                        top_relevance=rel,
                        blocked=(
                            app.castigo.dentro
                            or app.fullscreen
                            or app.asleep
                            or focus_on
                            or app.mesa.approaching
                            or self.is_reading_active(now)
                            or bool(getattr(app, "keyboard_active", False))
                            or (hasattr(app, "is_awaiting_user_response") and app.is_awaiting_user_response())
                        ),
                    )
                    if decision["should_read"]:
                        self.announce_next_headline(force=True, reason=decision["reason"], auto=True)
