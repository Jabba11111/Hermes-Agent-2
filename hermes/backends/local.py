"""Local Windows backend. Runs via PowerShell / cmd."""
from __future__ import annotations

import asyncio
import os
import shutil
from pathlib import Path

from hermes.backends.base import BackendError, ExecResult
from hermes.config import get_settings


class LocalBackend:
    name = "local"

    def __init__(self) -> None:
        self._started = False

    async def start(self) -> None:
        self._started = True

    async def stop(self) -> None:
        self._started = False

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        shell = get_settings().shell
        exe = shutil.which(shell) or shutil.which("pwsh") or shutil.which("powershell") or shutil.which("cmd")
        if exe is None:
            raise BackendError("no shell available on PATH")
        args = (
            [exe, "-NoProfile", "-NonInteractive", "-Command", command]
            if shell in {"pwsh", "powershell"}
            else [exe, "/C", command]
        )
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=os.environ.copy(),
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
        except TimeoutError:
            proc.kill()
            return ExecResult(exit_code=124, stdout="", stderr=f"timeout after {timeout_sec}s")
        return ExecResult(
            exit_code=proc.returncode or 0,
            stdout=out.decode("utf-8", errors="replace"),
            stderr=err.decode("utf-8", errors="replace"),
        )

    async def put(self, remote_path: str, content: str) -> None:
        p = Path(remote_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    async def get(self, remote_path: str) -> str:
        return Path(remote_path).read_text(encoding="utf-8")

    async def status(self) -> dict:
        return {"name": self.name, "started": self._started, "platform": os.name}
