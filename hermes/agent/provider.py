"""LLM provider abstraction. Only a fake provider ships in-tree; real ones live behind API keys."""
from __future__ import annotations

from typing import Protocol

from hermes.agent.messages import Message, Role, ToolCall


class Provider(Protocol):
    name: str

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> Message: ...


class FakeProvider:
    """Echo-style provider used for tests and offline smoke runs."""

    name = "fake"

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> Message:
        last_user = next(
            (m for m in reversed(messages) if m.role == Role.user),
            None,
        )
        text = last_user.content if last_user else ""
        if text.strip().lower().startswith("call:"):
            # Toy trigger so tests can exercise the tool pathway.
            _, _, rest = text.partition(":")
            name, _, arg = rest.strip().partition(" ")
            return Message(
                role=Role.assistant,
                content="",
                tool_calls=[ToolCall(id="t1", name=name, arguments={"input": arg})],
            )
        return Message(role=Role.assistant, content=f"[fake] you said: {text}")


def load_provider(name: str) -> Provider:
    if name == "fake":
        return FakeProvider()
    # Anthropic / OpenAI / OpenRouter adapters are intentionally omitted in this MVP.
    # They plug in here once API keys are wired; same async `complete` contract.
    raise NotImplementedError(
        f"Provider '{name}' is not wired in this build. Use HERMES_MODEL_PROVIDER=fake."
    )
