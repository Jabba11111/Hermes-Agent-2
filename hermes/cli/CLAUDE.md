# CLAUDE.md — hermes/cli

Typer CLI. Entry point `hermes = hermes.cli.main:app` (see `pyproject.toml`).

## Commands
- `hermes` (no subcommand) → drops into the Textual TUI.
- `hermes setup` → show config paths / current settings.
- `hermes model` / `tools` / `skills` / `plugins` → introspection.
- `hermes gateway <name>` → start a gateway stub.
- `hermes ask "<prompt>"` → single-shot chat.

## Rules
- Never print secrets in output (`Settings` has `*_api_key` fields; don't dump the whole object).
- Error UX: use `console.print` + `typer.Exit(code=...)`, not raw exceptions.
- TUI is lazy-imported in `_root` via `hermes.tui.run_tui` so headless environments without `textual` still work for other commands.
