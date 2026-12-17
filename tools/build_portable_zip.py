from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
DESKTOP_DIR = REPO_ROOT / "desktop"
RELEASES_DIR = REPO_ROOT / "releases"

SKIP_DIR_NAMES = {
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "build",
    "dist",
    "memory",
    "dados_portateis",
    "cuda_runtime",
    "voices",
    "self_modules",
    "custom_pets",
    "tests",
    "releases",
    ".git",
}
SKIP_EXTS = {".pyc", ".pyo", ".db", ".sqlite", ".log", ".tmp"}


def _py_ver_tag() -> str:
    return f"{sys.version_info.major}{sys.version_info.minor}"


def _read_version() -> str:
    vf = REPO_ROOT / "VERSION"
    return vf.read_text(encoding="utf-8").strip() if vf.is_file() else "1.0.0"


def _copy_clean_tree(src: Path, dst: Path):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIR_NAMES]
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            fp = Path(root) / fname
            if fp.suffix.lower() in SKIP_EXTS:
                continue
            shutil.copy2(fp, target_dir / fname)


def _find_base_python_dir() -> Path:
    py_dll = f"python{_py_ver_tag()}.dll"
    base_prefix = Path(sys.base_prefix).resolve()
    if (base_prefix / "python.exe").is_file() and (base_prefix / py_dll).is_file():
        return base_prefix
    cand = Path(sys.executable).resolve().parent
    if (cand / "python.exe").is_file():
        return cand
    raise FileNotFoundError(f"Base Python runtime ({py_dll}) not found.")


def _copy_psf_python_runtime(dst_py: Path):
    base = _find_base_python_dir()
    py_dll_l = f"python{_py_ver_tag()}.dll".lower()
    dst_py.mkdir(parents=True, exist_ok=True)
    for item in base.iterdir():
        name_l = item.name.lower()
        if item.is_file() and (
            name_l in ("python.exe", "pythonw.exe", "vcruntime140.dll", "vcruntime140_1.dll", "python3.dll", py_dll_l, "libffi-8.dll", "libcrypto-3.dll", "libssl-3.dll", "sqlite3.dll")
            or name_l.endswith(".cat")
        ):
            shutil.copy2(item, dst_py / item.name)
    for sub in ("DLLs", "Lib"):
        src_sub = base / sub
        if not src_sub.is_dir():
            continue
        dst_sub = dst_py / sub
        for root, dirs, files in os.walk(src_sub):
            dirs[:] = [
                d
                for d in dirs
                if d
                not in {
                    "__pycache__",
                    "site-packages",
                    "test",
                    "tests",
                    "idlelib",
                    "tkinter",
                    "turtledemo",
                    "ensurepip",
                    "venv",
                    "pydoc_data",
                    "lib2to3",
                }
            ]
            rel = Path(root).relative_to(src_sub)
            out_dir = dst_sub / rel
            out_dir.mkdir(parents=True, exist_ok=True)
            for fname in files:
                fl = fname.lower()
                if fl.endswith((".pyc", ".pyo", ".pdb", ".lib")) or fl.startswith(("_tkinter", "tcl", "tk")):
                    continue
                shutil.copy2(Path(root) / fname, out_dir / fname)


