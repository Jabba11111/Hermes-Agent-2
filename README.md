# Hermes Agent — Windows Rebuild

A Windows-native rebuild of the [NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent) framework, with a native **GUI** on top (FastAPI + WebView2).

> Architectural parity with upstream (agent loop, tools, skills, plugins, memory, MCP, learning loop, gateways, RL) — but every path, shell, process model, and installer is Windows-first.

## Features

| Subsystem        | What ships                                                                 |
|------------------|---------------------------------------------------------------------------|
| **GUI**          | FastAPI backend + PyWebView native window. Chat, model picker (incl. self-hosted), tools/skills panels, sandbox controls, keys panel (Windows Credential Manager). |
| **Providers**    | `anthropic`, `openai`, `openrouter`, **`gemini`**, `nvidia_nim`, `huggingface`, **`custom`** (bring-your-own OpenAI-compatible endpoint — Xiaomi MiMo, z.ai, Kimi, MiniMax, vLLM, Ollama, LM Studio, llama.cpp server, Nous Portal, …), `fake`. |
| **Backends**     | `local` (PowerShell), `docker`, `ssh`, `daytona`, `modal`, `singularity` (via WSL on Windows), **`cubesandbox`** (Tencent CubeSandbox, <60 ms cold start). |
| **Gateways**     | `telegram` (Bot API HTTP), `discord` (discord.py), `slack` (Socket Mode), `whatsapp` (Meta Cloud API webhook), `signal` (signal-cli-rest-api). |
| **Learning loop**| Nudger, LLM summariser, auto skill creation, Honcho-style profiler.        |
| **Scheduler**    | Asyncio cron (interval + daily).                                           |
| **Subagents**    | `multiprocessing` spawn-context workers (Windows-safe).                    |
| **RL**           | Trajectory batch generator, zstd/gzip compression, Atropos env shim.       |
| **CLI**          | `hermes`, `gui`, `setup`, `model`, `tools`, `skills`, `gateway`, `ask`, `providers`, `backends`. |

## Install (Windows 10/11)

> **Hermes is not on PyPI** (yet). Always install from a local clone — `pip install hermes-agent` will fail with "no matching distribution".

### Easiest: double-click `start.bat`

```
git clone -b claude/hermes-windows-rebuild-dnssu https://github.com/Jabba11111/hermes-agent
cd hermes-agent
start.bat                    # installs hermes+[gui] on first run, then launches `hermes gui`
```

`start.bat` takes care of everything — it bypasses PowerShell's ExecutionPolicy, detects an already-installed venv, and skips reinstallation on subsequent runs. Flags:

```
start.bat /extras all        # pass extras through to the installer (default: gui)
start.bat /skip-install      # just launch, no install
start.bat /reinstall         # force reinstall even if already present
```

### Manual: call the installer directly

```powershell
.\scripts\install.cmd -Extras all       # .cmd wrapper — ignores ExecutionPolicy
.\scripts\install.ps1 -Extras all       # direct — needs RemoteSigned or Bypass
hermes gui
```

> **PowerShell refuses with "running scripts is disabled on this system"?** Default `Restricted` ExecutionPolicy on consumer Windows blocks unsigned `.ps1`. Use `install.cmd` (which bypasses per-invocation) or relax the policy for your user once: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
>
> **Running from Git Bash / MSYS?** Use the bash shim: `./scripts/install.sh -Extras all`.

The installer accepts an `-Extras` switch:

```powershell
.\scripts\install.ps1                 # default → installs hermes-agent[gui]
.\scripts\install.ps1 -Extras all     # everything optional (discord, slack, ssh, modal, mcp, ...)
.\scripts\install.ps1 -Extras none    # core only, no PyWebView
.\scripts\install.ps1 -Extras "gui,discord,slack"  # custom mix
```

Manual / dev install (skip the PowerShell wrapper):

```powershell
# from the cloned repo root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[all]                 # editable + all extras
hermes --version
```

Available extras: `gui` (PyWebView), `mcp`, `ssh` (paramiko), `discord` (discord.py), `slack` (slack_sdk), `modal`, `compression` (zstandard), `dev` (pytest+ruff+mypy), `all` (everything).

## Using the GUI

`hermes gui` opens a native window (Edge WebView2, no Chromium bundle). Use `--no-webview` to fall back to the system browser.

- **Chat** — streaming replies via SSE.
- **Model** — pick provider + model. The "Custom / self-hosted" fieldset lets you point Hermes at any OpenAI-compatible endpoint you run yourself.
- **Keys** — stored in Windows Credential Manager; the UI never returns them.
- **Sandbox** — start/stop CubeSandbox (or any other backend) and see live status.
- **Tools / Skills / Gateways** — browse what's wired.

## CubeSandbox

Sub-60 ms isolated VMs via Tencent's RustVMM/KVM sandbox. Run the daemon inside WSL2:
```bash
# inside WSL2 Ubuntu
git clone https://github.com/TencentCloud/CubeSandbox.git
cd CubeSandbox/dev-env && ./prepare_image.sh && ./run_vm.sh
curl -sL https://github.com/TencentCloud/CubeSandbox/raw/master/deploy/one-click/online-install.sh | bash
cubemastercli tpl create-from-image --image ccr.ccs.tencentyun.com/ags-image/sandbox-code:latest --writable-layer-size 1G
```
Then, from Windows:
```powershell
$env:HERMES_CUBE_URL = "http://127.0.0.1:3000"
$env:HERMES_CUBE_TEMPLATE = "sandbox-code"
hermes gui   # Sandbox panel → Start
```

## Layout

```
hermes/
  agent/       loop, messages, approval, provider facade
  providers/   real LLM adapters (anthropic, openai, gemini, custom, …)
  tools/       registry + built-ins (fs, http, powershell, …)
  backends/    exec envs (local, docker, ssh, daytona, modal, singularity, cubesandbox)
  gateway/     telegram/discord/slack/whatsapp/signal
  learning/    nudger, summarizer, skill_creator, profiler
  scheduler/   asyncio cron
  subagent/    spawn-context subagents
  rl/          trajectory, compression, atropos
  memory/      sqlite + FTS5
  skills/      markdown skills registry
  plugins/     entry-point plugin loader
  mcp/         MCP stdio skeleton
  cli/         typer CLI
  tui/         textual TUI
  gui/         FastAPI + static HTML/JS + pywebview
  config/      pydantic-settings
scripts/       install.ps1, uninstall.ps1
tests/         pytest suite (hermetic)
```

## CLAUDE.md hierarchy

Optimised for Claude Code: one short root `CLAUDE.md` with a decision table, plus a focused per-category `CLAUDE.md` in every subsystem. Claude loads **root + one submodule file** per task → minimal context.

## License

MIT.
