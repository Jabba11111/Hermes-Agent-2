"""Minimal MCP stdio client skeleton.

The real `mcp` SDK is optional — install with `pip install hermes-agent[mcp]`.
On Windows, stdio transports must spawn with `creationflags=CREATE_NO_WINDOW`
to suppress console pop-ups; that's done here.
"""
from __future__ import annotations

import asyncio
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class MCPClient:
    command: list[str]

    async def spawn(self) -> asyncio.subprocess.Process:
        kwargs: dict = {
            "stdin": asyncio.subprocess.PIPE,
            "stdout": asyncio.subprocess.PIPE,
            "stderr": asyncio.subprocess.PIPE,
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
        return await asyncio.create_subprocess_exec(*self.command, **kwargs)