def _copy_venv_packages(dst_site: Path):
    pyvenv_cfg = DESKTOP_DIR / ".venv" / "pyvenv.cfg"
    if pyvenv_cfg.is_file():
        for raw_ln in pyvenv_cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            if raw_ln.strip().lower().startswith("version"):
                parts = raw_ln.split("=", 1)
                if len(parts) == 2:
                    ver_bits = parts[1].strip().split(".")
                    if len(ver_bits) >= 2 and (ver_bits[0], ver_bits[1]) != (str(sys.version_info.major), str(sys.version_info.minor)):
                        raise RuntimeError(f"Python version mismatch: host {sys.version_info.major}.{sys.version_info.minor} vs venv {ver_bits[0]}.{ver_bits[1]}")
                    break
    venv_site = DESKTOP_DIR / ".venv" / "Lib" / "site-packages"
    if not venv_site.is_dir():
        raise FileNotFoundError(f"Missing venv site-packages: {venv_site}")
    dst_site.mkdir(parents=True, exist_ok=True)

    keep_prefixes = (
        "numpy",
        "psutil",
        "win32",
        "pywin32",
        "pywintypes",
        "pythoncom",
        "winrt",
        "typing_extensions",
        "shiboken6",
        "PySide6",
    )
    skip_qt_patterns = (
        "webengine",
        "pdf",
        "quick",
        "qml",
        "3d",
        "charts",
        "datavisualization",
        "graphs",
        "designer",
        "linguist",
        "assistant",
        "lupdate",
        "lrelease",
        "rcc",
        "uic",
        "qmlls",
        "qmlformat",
        "bluetooth",
        "nfc",
        "positioning",
        "location",
        "sensors",
        "serialport",
        "serialbus",
        "sql",
        "test",
        "remoteobjects",
        "scxml",
        "statemachine",
        "spatialaudio",
        "texttospeech",
        "httpserver",
        "websockets",
        "webchannel",
        "dbus",
        "openglwidgets",
        "multimediawidgets",
        "qt6opengl.dll",
        "qtopengl.pyd",
        "openglrenderer",
    )

    for entry in venv_site.iterdir():
        n = entry.name
        nl = n.lower()
        if nl.endswith((".dist-info", ".egg-info", ".pth")):
            if nl == "pywin32.pth":
                shutil.copy2(entry, dst_site / n)
            continue
        if not any(nl.startswith(pref.lower()) for pref in keep_prefixes):
            continue
        if entry.is_file():
            shutil.copy2(entry, dst_site / n)
            continue
        for root, dirs, files in os.walk(entry):
            dirs[:] = [
                d
                for d in dirs
                if d != "__pycache__"
                and d.lower() not in ("demos", "test", "tests")
                and not (nl == "pyside6" and any(sk in d.lower() for sk in ("qml", "translations", "examples", "include", "typesystems", "resources", "doc", "glue", "metatypes")))
                and not (nl == "numpy" and d in ("tests", "testing", "f2py", "doc", "include"))
            ]
            rel = Path(root).relative_to(venv_site)
            out_dir = dst_site / rel
            out_dir.mkdir(parents=True, exist_ok=True)
            for fname in files:
                fl = fname.lower()
                if fl.endswith((".pyc", ".pyo", ".pyi", ".h", ".lib", ".pdb", ".chm")):
                    continue
                if nl == "pyside6" and any(sk in fl for sk in skip_qt_patterns):
                    continue
                if nl == "pyside6" and fl.endswith(".exe"):
                    continue
                shutil.copy2(Path(root) / fname, out_dir / fname)
    sys32_src = dst_site / "pywin32_system32"
    py_root = dst_site.parent.parent
    if sys32_src.is_dir():
        for dll in sys32_src.glob("*.dll"):
            shutil.copy2(dll, py_root / dll.name)


def _write_launchers(stage_root: Path, version: str):
    (stage_root / "VERSION").write_text(f"{version}\n", encoding="utf-8")
    pth_file = stage_root / "runtime" / "python" / f"python{_py_ver_tag()}._pth"
    pth_file.write_text(
        "Lib\n"
        "Lib\\site-packages\n"
        "Lib\\site-packages\\win32\n"
        "Lib\\site-packages\\win32\\lib\n"
        "Lib\\site-packages\\Pythonwin\n"
        "Lib\\site-packages\\pywin32_system32\n"
        "DLLs\n"
        "..\\..\\app\n"
        "import site\n",
        encoding="utf-8",
    )

    (stage_root / "Iniciar_PawMind.bat").write_text(
        "@echo off\r\n"
        "setlocal\r\n"
        "set \"ROOT=%~dp0\"\r\n"
        "start \"\" \"%ROOT%runtime\\python\\pythonw.exe\" \"%ROOT%app\\main.py\" --direto %*\r\n",
        encoding="utf-8",
    )
    (stage_root / "Iniciar_PawMind_Portatil.bat").write_text(
        "@echo off\r\n"
        "setlocal\r\n"
        "set \"ROOT=%~dp0\"\r\n"
        "set \"PAWMIND_DATA_DIR=%ROOT%dados_locais\"\r\n"
        "start \"\" \"%ROOT%runtime\\python\\pythonw.exe\" \"%ROOT%app\\main.py\" --direto %*\r\n",
        encoding="utf-8",
    )
    (stage_root / "Escolher_Mascote.bat").write_text(
        "@echo off\r\n"
        "setlocal\r\n"
        "set \"ROOT=%~dp0\"\r\n"
        "start \"\" \"%ROOT%runtime\\python\\pythonw.exe\" \"%ROOT%app\\main.py\" %*\r\n",
        encoding="utf-8",
    )
    (stage_root / "LEIA-ME_PORTATIL.txt").write_text(
        f"PawMind v{version} — Edicao Portatil (Windows 10/11)\r\n"
        "===================================================\r\n\r\n"
        "Como executar em qualquer computador:\r\n"
        "1. Extraia este ZIP em qualquer pasta.\r\n"
        "2. Clique em Iniciar_PawMind.bat (salva suas memorias em %LOCALAPPDATA%\\PawMind)\r\n"
        "   OU em Iniciar_PawMind_Portatil.bat (salva tudo na pasta dados_locais/ ao lado do app).\r\n"
        "3. Use Escolher_Mascote.bat para trocar entre Palacio, Lupy, Dokkie, Delphy e Luke.\r\n\r\n"
        "Garantia Zero-Memoria: este pacote vem 100% limpo, sem nenhuma memoria pre-treinada.\r\n",
        encoding="utf-8",
    )


