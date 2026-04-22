"""Slack gateway via Socket Mode.

Requires `pip install hermes-agent[slack]` (slack_sdk). Needs both an app-level
token (xapp-*) for Socket Mode and a bot token (xoxb-*) for posting.
"""
from __future__ import annotations

import asyncio
import os

from hermes.gateway.base import GatewayError, GatewayMessage, Handler


class SlackGateway:
    name = "slack"

    def __init__(self, app_token: str | None = None, bot_token: str | None = None) -> None:
        self.app_token = app_token or os.environ.get("HERMES_SLACK_APP_TOKEN")
        self.bot_token = bot_token or os.environ.get("HERMES_SLACK_BOT_TOKEN")
        if not (self.app_token and self.bot_token):
            raise GatewayError("missing HERMES_SLACK_APP_TOKEN / HERMES_SLACK_BOT_TOKEN")
        try:
            from slack_sdk.socket_mode.aiohttp import SocketModeClient  # type: ignore
            from slack_sdk.web.async_client import AsyncWebClient  # type: ignore
        except ModuleNotFoundError as e:
            raise GatewayError("install slack_sdk: pip install hermes-agent[slack]") from e
        self._SocketModeClient = SocketModeClient
        self._AsyncWebClient = AsyncWebClient
        self._client = None
        self._task: asyncio.Task | None = None

    async def start(self, handler: Handler) -> None:
        web = self._AsyncWebClient(token=self.bot_token)
        client = self._SocketModeClient(app_token=self.app_token, web_client=web)
        self._client = client

        async def on_event(_client, req):
            if req.type == "events_api":
                ev = req.payload.get("event", {})
                if ev.get("type") == "message" and not ev.get("bot_id"):
                    reply = await handler(
                        GatewayMessage(
                            channel=ev.get("channel", ""),
                            author=ev.get("user", ""),
                            text=ev.get("text", ""),
                        )
                    )
                    if reply:
                        await web.chat_postMessage(channel=ev["channel"], text=reply)
            await _client.send_socket_mode_response(req)

        client.socket_mode_request_listeners.append(on_event)
        self._task = asyncio.create_task(client.connect_async())

    async def stop(self) -> None:
        if self._client:
            await self._client.disconnect_async()
        if self._task:
            self._task.cancel()

    async def send(self, msg: GatewayMessage) -> None:
        if not self._client:
            raise GatewayError("slack gateway not started")
        await self._client.web_client.chat_postMessage(channel=msg.channel, text=msg.text)
