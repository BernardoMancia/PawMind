from pathlib import Path
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules

spec_dir = Path(SPECPATH).resolve()
repo_root = spec_dir.parent
version_file = repo_root / "VERSION"
app_version = version_file.read_text(encoding="utf-8").strip() if version_file.is_file() else "1.0.0"

winrt_hidden = []
winrt_binaries = []
try:
    winrt_hidden = collect_submodules("winrt")
    winrt_binaries = collect_dynamic_libs("winrt")
except Exception:
    winrt_hidden = [
        "winrt.runtime",
        "winrt.windows.media.control",
        "winrt.windows.foundation",
        "winrt.windows.foundation.collections",
        "winrt.windows.storage.streams",
    ]

datas = [
    (str(spec_dir / "assets"), "assets"),
    (str(spec_dir / "pets"), "pets"),
    (str(spec_dir / "pawmind" / "services" / "voice_neural_worker.py"), "pawmind/services"),
]
if version_file.is_file():
    datas.append((str(version_file), "."))
for legal_name in ("LICENSE", "NOTICE.md", "PRIVACIDADE.md"):
    legal_file = repo_root / legal_name
    if legal_file.is_file():
        datas.append((str(legal_file), "."))

icon_path = spec_dir / "assets" / "comum" / "pawmind.ico"

a = Analysis(
    [str(spec_dir / "main.py")],
    pathex=[str(spec_dir)],
    binaries=winrt_binaries,
    datas=datas,
    hiddenimports=[
        "win32timezone",
        "PySide6.QtMultimedia",
        "PySide6.QtNetwork",
        "pawmind.body.furry_face",
        "pawmind.core.assistant_mode",
        "pawmind.core.autonomy",
        "pawmind.core.character_memes",
        "pawmind.core.character_play",
        "pawmind.core.cognitive_v6_layers",
        "pawmind.core.cognitive_v7_layers",
        "pawmind.core.cuda_brain_backend",
        "pawmind.core.emotion_debug",
        "pawmind.core.expression_planner",
        "pawmind.core.interactive_cards",
        "pawmind.core.meme_engine",
        "pawmind.core.music_composer",
        "pawmind.core.reminders",
        "pawmind.core.self_identity",
        "pawmind.core.self_module_forge",
        "pawmind.core.vector_memory",
        "pawmind.plataforma.audio_router",
        "pawmind.plataforma.cuda_driver",
        "pawmind.plataforma.cuda_loader",
        "pawmind.plataforma.mic_listener",
        "pawmind.plataforma.single_instance",
        "pawmind.plataforma.user_identity",
        "pawmind.services.central_bridge",
        "pawmind.services.hybrid_cortex",
        "pawmind.services.music_player",
        "pawmind.services.neural_worker",
        "pawmind.services.speech_recognition_svc",
        "pawmind.services.voice_engine",
        "pawmind.services.voice_neural_client",
        "pawmind.services.vram_orchestrator",
        "pawmind.ui.emotion_debug_dialog",
        "pawmind.ui.plus_hub.tab_reminders",
        "pawmind.world.interactive_card",
        "pawmind.world.meme_card",
        "pawmind.world.toys_extra",
        "pawmind.world.toys_pack",
        *winrt_hidden,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DRender",
        "PySide6.Qt3DInput",
        "PySide6.Qt3DLogic",
        "PySide6.Qt3DAnimation",
        "PySide6.Qt3DExtras",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtQml",
        "PySide6.QtMultimediaWidgets",
        "PySide6.QtWebChannel",
        "PySide6.QtDesigner",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.QtGraphs",
        "tkinter",
        "cupy",
        "cupy_backends",
        "torch",
        "faster_whisper",
        "ctranslate2",
        "piper",
        "onnxruntime",
        "edge_tts",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=f"PawMind_v{app_version}",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_path) if icon_path.is_file() else None,
)
