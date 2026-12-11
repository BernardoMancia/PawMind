import sys
from pathlib import Path

ANDROID_ROOT = Path(__file__).resolve().parent.parent
PY_ROOT = ANDROID_ROOT / "app" / "src" / "main" / "python"
for entry in (str(PY_ROOT), str(ANDROID_ROOT)):
    if entry not in sys.path:
        sys.path.append(entry)
