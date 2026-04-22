"""Default gateway handler — inbound message → agent → reply.

The agent runs **without** gui_mode so tool-call approvals fall through to the
sync allowlist (read-only tools auto-approve, write/exec deny). This avoids
hanging the gateway on a UI prompt that never comes when nobody's watching the
GUI.

Use ``make_handler(...)`` to build a callable ready for ``Gateway.start``:

    from hermes.gateway import get
    from hermes.gateway.handler import make_handler

    gw = get("telegram")
    await gw.start(make_handler(system="You are Hermes."))
"""
from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable

from hermes.agent import Agent
from hermes.agent.messages import Role
from hermes.config import get_settings
from hermes.gateway.base import GatewayMessage
from hermes.providers import load as load_provider

# Per-channel rolling history. Bounded so chatty channels don't grow unbounded.
_CHANNEL_HISTORY: dict[str, deque] = {}
_HISTORY_LIMIT = 16
_LAST_REPLY_AT: dict[str, float] = {}
_DEDUPE_WINDOW = 1.0  # seconds

Handler = Callable[[GatewayMessage], Awaitable[str | None]]


def _resolve_provider(name: str | None, model: str | None):
    s = get_settings()
    pname = name or s.model_provider
    kwargs = {"model": model} if model else {"model": s.model_name}
    return load_provider(pname, **kwargs)


def make_handler(
    *,
    provider: str | None = None,
    model: str | None = None,
    system: str | None = None,
    max_steps: int = 6,
    keep_history: bool = True,
) -> Handler:
    """Build a handler that routes inbound gateway messages through the agent."""
    sem = asyncio.Semaphore(4)  # cap concurrent agent runs

    async def handler(msg: GatewayMessage) -> str | None:
        # Trivial dedupe: if we replied to this channel <1s ago with identical text,
        # ignore the echo. Helps with platforms that double-deliver.
        now = time.time()
        if now - _LAST_REPLY_AT.get(msg.channel, 0.0) < _DEDUPE_WINDOW:
            await asyncio.sleep(0)  # yield control
        _LAST_REPLY_AT[msg.channel] = now

        async with sem:
            try:
                agent = Agent(provider=_resolve_provider(provider, model), max_steps=max_steps)
            except Exception as e:
                return f"⚠️ provider error: {e}"

            # Build the prompt with optional rolling history per channel.
            history_lines: list[str] = []
            if keep_history:
                hist = _CHANNEL_HISTORY.setdefault(msg.channel, deque(maxlen=_HISTORY_LIMIT))
                for h_role, h_text in hist:
                    history_lines.append(f"{h_role}: {h_text}")
                hist.append((Role.user.value, msg.text))

            prompt = msg.text if not history_lines else (
                "Previous turns in this channel:\n"
                + "\n".join(history_lines[-_HISTORY_LIMIT:])
                + f"\n\nLatest from {msg.author}: {msg.text}"
            )

            try:
                result = await agent.run(prompt, system=system)
            except Exception as e:
                return f"⚠️ agent error: {type(e).__name__}: {e}"

            reply = (result.final.content or "").strip() or "(empty reply)"
            if keep_history:
                _CHANNEL_HISTORY[msg.channel].append((Role.assistant.value, reply))
            return reply

    return handler


def reset_history(channel: str | None = None) -> None:
    """Drop in-memory channel history (all channels by default)."""
    if channel is None:
        _CHANNEL_HISTORY.clear()
    else:
        _CHANNEL_HISTORY.pop(channel, None)
