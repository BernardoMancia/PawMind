import os

for _env_k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import argparse
import signal
import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog

from pawmind import config
from pawmind import log as log_module
from pawmind.app import PawMindApp
from pawmind.log import log
from pawmind.paths import Paths
from pawmind.plataforma.autostart import set_autostart
from pawmind.plataforma.single_instance import SingleInstanceGuard
from pawmind.settings_store import SettingsStore
from pawmind.ui.onboarding import Onboarding
from pawmind.ui.ui import SettingsDialog, face_icon


def _install_excepthook(on_interrupt=None):
    orig_hook = sys.excepthook

    def _hook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            if callable(on_interrupt):
                on_interrupt()
            return
        try:
            tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            log(f"[erro-nao-tratado] {tb_text.strip()}")
        except Exception:
            pass
        orig_hook(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook


def _app_window_icon(paths: Paths) -> QIcon:
    ico = paths.comum / "pawmind.ico"
    if ico.is_file():
        ic = QIcon(str(ico))
        if not ic.isNull():
            return ic
    return face_icon()


def main():
    parser = argparse.ArgumentParser(description="PawMind")
    parser.add_argument("--direto", action="store_true", help="pula a tela inicial")
    parser.add_argument("--screensaver", action="store_true", help="abre direto no Modo Descanso animado")
    parser.add_argument("--sair-em", type=float, default=0.0, help="fecha sozinho após N segundos (teste)")
    parser.add_argument("--multi-instancia", action="store_true", help="permite abrir múltiplas instâncias")
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    allow_multi = (
        bool(args.multi_instancia)
        or args.sair_em > 0
        or os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"
        or os.environ.get("PAWMIND_ALLOW_MULTI", "") == "1"
    )
    instance_guard = None
    if not allow_multi:
        instance_guard = SingleInstanceGuard()
        if not instance_guard.try_acquire():
            return 0

    prev_sigint = None
    try:
        paths = Paths()
        log_module.setup(paths.log)
        quit_ref = [getattr(app, "quit", lambda: None)]
        stopping = [False]

        def _graceful_interrupt(*_args):
            if stopping[0]:
                return
            stopping[0] = True
            log("[pawmind] encerrando com segurança (Ctrl+C)...")
            QTimer.singleShot(0, quit_ref[0])

        _install_excepthook(on_interrupt=_graceful_interrupt)
        try:
            prev_sigint = signal.signal(signal.SIGINT, _graceful_interrupt)
        except (ValueError, OSError):
            prev_sigint = None
        app.setWindowIcon(_app_window_icon(paths))

        store = SettingsStore(paths)
        perms = dict(store.perms)
        if not args.direto and not args.screensaver:
            first_time = not paths.permissions.exists()
            if first_time:
                pet_nome = config.load_pet(paths, config.escolher_pet(paths, perms["pet"]))["nome"]
                if Onboarding(pet_nome).exec() != QDialog.Accepted:
                    return 0
            pending = dict(perms)
            dialog = SettingsDialog(pending, paths, first_run=True)
            dialog.changed.connect(lambda upd: pending.update(upd))
            apagado = []

            def apagar_tudo():
                import shutil
                shutil.rmtree(paths.memory, ignore_errors=False, onerror=lambda *_: None)
                apagado.append(True)
                dialog.reject()

            dialog.wipe_all.connect(apagar_tudo)
            if dialog.exec() != QDialog.Accepted or apagado:
                return 0
            store.update(pending)
            if store.perms.get("iniciar_windows"):
                set_autostart(True)

        pet_app = PawMindApp(store, paths)
        if pet_app is not None and hasattr(pet_app, "quit"):
            quit_ref[0] = pet_app.quit
        if instance_guard is not None and pet_app is not None:
            instance_guard.set_activate_callback(pet_app.bring_to_front)
        if args.screensaver and pet_app is not None:
            QTimer.singleShot(150, pet_app.open_standby)
        if args.sair_em > 0 and pet_app is not None:
            QTimer.singleShot(int(args.sair_em * 1000), pet_app.quit)
        try:
            return app.exec()
        except KeyboardInterrupt:
            if not stopping[0]:
                stopping[0] = True
                quit_ref[0]()
            return 0
    finally:
        if prev_sigint is not None:
            try:
                signal.signal(signal.SIGINT, prev_sigint)
            except (ValueError, OSError):
                pass
        if instance_guard is not None:
            instance_guard.release()


if __name__ == "__main__":
    sys.exit(main())
