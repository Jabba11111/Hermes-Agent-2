# CLAUDE.md — hermes/tui

Textual-based terminal UI.

## Rules
- **Lazy-import** `textual` inside `run_tui()` — many environments (CI, plain SSH, tests) don't have it. If the import fails, print a friendly message and return; don't raise.
- Widgets stay thin: they call `HermesApp._chat_once`. Keep all agent logic in `hermes/agent/`.
- On Windows, Textual needs the default `ProactorEventLoop` — don't override the policy here.
