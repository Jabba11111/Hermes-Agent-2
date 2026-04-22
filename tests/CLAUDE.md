# CLAUDE.md — tests

`pytest` suite.

## Conventions
- `tests/conftest.py` sets `HERMES_HOME` to a temp dir, forces `HERMES_MODEL_PROVIDER=fake`, and allows non-Windows execution via `HERMES_ALLOW_NON_WINDOWS=1`. Don't bypass it — use it.
- Mark Windows-only tests with `@pytest.mark.windows_only` and gate them on `sys.platform == "win32"`.
- Async tests rely on `asyncio_mode = "auto"` (set in `pyproject.toml`). Just define `async def test_…` — no `@pytest.mark.asyncio` needed.
- Tests must be hermetic: no network, no PowerShell, no real LLM calls. Use the fake provider.
