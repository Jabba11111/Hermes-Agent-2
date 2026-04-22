"""Built-in tools. Windows-native implementations only."""
from __future__ import annotations

import asyncio
import datetime as dt
import os
import shutil
from pathlib import Path

import httpx

from hermes.config import get_settings
from hermes.tools.base import tool


@tool(
    "clock",
    "Return the current local date/time in ISO-8601.",
    {"type": "object", "properties": {}},
)
def _clock() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


@tool(
    "fs_read",
    "Read a UTF-8 text file by absolute path. Size capped at 256 KiB.",
    {
        "type": "object",
        "required": ["path"],
        "properties": {"path": {"type": "string"}},
    },
)
def _fs_read(path: str) -> str:
    p = Path(path)
    if not p.is_absolute():
        return "error: path must be absolute"
    if not p.exists():
        return f"error: not found: {p}"
    data = p.read_bytes()[: 256 * 1024]
    return data.decode("utf-8", errors="replace")


@tool(
    "fs_write",
    "Write UTF-8 text to an absolute path. Creates parent dirs.",
    {
        "type": "object",
        "required": ["path", "content"],
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
        },
    },
)
def _fs_write(path: str, content: str) -> str:
    p = Path(path)
    if not p.is_absolute():
        return "error: path must be absolute"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"wrote {len(content)} chars to {p}"


@tool(
    "http_get",
    "HTTP GET a URL and return the first 64 KiB of the body.",
    {
        "type": "object",
        "required": ["url"],
        "properties": {"url": {"type": "string"}},
    },
)
async def _http_get(url: str) -> str:
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        r = await client.get(url)
        return r.text[: 64 * 1024]


@tool(
    "powershell",
    "Run a PowerShell (pwsh) command. Blocked when approval policy denies.",
    {
        "type": "object",
        "required": ["command"],
        "properties": {
            "command": {"type": "string"},
            "timeout_sec": {"type": "integer", "default": 60},
        },
    },
)
async def _powershell(command: str, timeout_sec: int = 60) -> str:
    settings = get_settings()
    shell = settings.shell
    exe = shutil.which(shell) or shutil.which("powershell") or shutil.which("pwsh")
    if exe is None:
        return "error: no PowerShell interpreter found on PATH"

    args: list[str]
    if shell in {"pwsh", "powershell"}:
        args = [exe, "-NoProfile", "-NonInteractive", "-Command", command]
    else:  # cmd
        args = [exe, "/C", command]

    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        env=os.environ.copy(),
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
    except TimeoutError:
        proc.kill()
        return f"error: timeout after {timeout_sec}s"
    return out.decode("utf-8", errors="replace")[: 64 * 1024]


@tool(
    "web_search",
    "Placeholder web search. Returns a stub until a real backend is wired.",
    {
        "type": "object",
        "required": ["query"],
        "properties": {"query": {"type": "string"}},
    },
)
def _web_search(query: str) -> str:
    return f"[stub] web_search({query!r}) — wire a real backend via plugins."
