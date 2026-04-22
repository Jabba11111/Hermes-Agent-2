# CLAUDE.md — hermes/gui

FastAPI backend + glassmorphism React SPA + PyWebView wrapper. Launch via `hermes gui`.

## Layout
- `server.py` — `create_app()` factory, `serve()` / `serve_async()`. Holds a process-local `_state` dict (no DB) for MCP clients, gateway instances, subagents, skill on/off, active backend, and the CLI ring buffer.
- `webview.py` — runs `serve()` in a thread, opens an Edge WebView2 window via `pywebview` (falls back to `webbrowser.open`).
- `static/` — single-file design from the Anthropic Design handoff.
  - `index.html` — shell. Loads React 18 + Babel-standalone via CDN, references the local CSS / aurora canvas / api wrapper / JSX components.
  - `styles.css` — full glassmorphism system: hue-driven oklch palette, vibe variants (aurora/deep/dusk), light + dark themes, glass primitive (backdrop-filter), topbar/sidebar/focus-pane layout, cards, agent loop ReAct canvas, sandbox 3D cube, modal, tweaks panel, responsive guard.
  - `aurora.js` — ambient canvas (drifting blobs + particles); reads live `--hue` so the accent slider retints in real time.
  - `api.js` — `window.HermesAPI` fetch wrappers (one helper per endpoint group); `streamAgent()` is an async generator over the `/api/agent/run` SSE feed.
  - `app.jsx` — top-level App component. Hydrates from the catalogue endpoints on mount, debounces config writes (350 ms), polls approvals (1 s) and CLI lines (1.5 s).
  - `components/{panels,agent_loop,providers,sidebar,topbar,modals,tweaks}.jsx` — pure presentation; every interactive element receives a callback so app.jsx wires it to a backend route.

## API contract (server.py)

Catalogue / config:
- `GET /api/config` — redacted (`has_*_key` booleans only). **Never** return raw key values.
- `POST /api/config` — env-var patch + `get_settings.cache_clear()`.
- `POST /api/keys/{name}` — writes to Windows Credential Manager (`keyring`, service `hermes-agent`) **and** sets `HERMES_<NAME>` for the current process.
- `GET /api/{providers,backends,gateways,tools}`, `GET /api/skills/extended`.

Chat / agent:
- `POST /api/chat` — one-shot.
- `POST /api/chat/stream` — token SSE from the provider's `stream()`.
- `POST /api/agent/run` — SSE feed of `Agent.events()` (kinds: `thought`, `tool`, `approve`, `result`, `token`, `error`; node hint drives the loop-canvas highlight).

Runtime mutation:
- `POST /api/sandbox/{start,stop}`, `GET /api/sandbox/status`.
- `POST /api/skills/{name}/toggle` — per-session on/off.
- `POST /api/skills` — create/update (body: `{name, body}`; name is slugified, front-matter auto-added if absent, written to `%LOCALAPPDATA%\Hermes\skills\<slug>.md`).
- `GET /api/skills/{name}` — read parsed body for the editor.
- `DELETE /api/skills/{name}` — remove the file.
- `GET/POST /api/mcp` + `POST /api/mcp/{n}/{toggle,delete}`.
- `POST /api/gateways/{n}/{start,stop}`.
- `GET /api/subagents` + `POST /api/subagents/spawn` (uses `hermes.subagent.spawn`).
- `GET /api/approvals`, `POST /api/approvals/{id}/{approve,deny}`.

Search / mirror:
- `POST /api/memory/search` — unified across SQLite-FTS5 sessions + tools/skills/providers/backends/mcp catalogue.
- `GET /api/cli/lines`, `POST /api/cli/run` — bounded subprocess invocation of `hermes <subcommand>`, output appended to a 200-line ring buffer.

## Rules
- Keep `static/` dependency-free. No bundlers, no npm, no React/Babel local install — CDN only. Keeps the GUI installable on any Windows host with Python.
- All keys enter via `/api/keys/*`. Never persist them in the repo, in env files, or echo them back from any endpoint.
- SSE format: `data: <payload>\n\n`. Frontend parser splits on `\n` and ignores non-`data:` lines. `[DONE]` terminates the stream.
- Approval flow: agent runs with `gui_mode=True`, which routes the gate through `ApprovalQueue.get()`. The frontend polls `/api/approvals`, opens the modal automatically when a request appears, and resolves it via `/approve` or `/deny`.
- WebView2 ships with Windows 11 and recent Windows 10 — no bundled Chromium needed.
- `_state` is per-process and intentionally non-persistent. If you need durability, write to `hermes/memory/` instead.
