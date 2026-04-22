# CLAUDE.md — root

Windows-native rebuild of `nousresearch/hermes-agent`. Python 3.11+, Typer CLI **+ FastAPI/PyWebView GUI**, async.

## Non-negotiables
- **Windows-first.** No `fork`, no bash assumptions, no `/tmp`. Use `pathlib.Path`, `platformdirs`, `asyncio.create_subprocess_exec`, `multiprocessing.get_context("spawn")`.
- **Data dir** = `%LOCALAPPDATA%\Hermes` (override via `HERMES_HOME`). Everything persistent lives there — never in the repo.
- **Shell** is PowerShell 7 (`pwsh`) by default, fallback `powershell`, last resort `cmd`.
- **Secrets** via `keyring` (Windows Credential Manager) / `.env` / `HERMES_*` env vars. Never commit keys. GUI never returns raw key values — only booleans.
- **No network on import.** Side effects at load time are for tool/plugin registration only.

## When to read which CLAUDE.md
| Change touches…                          | Read this file                  |
|------------------------------------------|---------------------------------|
| Loop / messages / approval               | `hermes/agent/CLAUDE.md`        |
| Built-in tools, PowerShell sandbox       | `hermes/tools/CLAUDE.md`        |
| Real LLM adapters (Gemini, custom, …)    | `hermes/providers/CLAUDE.md`    |
| Execution backends (Docker/CubeSandbox…) | `hermes/backends/CLAUDE.md`     |
| Telegram/Discord/Slack/WhatsApp/Signal   | `hermes/gateway/CLAUDE.md`      |
| Markdown skills, self-improvement        | `hermes/skills/CLAUDE.md`       |
| Learning loop (nudger/summarizer/…)      | `hermes/learning/CLAUDE.md`     |
| Cron scheduler                           | `hermes/scheduler/CLAUDE.md`    |
| Subagent spawning                        | `hermes/subagent/CLAUDE.md`     |
| RL (trajectory/atropos/compression)      | `hermes/rl/CLAUDE.md`           |
| Entry-point plugins                      | `hermes/plugins/CLAUDE.md`      |
| SQLite / FTS5 / profile                  | `hermes/memory/CLAUDE.md`       |
| MCP stdio                                | `hermes/mcp/CLAUDE.md`          |
| `hermes <cmd>` CLI                       | `hermes/cli/CLAUDE.md`          |
| Textual TUI                              | `hermes/tui/CLAUDE.md`          |
| FastAPI / PyWebView GUI                  | `hermes/gui/CLAUDE.md`          |
| PowerShell installer                     | `scripts/CLAUDE.md`             |
| Tests                                    | `tests/CLAUDE.md`               |

**Load root + the one submodule file for the task.** Don't pull them all.

## Commands
```powershell
./scripts/install.ps1            # install into %LOCALAPPDATA%\Hermes\venv
pip install -e .[dev,gui]        # dev install + GUI extras
pip install -e .[all]            # everything (discord, slack, modal, ssh, …)
pytest -q                        # run tests
ruff check .                     # lint
hermes --version
hermes gui                       # launch GUI (native window via PyWebView)
hermes gui --no-webview          # fall back to system browser
hermes providers                 # list LLM providers
hermes backends                  # list execution backends
```

## Architecture in one sentence
`Agent.run()` loops: `providers.load(name).complete()` returns a `Message`; if it contains `ToolCall`s they go through `approval.approve()` → `tools.registry.invoke()` → `ToolResult`s appended as a `Role.tool` message; repeat until no tool calls or `max_steps`. Execution of shell/container tools is routed through a `Backend` (local by default; `cubesandbox` for <60 ms isolated sandboxes).

## Conventions
- Absolute paths in tool args. Tools reject relative paths.
- Public APIs re-exported in each subpackage's `__init__.py`. Import from `hermes.<sub>`.
- New providers: subclass `OpenAICompatible` (if compatible) or write a full class; add to `hermes/providers/__init__.py::_BUILTIN`; add default model to `GET /api/providers` in the GUI.
- New backends: implement the `Backend` protocol; add to `hermes/backends/__init__.py::_REGISTRY`.
- New tools: `@tool(...)` decorator in `hermes/tools/base.py`. Schema is JSON-Schema shape.
