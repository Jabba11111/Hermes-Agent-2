"""Signal gateway via signal-cli-rest-api.

The easiest Windows-compatible Signal path is to run bbernhard/signal-cli-rest-api
in Docker and talk to it over HTTP. Configure HERMES_SIGNAL_URL (e.g.
http://localhost:8080) and HERMES_SIGNAL_NUMBER (your registered Signal number).
"""
from __future__ import annotations

import asyncio
import os

import httpx

from hermes.gateway.base import GatewayError, GatewayMessage, Handler


class SignalGateway:
    name = "signal"

    def __init__(self, url: str | None = None, number: str | None = None) -> None:
        self.url = (url or os.environ.get("HERMES_SIGNAL_URL", "")).rstrip("/")
        self.number = number or os.environ.get("HERMES_SIGNAL_NUMBER", "")
        if not (self.url and self.number):
            raise GatewayError("missing HERMES_SIGNAL_URL / HERMES_SIGNAL_NUMBER")
        self._task: asyncio.Task | None = None
        self._handler: Handler | None = None

    async def start(self, handler: Handler) -> None:
        self._handler = handler
        self._task = asyncio.create_task(self._poll())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def send(self, msg: GatewayMessage) -> None:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(
                f"{self.url}/v2/send",
                json={"number": self.number, "recipients": [msg.channel], "message": msg.text},
            )
            r.raise_for_status()

    async def _poll(self) -> None:
        async with httpx.AsyncClient(timeout=None) as c:
            while True:
                try:
                    r = await c.get(f"{self.url}/v1/receive/{self.number}", timeout=65)
                    r.raise_for_status()
                    for item in r.json() or []:
                        env = item.get("envelope", {})
                        src = env.get("source", "")
                        text = env.get("dataMessage", {}).get("message", "")
                        if text and src and self._handler:
                            reply = await self._handler(
                                GatewayMessage(channel=src, author=src, text=text)
                            )
                            if reply:
                                await self.send(
                                    GatewayMessage(channel=src, author="hermes", text=reply)
                                )
                except Exception:
                    await asyncio.sleep(3)
