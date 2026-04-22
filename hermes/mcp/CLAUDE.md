# CLAUDE.md — hermes/mcp

Minimal Model Context Protocol stdio client skeleton.

## Windows quirks
- Always spawn with `creationflags=subprocess.CREATE_NO_WINDOW` to prevent flashing console windows. Already handled in `MCPClient.spawn`.
- Do not rely on `asyncio.open_unix_connection` — Windows has no unix sockets. Use named pipes (`\\.\pipe\...`) or stdio.
- UTF-8 I/O: open subprocess streams as bytes and decode explicitly with `errors="replace"`.

## Install
The real protocol SDK is optional: `pip install hermes-agent[mcp]`. The stub here just spawns the process — wire the actual JSON-RPC framing against the `mcp` package when you need it.
