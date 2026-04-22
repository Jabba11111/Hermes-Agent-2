"""Gateway adapter contract for messaging platforms."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class GatewayMessage:
    channel: str
    author: str
    text: str


class Gateway(Protocol):
    name: str

    async def start(self) -> None: ...
    async def send(self, msg: GatewayMessage) -> None: ...
    async def stop(self) -> None: ...
