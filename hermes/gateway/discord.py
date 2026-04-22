"""Discord gateway. Requires `discord.py` (`pip install hermes-agent[discord]`)."""
from __future__ import annotations

import asyncio
import os

from hermes.gateway.base import GatewayError, GatewayMessage, Handler


class DiscordGateway:
    name = "discord"

    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.environ.get("HERMES_DISCORD_TOKEN")
        if not self.token:
            raise GatewayError("missing HERMES_DISCORD_TOKEN")
        try:
            import discord  # type: ignore
        except ModuleNotFoundError as e:
            raise GatewayError("install discord.py: pip install hermes-agent[discord]") from e
        self._discord = discord
        self._client: discord.Client | None = None
        self._task: asyncio.Task | None = None

    async def start(self, handler: Handler) -> None:
        intents = self._discord.Intents.default()
        intents.message_content = True
        client = self._discord.Client(intents=intents)
        self._client = client

        @client.event
        async def on_message(message):  # type: ignore
            if message.author == client.user:
                return
            reply = await handler(
                GatewayMessage(
                    channel=str(message.channel.id),
                    author=str(message.author),
                    text=message.content,
                )
            )
            if reply:
                await message.channel.send(reply)

        self._task = asyncio.create_task(client.start(self.token))

    async def stop(self) -> None:
        if self._client:
            await self._client.close()
        if self._task:
            self._task.cancel()
            import contextlib

            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def send(self, msg: GatewayMessage) -> None:
        if not self._client:
            raise GatewayError("discord gateway not started")
        ch = self._client.get_channel(int(msg.channel))
        if ch is None:
            ch = await self._client.fetch_channel(int(msg.channel))
        await ch.send(msg.text)
