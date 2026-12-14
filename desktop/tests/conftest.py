from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def _no_real_fullscreen_in_headless_tests(monkeypatch):
    from pawmind.sense import senses

    monkeypatch.setattr(senses, "is_fullscreen", lambda: False)
