"""Gateway adapter contract for messaging platforms."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol


class GatewayError(RuntimeError):
    pass


@dataclass
class GatewayMessage:
    channel: str
    author: str
    text: str


Handler = Callable[[GatewayMessage], Awaitable[str | None]]


class Gateway(Protocol):
    name: str

    async def start(self, handler: Handler) -> None: ...
    async def send(self, msg: GatewayMessage) -> None: ...
    async def stop(self) -> None: ...
