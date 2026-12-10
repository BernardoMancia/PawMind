from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "shared-core.txt"
DESKTOP_ROOT = ROOT / "desktop"
ANDROID_ROOT = ROOT / "android"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _entries() -> list[str]:
    out = []
    for raw in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    entries = _entries()

    if args.check:
        drifts = []
        for rel in entries:
            src = DESKTOP_ROOT / rel
            dst = ANDROID_ROOT / rel
            if not src.is_file():
                drifts.append(f"AUSENTE EM desktop/: {rel}")
            elif not dst.is_file():
                drifts.append(f"AUSENTE EM android/: {rel}")
            elif _sha256(src) != _sha256(dst):
                drifts.append(f"DIVERGENTE: {rel}")
        if drifts:
            for d in drifts:
                print(d)
            return 1
        print(f"[OK] Todos os {len(entries)} módulos compartilhados estão idênticos entre desktop/ e android/.")
        return 0

    copied = 0
    for rel in entries:
        src = DESKTOP_ROOT / rel
        dst = ANDROID_ROOT / rel
        if not src.is_file():
            print(f"[ERRO] Arquivo ausente em desktop/: {rel}", file=sys.stderr)
            return 2
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    print(f"Sincronizados {copied} módulos compartilhados de desktop/ -> android/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
