"""Backend contract: a place to execute commands / files on behalf of the agent."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class BackendError(RuntimeError):
    pass


@dataclass
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str = ""

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


class Backend(Protocol):
    name: str

    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    async def exec(self, command: str, timeout_sec: int = 60) -> ExecResult: ...
    async def put(self, remote_path: str, content: str) -> None: ...
    async def get(self, remote_path: str) -> str: ...
    async def status(self) -> dict: ...
