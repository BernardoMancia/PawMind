param(
    [string]$TargetDir = "$env:LOCALAPPDATA\PawMind\cuda_runtime",
    [string]$PythonExe = "",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

if (-not $PythonExe) {
    $venvPy = Join-Path $PSScriptRoot "..\desktop\.venv\Scripts\python.exe"
    if (Test-Path $venvPy) {
        $PythonExe = (Resolve-Path $venvPy).Path
    } else {
        $PythonExe = (Get-Command python -ErrorAction Stop).Source
    }
}

$verFile = Join-Path $PSScriptRoot "..\VERSION"
$appVer = if (Test-Path $verFile) { (Get-Content -Path $verFile -Raw).Trim() } else { "1.0.0" }
Write-Host "[PawMind v$appVer] Instalador do Acelerador Modular CUDA + Voz Neural + Whisper" -ForegroundColor Cyan
Write-Host "Python: $PythonExe"
Write-Host "Pasta destino: $TargetDir"

New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
$VoiceDir = Join-Path (Split-Path $TargetDir -Parent) "voices"
New-Item -ItemType Directory -Force -Path $VoiceDir | Out-Null

$hasNv = $false
try {
    $smi = & nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>$null
    if ($LASTEXITCODE -eq 0 -and $smi) {
        Write-Host "GPU NVIDIA detectada: $smi" -ForegroundColor Green
        $hasNv = $true
    }
} catch {
    Write-Host "Nenhuma GPU NVIDIA detectada — instalando apenas Voz Neural e Whisper." -ForegroundColor Yellow
}

$nvrtcBinDir = Join-Path $TargetDir "nvidia\cuda_nvrtc\bin"
$nvrtcInstalled = (Test-Path $nvrtcBinDir) -and (@(Get-ChildItem -Path $nvrtcBinDir -Filter "nvrtc64_*.dll" -ErrorAction SilentlyContinue).Count -gt 0)
$audioInstalled = $false
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    & $PythonExe -c "import sys; sys.path.insert(0, sys.argv[1]); import onnxruntime, edge_tts, faster_whisper, piper_tts" $TargetDir 2>$null
    if ($LASTEXITCODE -eq 0) { $audioInstalled = $true }
} catch {
    $audioInstalled = $false
}
if (-not $audioInstalled) {
    try {
        & $PythonExe -c "import sys; sys.path.insert(0, sys.argv[1]); import onnxruntime, edge_tts, faster_whisper, piper" $TargetDir 2>$null
        if ($LASTEXITCODE -eq 0) { $audioInstalled = $true }
    } catch {
        $audioInstalled = $false
    }
}
$ErrorActionPreference = $prevEap

$needInstall = ($hasNv -and ($Force -or -not $nvrtcInstalled)) -or ($Force -or -not $audioInstalled)
if ($needInstall) {
    $runningPets = @(Get-Process -Name "PawMind*", "pythonw" -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*pawmind*" -or $_.ProcessName -like "PawMind*" })
    if ($runningPets.Count -gt 0 -and ($nvrtcInstalled -or $audioInstalled)) {
        Write-Host "Aviso: o PawMind está aberto usando DLLs de $TargetDir. Feche o PawMind antes de reinstalar com -Force." -ForegroundColor Yellow
        $needInstall = $false
    }
}

if ($hasNv) {
    if ($nvrtcInstalled -and -not $Force) {
        Write-Host "[OK] NVIDIA CUDA NVRTC 12 já instalado e pronto em $TargetDir (pulando reinstalação)." -ForegroundColor Green
    } elseif ($needInstall) {
        Write-Host "Instalando NVIDIA CUDA NVRTC 12 (motor nativo RTX/Blackwell compatível com Smart App Control)..." -ForegroundColor Cyan
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & $PythonExe -m pip install --upgrade --target $TargetDir nvidia-cuda-nvrtc-cu12 nvidia-cuda-runtime-cu12
        $pipRc = $LASTEXITCODE
        $ErrorActionPreference = $prevEap
        if ($pipRc -ne 0) {
            Write-Host "Aviso: pip retornou código $pipRc ao instalar CUDA NVRTC (verifique se o PawMind está fechado)." -ForegroundColor Yellow
        }
    }
}

if ($audioInstalled -and -not $Force) {
    Write-Host "[OK] Piper TTS Neural, edge-tts e faster-whisper já instalados em $TargetDir (pulando reinstalação)." -ForegroundColor Green
} elseif ($needInstall) {
    Write-Host "Instalando Piper TTS Neural, edge-tts e faster-whisper..." -ForegroundColor Cyan
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $PythonExe -m pip install --upgrade --target $TargetDir piper-tts edge-tts faster-whisper
    $pipRc = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    if ($pipRc -ne 0) {
        Write-Host "Aviso: pip retornou código $pipRc ao instalar Piper/Whisper (verifique se o PawMind está fechado)." -ForegroundColor Yellow
    }
}

$voiceOnnx = Join-Path $VoiceDir "pt_BR-faber-medium.onnx"
$voiceJson = Join-Path $VoiceDir "pt_BR-faber-medium.onnx.json"
if (-not ((Test-Path $voiceOnnx) -and (Test-Path $voiceJson))) {
    Write-Host "Baixando voz neural PT-BR offline (pt_BR-faber-medium)..." -ForegroundColor Cyan
    $onnxTmp = "$voiceOnnx.tmp"
    $jsonTmp = "$voiceJson.tmp"
    try {
        if (-not (Test-Path $voiceOnnx)) {
            Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx" -OutFile $onnxTmp -UseBasicParsing
            Move-Item -Force $onnxTmp $voiceOnnx
        }
        if (-not (Test-Path $voiceJson)) {
            Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json" -OutFile $jsonTmp -UseBasicParsing
            Move-Item -Force $jsonTmp $voiceJson
        }
        Write-Host "Voz PT-BR Piper salva em $VoiceDir" -ForegroundColor Green
    } catch {
        Remove-Item -Force -ErrorAction SilentlyContinue $onnxTmp, $jsonTmp
        Write-Host "Aviso: não foi possível baixar o modelo Piper agora ($($_.Exception.Message)). O fallback SAPI5 Maria continuará ativo." -ForegroundColor Yellow
    }
}

Write-Host "Executando autoteste de telemetria..." -ForegroundColor Cyan
$DesktopDir = (Resolve-Path (Join-Path $PSScriptRoot "..\desktop")).Path
& $PythonExe -c "import sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2]); from pawmind.plataforma.cuda_loader import probe_cuda_backend; print(probe_cuda_backend())" $TargetDir $DesktopDir
Write-Host "Concluído!" -ForegroundColor Green
