from __future__ import annotations

from datetime import datetime, timedelta
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
DESKTOP_DIR = REPO_ROOT / "desktop"
OUT_DIR = REPO_ROOT / "docs" / "screenshots"

sys.path.insert(0, str(DESKTOP_DIR))


def _pump(app, ms: int = 250):
    end = time.monotonic() + ms / 1000.0
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.015)


def capture_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="pawmind_shots_"))
    os.environ["PAWMIND_DATA_DIR"] = str(tmp_dir)
    try:
        from PySide6.QtCore import Qt, QRectF
        from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen
        from PySide6.QtWidgets import QApplication

        from pawmind import config
        from pawmind.app import PawMindApp
        from pawmind.body.desenho_rosto import aparencia_de, draw_face
        from pawmind.core.emotion import EYE_SHAPES
        from pawmind.paths import Paths
        from pawmind.settings_store import SettingsStore
        from pawmind.ui.emotion_debug_dialog import EmotionDebugDialog
        from pawmind.ui.monitor import NeuralMonitor
        from pawmind.ui.plus_hub import PlusHubDialog

        qt_app = QApplication.instance() or QApplication([])
        paths = Paths(bundle_root=DESKTOP_DIR, data_root=tmp_dir)
        store = SettingsStore(paths)
        store.update(dict(config.DEFAULT_PERMISSIONS, pet="palacio", modo_assistente=True))

        paw = PawMindApp(store, paths=paths)
        paw.voice_engine.enabled = False
        paw.sound.enabled = False
        paw.set_owner_nickname("Viajante")
        paw.cognitive.observe_interaction("caress", reward=0.8)
        paw.cognitive.observe_interaction("chat", reward=0.7)
        paw.record_plus_event("caress", detail="Carinho inicial")
        paw.record_plus_event("chat", detail="Primeira conversa")

        now_dt = datetime.now()
        paw.reminders.add("Pausa para café e alongamento", (now_dt + timedelta(minutes=25)).timestamp(), recurrence="once")
        paw.reminders.add("Beber um copo d'água", (now_dt + timedelta(minutes=60)).timestamp(), recurrence="interval_min", interval_min=75)
        paw.reminders.add("Revisar tarefas e backup diário", (now_dt + timedelta(hours=3)).timestamp(), recurrence="daily")
        paw.reminders.add("Sessão de RPG / D&D com os amigos", (now_dt + timedelta(days=1)).timestamp(), recurrence="once")

        paw.pet_state.emotion = "feliz"
        paw.pet.day_night_enabled = False
        paw.pet._particles.clear()
        paw.pet.body.grounded = False
        paw.pet.jetpack_thrust = 0.95
        ap_jp = dict(paw.pet_def.get("aparencia") or {})
        acs = dict(ap_jp.get("acessorios") or {})
        acs["jetpack"] = "#546e7a"
        ap_jp["acessorios"] = acs
        paw.pet.aparencia = aparencia_de(ap_jp)
        paw.pet.move(260, 220)
        paw.pet.show()
        paw.say(
            "Opa, Viajante! Modo Assistente ativo: seus 4 lembretes estão em dia e o Jetpack pronto pra voar!",
            icon="⏰",
            duration=15.0,
            speak_voice=False,
        )
        paw.pet._particles.clear()
        _pump(qt_app, 180)
        paw.pet.body.grounded = False
        paw.pet.jetpack_thrust = 0.95
        paw.pet._particles.clear()
        paw.pet.update()
        _pump(qt_app, 100)

        shot1 = QImage(960, 540, QImage.Format_ARGB32)
        p1 = QPainter(shot1)
        p1.setRenderHint(QPainter.Antialiasing, True)
        bg1 = QLinearGradient(0, 0, 960, 540)
        bg1.setColorAt(0.0, QColor("#0d1526"))
        bg1.setColorAt(0.5, QColor("#152238"))
        bg1.setColorAt(1.0, QColor("#1b2b46"))
        p1.fillRect(0, 0, 960, 540, bg1)
        p1.setPen(QColor(255, 255, 255, 20))
        for gx in range(0, 960, 48):
            p1.drawLine(gx, 0, gx, 540)
        for gy in range(0, 540, 48):
            p1.drawLine(0, gy, 960, gy)

        pet_pm = paw.pet.grab()
        bub_pm = paw.speech_bubble.grab()
        p1.drawPixmap(370, 226, pet_pm)
        p1.drawPixmap(310, 74, bub_pm)

        p1.setPen(QColor("#94a3b8"))
        p1.setFont(QFont("Segoe UI", 10, QFont.Medium))
        p1.drawText(QRectF(24, 496, 912, 28), Qt.AlignLeft | Qt.AlignVCenter, f"PawMind v{config.APP_VERSAO} · Palacio Corleone (Corpo Inteiro Furry Animado + Assistente + Jetpack)")
        p1.end()
        shot1.save(str(OUT_DIR / "01-mascote-furry-palacio.png"))

        paw.speech_bubble.hide()
        paw.pet.hide()

        pets = ["palacio", "lupy", "dokkie", "delphy", "luke"]
        emos = [
            ("Andando", "feliz", False, False, {"walk_vx": 150.0, "walk_phase": 1.4, "grounded": True}),
            ("Acenando", "empolgado", False, True, {"anim": "wave_hello", "anim_prog": 0.45}),
            ("Esperando", "curioso", False, False, {"waiting_user": True, "sitting": True}),
            ("Carinho ^^", "feliz", True, False, {"sitting": True}),
            ("Jetpack", "empolgado", False, False, {"flying": True, "grounded": False, "jetpack_thrust": 0.95, "jetpack_phase": 0.7}),
            ("Dormindo", "dormindo", False, False, {"sitting": True}),
        ]
        cw, ch = 158, 174
        w2, h2 = len(emos) * cw + 148, len(pets) * ch + 74
        shot2 = QImage(w2, h2, QImage.Format_ARGB32)
        shot2.fill(QColor("#0f172a"))
        p2 = QPainter(shot2)
        p2.setRenderHint(QPainter.Antialiasing, True)
        p2.setPen(QColor("#e2e8f0"))
        p2.setFont(QFont("Segoe UI", 11, QFont.Bold))
        for ci, (elbl, *_) in enumerate(emos):
            p2.drawText(QRectF(132 + ci * cw, 16, cw, 34), Qt.AlignCenter, elbl)
        for ri, pid in enumerate(pets):
            pdef = config.load_pet(paths, pid)
            ap_p = aparencia_de(pdef.get("aparencia"))
            ap_jp_d = dict(pdef.get("aparencia") or {})
            acs_d = dict(ap_jp_d.get("acessorios") or {})
            acs_d["jetpack"] = "#546e7a"
            ap_jp_d["acessorios"] = acs_d
            ap_p_jp = aparencia_de(ap_jp_d)
            p2.setPen(QColor("#38bdf8"))
            p2.setFont(QFont("Segoe UI", 10, QFont.Bold))
            p2.drawText(QRectF(14, 58 + ri * ch, 112, ch), Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap, pdef["nome"])
            for ci, (_elbl, emo, car, spk, extra_kw) in enumerate(emos):
                rx = 132 + ci * cw
                ry = 58 + ri * ch
                p2.setPen(QPen(QColor("#24324a"), 1.2))
                p2.setBrush(QColor("#162135"))
                p2.drawRoundedRect(QRectF(rx + 6, ry + 6, cw - 12, ch - 12), 14, 14)
                p2.save()
                p2.translate(rx + cw / 2, ry + ch / 2 + 8)
                p2.scale(0.84, 0.84)
                draw_face(
                    p2,
                    dict(EYE_SHAPES.get(emo, EYE_SHAPES["observando"])),
                    (0.25, -0.1),
                    1.0,
                    emo,
                    carinho=car,
                    aparencia=(ap_p_jp if extra_kw.get("flying") else ap_p),
                    pet_id=pid,
                    hd_art=True,
                    art_dir=paths.art,
                    speaking=spk,
                    speech_phase=0.12,
                    now_t=1.2,
                    **extra_kw,
                )
                p2.restore()
        p2.end()
        shot2.save(str(OUT_DIR / "02-elenco-furry-expressoes.png"))

        cast_w, cast_h = 1280, 360
        cast_img = QImage(cast_w, cast_h, QImage.Format_ARGB32)
        pcast = QPainter(cast_img)
        pcast.setRenderHint(QPainter.Antialiasing, True)
        bg_c = QLinearGradient(0, 0, cast_w, cast_h)
        bg_c.setColorAt(0.0, QColor("#0b1222"))
        bg_c.setColorAt(0.5, QColor("#132038"))
        bg_c.setColorAt(1.0, QColor("#0d1729"))
        pcast.fillRect(0, 0, cast_w, cast_h, bg_c)
        col_w = cast_w / 5.0
        for idx_c, pid in enumerate(pets):
            pdef = config.load_pet(paths, pid)
            ap_c = aparencia_de(pdef.get("aparencia"))
            cx_c = col_w * idx_c + col_w * 0.5
            pcast.setPen(QPen(QColor("#24344e"), 1.5))
            pcast.setBrush(QColor("#131f34"))
            pcast.drawRoundedRect(QRectF(col_w * idx_c + 14, 18, col_w - 28, cast_h - 36), 18, 18)
            pcast.save()
            pcast.translate(cx_c, 188)
            pcast.scale(1.42, 1.42)
            draw_face(
                pcast,
                dict(EYE_SHAPES["feliz"]),
                (0.15, -0.08),
                1.0,
                "feliz",
                aparencia=ap_c,
                pet_id=pid,
                hd_art=True,
                art_dir=paths.art,
                anim=("wave_hello" if pid in ("palacio", "luke") else ""),
                anim_prog=0.45,
                now_t=0.8 + idx_c * 0.35,
            )
            pcast.restore()
            pcast.setPen(QColor("#e2e8f0"))
            pcast.setFont(QFont("Segoe UI", 12, QFont.Bold))
            pcast.drawText(QRectF(col_w * idx_c + 18, cast_h - 54, col_w - 36, 28), Qt.AlignCenter, pdef["nome"])
        pcast.end()
        cast_img.save(str(REPO_ROOT / "docs" / "assets" / "pawmind-cast.png"))

        hub = PlusHubDialog(paw, initial_tab=1)
        hub.resize(1020, 700)
        hub.move(80, 60)
        hub.show()
        _pump(qt_app, 350)
        hub.grab().save(str(OUT_DIR / "03-central-visual-e-voz.png"))

        hub.tabs.setCurrentIndex(11)
        hub.refresh_tab(11)
        _pump(qt_app, 300)
        hub.grab().save(str(OUT_DIR / "04-meus-lembretes-assistente.png"))

        hub.tabs.setCurrentIndex(4)
        hub.refresh_tab(4)
        hub.txt_chat_log.appendPlainText("Você: Oi Palacio! Me lembre daqui a 25 minutos de fazer uma pausa pro café!")
        hub.txt_chat_log.appendPlainText("Palacio Corleone [assistente]: Anotado! Lembrete agendado: Fazer uma pausa pro café (em 25 min).")
        hub.txt_chat_log.appendPlainText("Você: Como você está se sentindo agora?")
        hub.txt_chat_log.appendPlainText("Palacio Corleone [offline]: Opa, bora de pizza e papo bom! Estou feliz com 96% de energia e vigiando sua rotina!")
        _pump(qt_app, 300)
        chat_pm = hub.grab()

        dbg = EmotionDebugDialog(paw)
        dbg.resize(700, 700)
        dbg.move(140, 80)
        dbg.show()
        _pump(qt_app, 300)
        dbg_pm = dbg.grab()
        dbg.close()
        hub.close()

        combo = QImage(chat_pm.width() + dbg_pm.width() + 24, max(chat_pm.height(), dbg_pm.height()) + 24, QImage.Format_ARGB32)
        combo.fill(QColor("#0b1120"))
        pc = QPainter(combo)
        pc.drawPixmap(8, 12, chat_pm)
        pc.drawPixmap(chat_pm.width() + 16, 12, dbg_pm)
        pc.end()
        combo.save(str(OUT_DIR / "05-chat-e-debug-emocional.png"))

        mon = NeuralMonitor(paw, (0, 0))
        mon.resize(1040, 640)
        mon.move(100, 80)
        mon.show()
        _pump(qt_app, 350)
        mon.grab().save(str(OUT_DIR / "06-monitor-super-cerebro.png"))
        mon.close()

        for t in paw.findChildren(paw.frame_timer.__class__):
            t.stop()
        paw.tray.icon.hide()
        paw.pet.close()
        paw.speech_bubble.close()
        paw.interactive_card.close()
        paw.meme_card.close()
        for f in sorted(OUT_DIR.glob("*.png")):
            print(f"SHOT_OK: {f.name} ({f.stat().st_size // 1024} KB)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    capture_all()
