#!/usr/bin/env bash
# Bash wrapper around scripts/install.ps1.
#
# Convenience for running the installer from Git Bash / MSYS / WSL on Windows.
# All flags are forwarded verbatim to PowerShell, e.g.:
#
#     ./scripts/install.sh -Extras all
#     ./scripts/install.sh -NoPath
#
# The .ps1 itself remains the canonical installer — this just spares Windows
# users a "syntax error near unexpected token" when they instinctively try to
# run the .ps1 from a Bash prompt.
set -euo pipefail

dir="$(cd "$(dirname "$0")" && pwd)"
ps1="$dir/install.ps1"

if [[ ! -f "$ps1" ]]; then
    echo "error: $ps1 not found" >&2
    exit 1
fi

for candidate in pwsh.exe pwsh powershell.exe powershell; do
    if command -v "$candidate" >/dev/null 2>&1; then
        exec "$candidate" -NoProfile -ExecutionPolicy Bypass -File "$ps1" "$@"
    fi
done

cat >&2 <<'MSG'
error: no PowerShell interpreter (pwsh / powershell) on PATH.

Hermes targets Windows; the installer needs PowerShell. On Windows install
PowerShell 7:   winget install --id Microsoft.PowerShell -e
or use the bundled Windows PowerShell 5.1.

If you really meant to install on a non-Windows host, run:
    python -m venv .venv && source .venv/bin/activate
    pip install -e .[all]
MSG
exit 1
