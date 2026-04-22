# CLAUDE.md — root

Windows-native rebuild of `nousresearch/hermes-agent`. Python 3.11+, Typer CLI, async.

## Non-negotiables
- **Windows-first.** No `fork`, no bash assumptions, no `/tmp`. Use `pathlib.Path`, `platformdirs`, `asyncio.create_subprocess_exec`.
- **Data dir** = `%LOCALAPPDATA%\Hermes` (override via `HERMES_HOME`). Everything persistent lives there — never in the repo.
- **Shell** is PowerShell 7 (`pwsh`) by default, fallback `powershell`, last resort `cmd`. Never assume bash.
- **Secrets** via `keyring` / `.env` / `HERMES_*` env vars. Never commit keys.
- **No network on import.** Side effects at module load are fine only for tool/plugin registration.

## When to read which CLAUDE.md
| Change touches…                    | Read this file                   |
|-----------------------------------|----------------------------------|
| Loop / provider / messages / approval | `hermes/agent/CLAUDE.md`        |
| Built-in tools, PowerShell sandbox | `hermes/tools/CLAUDE.md`         |
| Markdown skills, self-improve      | `hermes/skills/CLAUDE.md`        |
| Entry-point plugins                | `hermes/plugins/CLAUDE.md`       |
| SQLite / FTS5 / profile            | `hermes/memory/CLAUDE.md`        |
| MCP stdio                          | `hermes/mcp/CLAUDE.md`           |
| Telegram/Discord/Slack adapters    | `hermes/gateway/CLAUDE.md`       |
| `hermes <cmd>` CLI                 | `hermes/cli/CLAUDE.md`           |
| Textual UI                         | `hermes/tui/CLAUDE.md`           |
| PowerShell installer               | `scripts/CLAUDE.md`              |
| Tests                              | `tests/CLAUDE.md`                |

Load **root + the one submodule file** for your task. Don't pull them all.

## Commands
```powershell
./scripts/install.ps1        # install into %LOCALAPPDATA%\Hermes\venv
pip install -e .[dev]        # dev install
pytest -q                    # run tests
ruff check .                 # lint
hermes --version             # smoke
```

## Architecture in one sentence
`Agent.run()` loops: provider returns a `Message`; if it contains `ToolCall`s they go through `approval.approve()` → `tools.registry.invoke()` → `ToolResult`s appended as a `Role.tool` message; repeat until no tool calls or `max_steps`.

## Conventions
- Absolute paths in tool args. Tools reject relative paths.
- Public APIs re-exported in each subpackage's `__init__.py`. Import from `hermes.<sub>`, never deep module paths, from outside the subpackage.
- New tools: use `@tool(...)` from `hermes.tools.base`. Schema is JSON Schema-compatible.
- New providers: add a class with `async def complete(messages, tools) -> Message`; wire it in `hermes/agent/provider.py::load_provider`.
