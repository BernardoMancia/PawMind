@echo off
setlocal EnableExtensions
chcp 65001 >nul
title PawMind - Lancador de Testes

set "ROOT=%~dp0"
set "DESKTOP=%ROOT%desktop"
set "PYTHON=%DESKTOP%\.venv\Scripts\python.exe"
set "MAIN=%DESKTOP%\main.py"

if not exist "%PYTHON%" (
    where python >nul 2>&1
    if errorlevel 1 (
        echo [ERRO] Python nao encontrado. Crie a venv em desktop\.venv ou instale Python 3.11+.
        pause
        exit /b 1
    )
    set "PYTHON=python"
)

if not exist "%MAIN%" (
    echo [ERRO] Arquivo nao encontrado: "%MAIN%"
    pause
    exit /b 1
)

if not "%~1"=="" goto run_args

:menu
cls
echo ============================================================
echo   PawMind - Ambiente Rapido de Testes
echo   Python: %PYTHON%
echo ============================================================
echo.
echo   [1] Iniciar PawMind direto (com console de log) [Padrao]
echo   [2] Escolher Mascote / Configuracoes iniciais
echo   [3] Testar do ZERO em pasta temporaria isolada (sem alterar memoria)
echo   [4] Abrir direto no Modo Descanso (Screensaver)
echo   [5] Rodar testes automatizados (sync + auditoria + pytest)
echo   [0] Sair
echo.
set "OP=1"
set /p "OP=Escolha uma opcao [1]: "
set "OP=%OP:"=%"
set "OP=%OP: =%"

if "%OP%"=="0" exit /b 0
if "%OP%"=="1" goto run_direct
if "%OP%"=="2" goto run_picker
if "%OP%"=="3" goto run_sandbox
if "%OP%"=="4" goto run_screensaver
if "%OP%"=="5" goto run_tests
goto menu

:run_args
pushd "%DESKTOP%"
"%PYTHON%" "%MAIN%" %*
set "RC=%ERRORLEVEL%"
popd
exit /b %RC%

:run_direct
echo.
echo Iniciando PawMind (--direto)...
pushd "%DESKTOP%"
"%PYTHON%" "%MAIN%" --direto
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" (
    echo.
    echo [AVISO] PawMind encerrou com codigo %RC%.
    pause
)
exit /b %RC%

:run_picker
echo.
echo Abrindo tela inicial de escolha de mascote...
pushd "%DESKTOP%"
"%PYTHON%" "%MAIN%"
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" (
    echo.
    echo [AVISO] PawMind encerrou com codigo %RC%.
    pause
)
exit /b %RC%

:run_sandbox
set "PAWMIND_DATA_DIR=%TEMP%\pawmind_teste_limpo"
echo.
echo Preparando ambiente limpo em %PAWMIND_DATA_DIR%...
if exist "%PAWMIND_DATA_DIR%" rmdir /s /q "%PAWMIND_DATA_DIR%" >nul 2>&1
mkdir "%PAWMIND_DATA_DIR%" >nul 2>&1
echo Iniciando PawMind em modo isolado (--direto --multi-instancia)...
pushd "%DESKTOP%"
"%PYTHON%" "%MAIN%" --direto --multi-instancia
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" (
    echo.
    echo [AVISO] PawMind encerrou com codigo %RC%.
    pause
)
exit /b %RC%

:run_screensaver
echo.
echo Iniciando Modo Descanso (--screensaver)...
pushd "%DESKTOP%"
"%PYTHON%" "%MAIN%" --screensaver
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" (
    echo.
    echo [AVISO] PawMind encerrou com codigo %RC%.
    pause
)
exit /b %RC%

:run_tests
echo.
pushd "%ROOT%"
echo [1/4] Verificando paridade do nucleo compartilhado...
"%PYTHON%" "%ROOT%tools\sync_shared_core.py" --check
if errorlevel 1 (
    popd
    echo [ERRO] Divergencia detectada entre desktop/ e android/.
    pause
    exit /b 1
)
echo [2/4] Auditando repositorio limpo...
"%PYTHON%" "%ROOT%tools\audit_clean_repo.py"
if errorlevel 1 (
    popd
    echo [ERRO] Auditoria encontrou problemas.
    pause
    exit /b 1
)
echo [3/4] Executando pytest do desktop (offscreen)...
set "QT_QPA_PLATFORM=offscreen"
pushd "%DESKTOP%"
"%PYTHON%" -m pytest -q
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" (
    popd
    echo.
    echo [ERRO] pytest do desktop encerrou com codigo %RC%.
    pause
    exit /b %RC%
)
echo [4/4] Executando pytest do modulo Android (Python)...
"%PYTHON%" -m pytest "%ROOT%android\tests" -q
set "RC=%ERRORLEVEL%"
popd
echo.
if "%RC%"=="0" (
    echo [OK] Todos os testes passaram!
) else (
    echo [ERRO] pytest do Android encerrou com codigo %RC%.
)
pause
exit /b %RC%
