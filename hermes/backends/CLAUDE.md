# CLAUDE.md — hermes/backends

Execution environments. Common contract: `start/stop/exec/put/get/status`. All async.

## Backends
- `local` — Windows-native via PowerShell / cmd.
- `docker` — shells out to `docker` CLI. Works against Docker Desktop (Windows), rootless Docker, colima.
- `ssh` — paramiko, optional extra (`[ssh]`).
- `daytona` — HTTP against `HERMES_DAYTONA_URL`, hibernate/wake aware.
- `modal` — optional extra (`[modal]`), uses `modal.Sandbox`.
- `singularity` — CLI wrapper. On Windows, routes through WSL (`wsl_distro="Ubuntu"`).
- `cubesandbox` — Tencent CubeSandbox (<60 ms spin-up). E2B-compatible REST at `HERMES_CUBE_URL` (default `http://127.0.0.1:3000`). On Windows the daemon runs in WSL2; we just speak HTTP.

## Rules
- Backends must tolerate being reused — `start()` should be idempotent for reconnects.
- No shell-string interpolation of user-controlled data (`shlex.quote` or `exec_command`).
- Errors raise `BackendError`; short-lived failures become `ExecResult(exit_code != 0)`.
- Don't import heavy SDKs at module top — do it inside `__init__` so the registry can enumerate names without them installed.
