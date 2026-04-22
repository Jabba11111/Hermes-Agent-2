# CLAUDE.md — hermes/config

`pydantic-settings`-driven configuration.

## Sources (highest precedence wins)
1. `HERMES_*` environment variables.
2. `.env` in the current working dir.
3. Defaults in `Settings`.

## Paths
- `hermes_home()` = `%LOCALAPPDATA%\Hermes` (override via `HERMES_HOME`). Always create on read.
- `Settings.db_path()`, `.skills_dir()`, `.plugins_dir()` are the canonical derived paths — don't rebuild them ad hoc elsewhere.

## Rules
- `get_settings()` is `lru_cache`d. In tests, call `.cache_clear()` after monkey-patching env vars (`tests/conftest.py` already does this).
- Don't add new provider keys as required fields; keep them optional so `fake` provider works offline.
