"""Gateway registry — stubs only. Real Telegram/Discord/Slack adapters
plug in through entry points in `hermes.plugins`.
"""
from __future__ import annotations

from hermes.gateway.base import Gateway, GatewayMessage


class _StubGateway:
    def __init__(self, name: str):
        self.name = name

    async def start(self) -> None:
        print(f"[{self.name}] stub gateway started (no-op)")

    async def send(self, msg: GatewayMessage) -> None:
        print(f"[{self.name}] {msg.author}@{msg.channel}: {msg.text}")

    async def stop(self) -> None:  # pragma: no cover
        pass


_gateways: dict[str, Gateway] = {
    "telegram": _StubGateway("telegram"),
    "discord": _StubGateway("discord"),
    "slack": _StubGateway("slack"),
}


def available() -> list[str]:
    return sorted(_gateways)


def get(name: str) -> Gateway:
    if name not in _gateways:
        raise KeyError(f"unknown gateway: {name}")
    return _gateways[name]
