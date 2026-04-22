"""Singularity/Apptainer CLI backend. Linux-only; on Windows routed through WSL2."""
from __future__ import annotations

import asyncio
import shlex
import shutil
import sys
from typing import Any

from hermes.backends.base import BackendError, ExecResult


class SingularityBackend:
    name = "singularity"

    def __init__(self, image: str, wsl_distro: str | None = None) -> None:
        self.image = image
        self.wsl_distro = wsl_distro  # e.g. "Ubuntu" for Windows routing

    def _cmd(self, args: list[str]) -> list[str]:
        if sys.platform == "win32":
            if not self.wsl_distro:
                raise BackendError(
                    "Singularity on Windows requires WSL. Pass wsl_distro='Ubuntu' "
                    "(or similar)."
                )
            return ["wsl", "-d", self.wsl_distro, "--"] + args
        return args

    def _binary(self) -> str:
        for exe in ("singularity", "apptainer"):
            if shutil.which(exe):
                return exe
        if sys.platform != "win32":
            raise BackendError("singularity / apptainer not on PATH")
        return "singularity"  # deferred to WSL

    async def _run(self, *args: str, timeout_sec: int = 60) -> ExecResult:
        full = self._cmd(list(args))
        proc = await asyncio.create_subprocess_exec(
            *full, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec)
        except TimeoutError:
            proc.kill()
            return ExecResult(124, "", f"timeout after {timeout_sec}s")
        return ExecResult(
            proc.returncode or 0,
            out.decode("utf-8", errors="replace"),
            err.decode("utf-8", errors="replace"),
        )

    async def start(self) -> None: ...
    async def stop(self) -> None: ...

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        binary = self._binary()
        return await self._run(
            binary, "exec", self.image, "sh", "-lc", command, timeout_sec=timeout_sec
        )

    async def put(self, remote_path: str, content: str) -> None:
        escaped = shlex.quote(content)
        res = await self.exec(
            f"mkdir -p $(dirname {shlex.quote(remote_path)}) && printf '%s' {escaped} > {shlex.quote(remote_path)}"
        )
        if not res.ok:
            raise BackendError(res.stderr)

    async def get(self, remote_path: str) -> str:
        res = await self.exec(f"cat {shlex.quote(remote_path)}")
        return res.stdout

    async def status(self) -> dict[str, Any]:
        return {"name": self.name, "image": self.image, "via_wsl": bool(self.wsl_distro)}
