@echo off
REM =====================================================================
REM  Hermes Agent — one-click start.bat
REM
REM  Double-click, or run from any prompt. Does the right thing:
REM
REM    1. Installs hermes into %LOCALAPPDATA%\Hermes\venv if it's not
REM       there yet (delegates to scripts\install.ps1, bypassing the
REM       PowerShell ExecutionPolicy so unsigned scripts don't block).
REM    2. Launches `hermes gui`.
REM
REM  Skip the install step with:   start.bat /skip-install
REM  Force a reinstall with:       start.bat /reinstall
REM  Pass extras through with:     start.bat /extras all
REM =====================================================================

setlocal
set "ROOT=%~dp0"
set "VENV=%LOCALAPPDATA%\Hermes\venv"
set "HERMES_EXE=%VENV%\Scripts\hermes.exe"
set "PYTHON_EXE=%VENV%\Scripts\python.exe"
set "EXTRAS=gui"
set "DO_INSTALL=1"

:parse
if "%~1"=="" goto afterparse
if /i "%~1"=="/skip-install" ( set "DO_INSTALL=0" & shift & goto parse )
if /i "%~1"=="/reinstall" ( set "DO_INSTALL=force" & shift & goto parse )
if /i "%~1"=="/extras" ( set "EXTRAS=%~2" & shift & shift & goto parse )
echo warning: unknown flag %~1 (ignored)
shift
goto parse
:afterparse

REM Already installed and not forcing → skip straight to launch.
if exist "%PYTHON_EXE%" if "%DO_INSTALL%"=="1" (
    "%PYTHON_EXE%" -c "import hermes" >nul 2>&1
    if not errorlevel 1 set "DO_INSTALL=0"
)

if not "%DO_INSTALL%"=="0" (
    echo.
    echo === installing hermes (extras=%EXTRAS%) ===
    call "%ROOT%scripts\install.cmd" -Extras "%EXTRAS%"
    if errorlevel 1 (
        echo install failed. see messages above.
        pause
        exit /b 1
    )
)

echo.
echo === launching hermes gui ===
if exist "%HERMES_EXE%" (
    "%HERMES_EXE%" gui
) else (
    "%PYTHON_EXE%" -m hermes.cli.main gui
)

if errorlevel 1 (
    echo hermes exited with an error. press any key to close.
    pause >nul
)
