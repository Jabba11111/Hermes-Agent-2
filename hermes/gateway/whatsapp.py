"""WhatsApp gateway via the official Cloud API (Meta Graph v19.0).

Webhook-driven. This adapter exposes `handle_webhook(payload)` so the GUI's
FastAPI server can forward POSTs from Meta. For sending, it POSTs to the
Graph messaging endpoint. Tokens: HERMES_WHATSAPP_TOKEN, HERMES_WHATSAPP_PHONE_ID.
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from hermes.gateway.base import GatewayError, GatewayMessage, Handler


class WhatsAppGateway:
    name = "whatsapp"
    api_base = "https://graph.facebook.com/v19.0"

    def __init__(self, token: str | None = None, phone_id: str | None = None) -> None:
        self.token = token or os.environ.get("HERMES_WHATSAPP_TOKEN")
        self.phone_id = phone_id or os.environ.get("HERMES_WHATSAPP_PHONE_ID")
        if not (self.token and self.phone_id):
            raise GatewayError("missing HERMES_WHATSAPP_TOKEN / HERMES_WHATSAPP_PHONE_ID")
        self._handler: Handler | None = None
        self._lock = asyncio.Lock()

    async def start(self, handler: Handler) -> None:
        self._handler = handler

    async def stop(self) -> None:
        self._handler = None

    async def send(self, msg: GatewayMessage) -> None:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(
                f"{self.api_base}/{self.phone_id}/messages",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": msg.channel,
                    "type": "text",
                    "text": {"body": msg.text},
                },
            )
            r.raise_for_status()

    async def handle_webhook(self, payload: dict[str, Any]) -> None:
        if self._handler is None:
            return
        async with self._lock:
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    for m in change.get("value", {}).get("messages") or []:
                        text = m.get("text", {}).get("body", "")
                        gm = GatewayMessage(
                            channel=m.get("from", ""), author=m.get("from", ""), text=text
                        )
                        reply = await self._handler(gm)
                        if reply:
                            await self.send(
                                GatewayMessage(channel=gm.channel, author="hermes", text=reply)
                            )
