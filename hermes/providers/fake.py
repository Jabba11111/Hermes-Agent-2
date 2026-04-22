"""Offline echo provider for tests."""
from __future__ import annotations

from collections.abc import AsyncIterator

from hermes.agent.messages import Message, Role, ToolCall
from hermes.providers.base import ProviderInfo


class FakeProvider:
    def __init__(self, model: str = "fake-1") -> None:
        self.info = ProviderInfo(name="fake", model=model, supports_streaming=True)

    async def complete(self, messages: list[Message], tools: list[dict] | None = None) -> Message:
        last = next((m for m in reversed(messages) if m.role == Role.user), None)
        text = last.content if last else ""
        if text.strip().lower().startswith("call:"):
            _, _, rest = text.partition(":")
            name, _, arg = rest.strip().partition(" ")
            return Message(
                role=Role.assistant,
                content="",
                tool_calls=[ToolCall(id="t1", name=name, arguments={"input": arg})],
            )
        return Message(role=Role.assistant, content=f"[fake] you said: {text}")

    async def stream(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> AsyncIterator[str]:
        msg = await self.complete(messages, tools)
        for word in (msg.content or "").split():
            yield word + " "

    async def stream_complete(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> AsyncIterator[dict]:
        msg = await self.complete(messages, tools)
        for word in (msg.content or "").split():
            yield {"kind": "delta", "text": word + " "}
        yield {"kind": "final", "message": msg}
