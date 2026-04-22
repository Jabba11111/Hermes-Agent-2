# CLAUDE.md — hermes/gateway

Messaging platform adapters (Telegram, Discord, Slack, …).

## Contract
```python
class Gateway(Protocol):
    name: str
    async def start(self): ...
    async def send(self, msg: GatewayMessage): ...
    async def stop(self): ...
```

`GatewayMessage = (channel, author, text)`. Keep adapters thin — business logic belongs in the agent.

## Current state
Only stub gateways ship here (`_StubGateway`). Real adapters belong in separate plugin packages and register themselves on load. Don't pull platform SDKs (python-telegram-bot, discord.py, slack-sdk) into the core — keep the dependency surface small.