def _verify_isolated_boot(zip_path: Path):
    with tempfile.TemporaryDirectory(prefix="pawmind_port_verify_") as td:
        tmp = Path(td)
        extract_dir = tmp / "extracted"
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f"ZIP CRC error in {bad}")
            names = zf.namelist()
            for n in names:
                nl = n.lower().replace("\\", "/")
                if "/memory/" in nl or nl.endswith(("nervous.json", "episodes.jsonl", "reminders.json", "cognitive_v3.json", "cognitive_v7.json")):
                    raise RuntimeError(f"Forbidden memory file found in portable ZIP: {n}")
            zf.extractall(extract_dir)

        root_entries = list(extract_dir.iterdir())
        app_root = root_entries[0] if len(root_entries) == 1 and root_entries[0].is_dir() else extract_dir
        py_exe = app_root / "runtime" / "python" / "python.exe"
        main_py = app_root / "app" / "main.py"
        data_dir = tmp / "isolated_data"
        win_root = os.environ.get("SystemRoot", r"C:\Windows")
        env = {
            "SystemRoot": win_root,
            "WINDIR": win_root,
            "COMSPEC": os.environ.get("COMSPEC", rf"{win_root}\System32\cmd.exe"),
            "PATH": rf"{win_root}\System32;{win_root};{win_root}\System32\Wbem",
            "TEMP": str(tmp),
            "TMP": str(tmp),
            "USERPROFILE": os.environ.get("USERPROFILE", str(tmp)),
            "LOCALAPPDATA": str(data_dir),
            "PAWMIND_DATA_DIR": str(data_dir),
            "QT_QPA_PLATFORM": "offscreen",
        }
        imp_check = subprocess.run(
            [
                str(py_exe),
                "-c",
                "import win32gui, win32api, win32process, pywintypes, PySide6, PySide6.QtMultimedia, PySide6.QtNetwork, winrt.windows.media.control, numpy, psutil; print('IMPORTS_OK')",
            ],
            cwd=str(app_root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if imp_check.returncode != 0 or "IMPORTS_OK" not in imp_check.stdout:
            raise RuntimeError(f"Clean-PATH import verification failed ({imp_check.returncode}):\n{imp_check.stdout}\n{imp_check.stderr}")
        proc = subprocess.run(
            [str(py_exe), str(main_py), "--direto", "--sair-em", "2.5"],
            cwd=str(app_root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Isolated portable boot failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
        saved_files = [p for p in data_dir.rglob("*") if p.is_file()]
        if not saved_files:
            raise RuntimeError("Isolated portable boot did not initialize clean local data dir.")
        print(f"PORTABLE_BOOT_OK exit=0 saved_files={len(saved_files)}")


def build_portable_zip() -> Path:
    version = _read_version()
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    zip_name = f"PawMind_v{version}_Portatil.zip"
    zip_path = RELEASES_DIR / zip_name
    folder_name = f"PawMind_v{version}_Portatil"

    with tempfile.TemporaryDirectory(prefix="pawmind_port_stage_") as td:
        stage_root = Path(td) / folder_name
        app_dir = stage_root / "app"
        py_dir = stage_root / "runtime" / "python"
        site_dir = py_dir / "Lib" / "site-packages"

        _copy_clean_tree(DESKTOP_DIR / "pawmind", app_dir / "pawmind")
        _copy_clean_tree(DESKTOP_DIR / "assets", app_dir / "assets")
        _copy_clean_tree(DESKTOP_DIR / "pets", app_dir / "pets")
        shutil.copy2(DESKTOP_DIR / "main.py", app_dir / "main.py")
        shutil.copy2(REPO_ROOT / "VERSION", app_dir / "VERSION")
        if (REPO_ROOT / "LICENSE").is_file():
            shutil.copy2(REPO_ROOT / "LICENSE", stage_root / "LICENSE")
        if (REPO_ROOT / "NOTICE.md").is_file():
            shutil.copy2(REPO_ROOT / "NOTICE.md", stage_root / "NOTICE.md")
        if (REPO_ROOT / "PRIVACIDADE.md").is_file():
            shutil.copy2(REPO_ROOT / "PRIVACIDADE.md", stage_root / "PRIVACIDADE.md")

        _copy_psf_python_runtime(py_dir)
        _copy_venv_packages(site_dir)
        _write_launchers(stage_root, version)

        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for root, _dirs, files in os.walk(stage_root):
                for fname in files:
                    fp = Path(root) / fname
                    arc = fp.relative_to(stage_root.parent)
                    zf.write(fp, arcname=str(arc))

    _verify_isolated_boot(zip_path)
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"PORTABLE_ZIP_OK={zip_path} ({mb:.1f} MB) SHA256={sha}")
    return zip_path


if __name__ == "__main__":
    build_portable_zip()
