"""Docker backend. Uses Docker Desktop on Windows (named-pipe DOCKER_HOST)."""
from __future__ import annotations

import asyncio
import shlex
import shutil
from typing import Any

from hermes.backends.base import BackendError, ExecResult


class DockerBackend:
    name = "docker"

    def __init__(
        self,
        image: str = "mcr.microsoft.com/windows/nanoserver:ltsc2022",
        mounts: list[str] | None = None,
    ) -> None:
        self.image = image
        self.mounts = mounts or []
        self.container_id: str | None = None

    def _docker(self) -> str:
        exe = shutil.which("docker")
        if not exe:
            raise BackendError("docker CLI not found on PATH. Install Docker Desktop for Windows.")
        return exe

    async def _run(self, *args: str, timeout_sec: int = 60) -> ExecResult:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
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

    async def start(self) -> None:
        docker = self._docker()
        args = [docker, "run", "-d", "--rm"]
        for m in self.mounts:
            args += ["-v", m]
        args += [self.image, "sleep", "infinity"]
        res = await self._run(*args, timeout_sec=120)
        if not res.ok:
            raise BackendError(f"docker run failed: {res.stderr.strip() or res.stdout.strip()}")
        self.container_id = res.stdout.strip()

    async def stop(self) -> None:
        if self.container_id:
            await self._run(self._docker(), "stop", self.container_id, timeout_sec=30)
            self.container_id = None

    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult:
        if not self.container_id:
            raise BackendError("docker backend not started")
        return await self._run(
            self._docker(), "exec", self.container_id, "sh", "-lc", command, timeout_sec=timeout_sec
        )

    async def put(self, remote_path: str, content: str) -> None:
        if not self.container_id:
            raise BackendError("docker backend not started")
        # Heredoc-style write via shell.
        escaped = content.replace("'", "'\\''")
        q = shlex.quote(remote_path)
        cmd = f"mkdir -p $(dirname {q}) && cat > {q} <<'EOF'\n{escaped}\nEOF"
        res = await self.exec(cmd)
        if not res.ok:
            raise BackendError(res.stderr)

    async def get(self, remote_path: str) -> str:
        res = await self.exec(f"cat {shlex.quote(remote_path)}")
        if not res.ok:
            raise BackendError(res.stderr)
        return res.stdout

    async def status(self) -> dict[str, Any]:
        return {"name": self.name, "container": self.container_id, "image": self.image}
