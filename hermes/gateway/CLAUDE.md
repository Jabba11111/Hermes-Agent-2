# CLAUDE.md — hermes/gateway

Messaging platform adapters (Telegram, Discord, Slack, WhatsApp, Signal) plus a default handler that routes inbound messages through the agent.

## Contract
```python
class Gateway(Protocol):
    name: str
    async def start(self, handler: Handler): ...
    async def send(self, msg: GatewayMessage): ...
    async def stop(self): ...
```
`GatewayMessage = (channel, author, text)`. The handler is `async (msg) -> str | None`; returning `None` skips the reply.

## Default handler (`handler.py`)
- `make_handler(*, provider=None, model=None, system=None, max_steps=6, keep_history=True)` → returns a callable ready for `Gateway.start`.
- Each call resolves the configured provider (or override) and runs `Agent.run(prompt, system=...)` **without** `gui_mode` so tool-call gates fall through to the sync read-only allowlist (no UI to prompt).
- Per-channel history is kept in a `_CHANNEL_HISTORY` deque (max 16 turns each). Earlier turns are inlined into the prompt so the model has context across messages.
- `asyncio.Semaphore(4)` caps concurrent agent runs so a chatty channel can't fan-out unboundedly.
- Returns `⚠️ provider error: …` / `⚠️ agent error: …` strings on failure so the platform sees something instead of silence.
- `reset_history(channel=None)` to drop in-memory state; useful for `/clear` slash commands.

## Wiring from the GUI
`POST /api/gateways/{name}/start` builds the handler via `make_handler()` and calls `gw.start(handler)`. The legacy stub gateways that take no handler arg still work via the `TypeError` fallback.

## Rules
- Adapters stay thin — no business logic. Anything decision-y belongs in the handler or the agent.
- Don't pull platform SDKs into the core. They live behind optional extras (`[discord]`, `[slack]`).
- Never log message bodies in the handler — privacy and PII concern. Log `channel/author` only.
- Real adapters (Telegram polling, Discord client, Signal) start background tasks; remember to `await gw.stop()` to cancel them.
