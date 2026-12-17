import gc
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


@pytest.fixture(autouse=True)
def _isolar_diretorio_dados(tmp_path, monkeypatch):
    monkeypatch.setenv("PAWMIND_DATA_DIR", str(tmp_path / "pawmind_data"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    from pawmind.services import voice_neural_client as vnc
    vnc.invalidate_neural_registry_cache()
    yield
    vnc.invalidate_neural_registry_cache()


@pytest.fixture(autouse=True)
def _encerrar_apps_e_janelas():
    from PySide6.QtWidgets import QApplication
    qt = QApplication.instance()
    antes = set(qt.topLevelWidgets()) if qt else set()
    yield
    from PySide6.QtCore import QTimer
    from pawmind.app import PawMindApp
    for obj in gc.get_objects():
        if isinstance(obj, PawMindApp):
            for timer in obj.findChildren(QTimer):
                timer.stop()
    qt = QApplication.instance()
    if qt:
        for widget in set(qt.topLevelWidgets()) - antes:
            for timer in widget.findChildren(QTimer):
                timer.stop()
            widget.close()
