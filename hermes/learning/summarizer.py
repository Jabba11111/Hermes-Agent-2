"""LLM-backed session summariser. Runs against the configured provider; falls
back to a heuristic concatenation when no provider is available.
"""
from __future__ import annotations

from hermes.agent.messages import Message, Role
from hermes.providers import load
from hermes.providers.base import ProviderError


class Summarizer:
    def __init__(self, provider_name: str = "fake", model: str | None = None) -> None:
        try:
            self._provider = load(provider_name, **({"model": model} if model else {}))
        except ProviderError:
            self._provider = load("fake")

    async def summarise(self, transcript: list[Message]) -> str:
        prompt = (
            "Summarise the following conversation in 5 bullets, focusing on "
            "user intent, decisions, and open questions.\n\n"
        )
        for m in transcript:
            if m.role in (Role.user, Role.assistant):
                prompt += f"{m.role.value.upper()}: {m.content}\n"
        reply = await self._provider.complete(
            [Message(role=Role.user, content=prompt)], tools=None
        )
        return reply.content or _heuristic_summary(transcript)


def _heuristic_summary(transcript: list[Message]) -> str:
    users = [m.content for m in transcript if m.role == Role.user and m.content]
    if not users:
        return "(empty session)"
    return "- " + "\n- ".join(users[-5:])
