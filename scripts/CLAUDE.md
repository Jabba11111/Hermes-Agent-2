# CLAUDE.md — scripts

PowerShell installers. Windows-only.

## install.ps1
- Targets PS 5.1+ (matches stock Windows 10/11).
- Picks the highest Python 3.11+ from `py` launcher or PATH. Uses `winget` to install Python if absent.
- Creates a **per-user** venv at `%LOCALAPPDATA%\Hermes\venv`. No admin rights required.
- Adds the venv's `Scripts` dir to user PATH (skip with `-NoPath`).

## Rules
- `$ErrorActionPreference = "Stop"` always — fail fast on installer errors.
- Don't touch `HKLM` or machine PATH. User scope only.
- Don't run as admin unless explicitly required — we never should be.
- Keep the script idempotent: re-running must be safe.
