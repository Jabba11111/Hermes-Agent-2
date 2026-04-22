@echo off
REM Batch wrapper around scripts\install.ps1.
REM
REM Lets you run the installer regardless of PowerShell's ExecutionPolicy
REM (Restricted by default on consumer Windows refuses to load unsigned .ps1).
REM
REM   scripts\install.cmd
REM   scripts\install.cmd -Extras all
REM   scripts\install.cmd -NoPath
REM
REM All arguments are forwarded verbatim to install.ps1.

setlocal
set "PS1=%~dp0install.ps1"
if not exist "%PS1%" (
    echo error: "%PS1%" not found 1>&2
    exit /b 1
)
where pwsh >nul 2>&1 && (
    pwsh -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
    exit /b %ERRORLEVEL%
)
where powershell >nul 2>&1 && (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
    exit /b %ERRORLEVEL%
)
echo error: no PowerShell (pwsh / powershell) on PATH 1>&2
exit /b 1
