param(
    [string]$OutDir = "",
    [switch]$SkipChecks
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PcDir = Join-Path $RepoRoot "desktop"
$PythonExe = Join-Path $PcDir ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

$Version = (Get-Content -Raw (Join-Path $RepoRoot "VERSION")).Trim()
if (-not $Version) {
    throw "VERSION file is empty."
}

if (-not $OutDir) {
    $OutDir = Join-Path $RepoRoot "releases"
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

if (-not $SkipChecks) {
    & $PythonExe (Join-Path $RepoRoot "tools\sync_shared_core.py") --check
    if ($LASTEXITCODE -ne 0) {
        throw "Shared core drift detected. Run tools/sync_shared_core.py first."
    }
    & $PythonExe (Join-Path $RepoRoot "tools\audit_clean_repo.py")
    if ($LASTEXITCODE -ne 0) {
        throw "Repository hygiene audit failed."
    }
}

$SpecFile = Join-Path $PcDir "PawMind.spec"
$DistDir = Join-Path $PcDir "dist"
$WorkDir = Join-Path $PcDir "build\pyinstaller"

Push-Location $PcDir
try {
    & $PythonExe -m PyInstaller --noconfirm --clean --distpath $DistDir --workpath $WorkDir $SpecFile
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed with exit code $LASTEXITCODE"
    }
} finally {
    Pop-Location
}

$BuiltExe = Join-Path $DistDir ("PawMind_v{0}.exe" -f $Version)
if (-not (Test-Path $BuiltExe)) {
    throw "Expected EXE not found: $BuiltExe"
}

$DestExe = Join-Path $OutDir ("PawMind_v{0}.exe" -f $Version)
Copy-Item -Force $BuiltExe $DestExe

& $PythonExe -c "import sys; from PyInstaller.archive.readers import CArchiveReader; r = CArchiveReader(sys.argv[1]); names = {n.replace(chr(92), '/') for n in r.toc.keys()}; req = ['VERSION', 'LICENSE', 'NOTICE.md', 'PRIVACIDADE.md', 'assets/art/palacio-furry.png', 'assets/art/lupy-furry.png', 'assets/art/dokkie-furry.png', 'assets/art/delphy-furry.png', 'assets/art/luke-furry.png', 'assets/art/rig/palacio/head.png', 'assets/art/rig/palacio/torso.png', 'assets/art/rig/luke/lwing.png', 'assets/art/rig/luke/rwing.png', 'assets/comum/pawmind.ico', 'pets/palacio.json', 'pets/lupy.json', 'pets/dokkie.json', 'pets/delphy.json', 'pets/luke.json']; missing = [k for k in req if k not in names]; memes_bad = {c: sum(1 for n in names if n.startswith(f'pets/{c}/memes/') and n.endswith('.webp')) for c in ('palacio','lupy','dokkie','delphy','luke')}; memes_bad = {k: v for k, v in memes_bad.items() if v < 100}; has_mm = any('qtmultimedia' in n.lower() or 'qt6multimedia' in n.lower() for n in names); has_winrt = any('winrt' in n.lower() for n in names); print('ARCHIVE_ENTRIES=', len(names), 'MISSING=', missing, 'MEMES_BAD=', memes_bad, 'HAS_MM=', has_mm, 'HAS_WINRT=', has_winrt); sys.exit(1 if (missing or memes_bad or not has_mm or not has_winrt) else 0)" $DestExe
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller archive verification failed!"
}

$Hash = (Get-FileHash -Algorithm SHA256 $DestExe).Hash.ToLower()
Write-Output ("BUILD_OK={0}" -f $DestExe)
Write-Output ("SHA256={0}" -f $Hash)
