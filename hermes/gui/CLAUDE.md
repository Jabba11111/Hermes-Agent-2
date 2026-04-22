# CLAUDE.md — hermes/gui

FastAPI backend + static SPA + PyWebView wrapper. Launch with `hermes gui`.

## Layout
- `server.py` — FastAPI app factory (`create_app`) + `serve()` + `serve_async()`.
- `webview.py` — `launch()` spawns the server in a thread and opens a PyWebView window (Edge WebView2 on Windows). Falls back to `webbrowser.open` if PyWebView isn't installed.
- `static/index.html|style.css|app.js` — single-page UI. No build step. Don't pull in npm.

## API contract (server.py)
- `GET  /api/config` — redacted (booleans only for `has_*_key`). **Never** return raw keys.
- `POST /api/config` — applies env-var patches + clears `get_settings` cache.
- `POST /api/keys/{name}` — writes to Windows Credential Manager via `keyring`. Service name `hermes-agent`.
- `POST /api/chat` / `/api/chat/stream` — SSE streaming via the provider's `stream()`.
- `POST /api/sandbox/{start,stop}` — backend lifecycle; keeps one active backend in `_active_sandbox`.

## Rules
- Keep `static/` dependency-free. No frameworks, no bundlers. Keeps the GUI installable anywhere without Node.
- All keys enter the system via the `/api/keys/*` endpoint. Never persist them in the repo or in env files.
- SSE lines: `data: <delta>\n\n`. Frontend parser splits on `\n` and ignores non-`data:` lines.
- WebView2 runtime is bundled with Windows 11 and recent Windows 10. No bundled Chromium.
