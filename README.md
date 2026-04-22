# Hermes Agent — Windows Rebuild

A Windows-native rebuild of the [NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent) framework. The upstream project only ships a bash installer and targets Linux / macOS / WSL2; this rebuild runs natively on Windows 10/11 with PowerShell.

> Architectural parity with upstream (agent loop, tools, skills, plugins, memory, MCP, gateways) — but every path, shell, process model, and installer is Windows-first.

## Install (Windows 10/11)

```powershell
# From a PowerShell (admin not required) prompt:
iwr -useb https://raw.githubusercontent.com/jabba11111/hermes-agent/claude/hermes-windows-rebuild-dnssu/scripts/install.ps1 | iex
hermes setup
```

Or from a local clone:

```powershell
git clone https://github.com/jabba11111/hermes-agent.git
cd hermes-agent
./scripts/install.ps1
```

## Usage

```powershell
hermes                 # Interactive TUI
hermes model           # Switch LLM provider/model
hermes tools           # List/enable tools
hermes skills          # Manage skills
hermes gateway         # Start messaging bridge
hermes setup           # Configuration wizard
```

## Layout

| Path             | Purpose                                      |
|------------------|----------------------------------------------|
| `hermes/agent/`  | Agent loop, ReAct, subagent spawn            |
| `hermes/tools/`  | Built-in tools (fs, powershell, http, …)     |
| `hermes/skills/` | Markdown-based self-improving skills         |
| `hermes/plugins/`| Entry-point plugin loader                    |
| `hermes/memory/` | SQLite + FTS5 session & profile store        |
| `hermes/mcp/`    | Model Context Protocol client                |
| `hermes/gateway/`| Telegram/Discord/Slack adapters              |
| `hermes/cli/`    | `typer` command-line interface               |
| `hermes/tui/`    | `textual` terminal UI                        |
| `hermes/config/` | pydantic-settings config + secrets           |
| `scripts/`       | PowerShell installer, helpers                |
| `tests/`         | `pytest` suite                               |

## CLAUDE.md Hierarchy

This repo is optimised for Claude Code. A root [`CLAUDE.md`](./CLAUDE.md) gives the 60-second overview; each subsystem has its own `CLAUDE.md` so Claude only needs to load the root + one submodule file to get working — keeping context windows small.

## License

MIT — matches upstream.
