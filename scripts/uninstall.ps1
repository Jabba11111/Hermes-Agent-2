#Requires -Version 5.1
<#
.SYNOPSIS  Remove Hermes Agent from the current Windows user.
#>
[CmdletBinding()]
param([switch]$KeepData)

$ErrorActionPreference = "Stop"
$hermesHome = Join-Path $env:LOCALAPPDATA "Hermes"
$venv = Join-Path $hermesHome "venv"
$scripts = Join-Path $venv "Scripts"

if (Test-Path $venv) {
    Write-Host "Removing venv at $venv"
    Remove-Item -Recurse -Force $venv
}

if (-not $KeepData -and (Test-Path $hermesHome)) {
    Write-Host "Removing Hermes data at $hermesHome"
    Remove-Item -Recurse -Force $hermesHome
}

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -like "*$scripts*") {
    $new = ($userPath -split ";" | Where-Object { $_ -ne $scripts }) -join ";"
    [Environment]::SetEnvironmentVariable("Path", $new, "User")
    Write-Host "Removed $scripts from user PATH."
}

Write-Host "Hermes uninstalled." -ForegroundColor Green
