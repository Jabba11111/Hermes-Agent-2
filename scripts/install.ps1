#Requires -Version 5.1
<#
.SYNOPSIS
    Hermes Agent installer for Windows 10 / 11.

.DESCRIPTION
    - Verifies Python 3.11+ (offers to install via winget if missing).
    - Creates a per-user venv under %LOCALAPPDATA%\Hermes\venv.
    - Installs hermes-agent from the current working copy (editable).
    - Adds %LOCALAPPDATA%\Hermes\venv\Scripts to PATH for the current user.
#>
[CmdletBinding()]
param(
    [switch]$NoPath
)

$ErrorActionPreference = "Stop"

function Get-PythonExe {
    $candidates = @("py -3.12", "py -3.11", "python", "python3")
    foreach ($c in $candidates) {
        try {
            $version = & cmd /c "$c --version 2>&1"
            if ($LASTEXITCODE -eq 0 -and $version -match "Python 3\.(1[1-9]|[2-9][0-9])") {
                return $c
            }
        } catch { }
    }
    return $null
}

$py = Get-PythonExe
if (-not $py) {
    Write-Host "Python 3.11+ not found." -ForegroundColor Yellow
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Host "Installing via winget…"
        winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
        $py = Get-PythonExe
    }
    if (-not $py) {
        throw "Install Python 3.11+ from https://www.python.org/downloads/windows/ and re-run."
    }
}

$hermesHome = Join-Path $env:LOCALAPPDATA "Hermes"
$venv = Join-Path $hermesHome "venv"
New-Item -ItemType Directory -Path $hermesHome -Force | Out-Null

if (-not (Test-Path $venv)) {
    Write-Host "Creating venv at $venv"
    & cmd /c "$py -m venv `"$venv`""
}

$pip = Join-Path $venv "Scripts\pip.exe"
$python = Join-Path $venv "Scripts\python.exe"

& $python -m pip install --upgrade pip
$repoRoot = Split-Path -Parent $PSScriptRoot
Write-Host "Installing hermes-agent from $repoRoot"
& $pip install -e $repoRoot

if (-not $NoPath) {
    $scripts = Join-Path $venv "Scripts"
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -notlike "*$scripts*") {
        [Environment]::SetEnvironmentVariable("Path", "$userPath;$scripts", "User")
        Write-Host "Added $scripts to user PATH (restart terminal to pick up)."
    }
}

Write-Host ""
Write-Host "Hermes installed. Try:" -ForegroundColor Green
Write-Host "    hermes --version"
Write-Host "    hermes setup"
