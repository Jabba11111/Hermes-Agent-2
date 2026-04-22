"""Telegram gateway. Long-polling via Bot API HTTP — no SDK dependency."""
from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from hermes.gateway.base import GatewayError, GatewayMessage, Handler


class TelegramGateway:
    name = "telegram"
    base_tmpl = "https://api.telegram.org/bot{token}"

    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.environ.get("HERMES_TELEGRAM_TOKEN")
        if not self.token:
            raise GatewayError("missing HERMES_TELEGRAM_TOKEN")
        self.base = self.base_tmpl.format(token=self.token)
        self._offset = 0
        self._task: asyncio.Task | None = None
        self._handler: Handler | None = None

    async def start(self, handler: Handler) -> None:
        self._handler = handler
        self._task = asyncio.create_task(self._poll())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            import contextlib

            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def send(self, msg: GatewayMessage) -> None:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(
                f"{self.base}/sendMessage",
                json={"chat_id": msg.channel, "text": msg.text},
            )
            r.raise_for_status()

    async def _poll(self) -> None:
        async with httpx.AsyncClient(timeout=None) as c:
            while True:
                try:
                    r = await c.get(
                        f"{self.base}/getUpdates",
                        params={"offset": self._offset, "timeout": 25},
                        timeout=30,
                    )
                    r.raise_for_status()
                    for update in r.json().get("result", []):
                        self._offset = update["update_id"] + 1
                        await self._dispatch(update)
                except Exception:
                    await asyncio.sleep(2)

    async def _dispatch(self, update: dict[str, Any]) -> None:
        m = update.get("message") or {}
        chat = m.get("chat", {})
        channel = str(chat.get("id", ""))
        author = m.get("from", {}).get("username") or str(m.get("from", {}).get("id", ""))
        text = m.get("text", "")
        if not text or not channel or self._handler is None:
            return
        reply = await self._handler(GatewayMessage(channel=channel, author=author, text=text))
        if reply:
            await self.send(GatewayMessage(channel=channel, author="hermes", text=reply))
