"""ReAct-style agent loop. Minimal, async, Windows-friendly."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from hermes.agent.approval import ApprovalQueue, approve
from hermes.agent.messages import Message, Role, ToolResult
from hermes.agent.provider import load_provider
from hermes.config import get_settings
from hermes.tools import registry as tool_registry

if TYPE_CHECKING:  # pragma: no cover
    from hermes.providers.base import Provider


@dataclass
class AgentResult:
    final: Message
    transcript: list[Message] = field(default_factory=list)


class Agent:
    def __init__(
        self,
        provider: Provider | None = None,
        max_steps: int = 8,
        gui_mode: bool = False,
    ):
        self.provider = provider or load_provider(get_settings().model_provider)
        self.max_steps = max_steps
        self.gui_mode = gui_mode

    async def step(self, history: list[Message]) -> Message:
        tool_schemas = tool_registry.schemas()
        return await self.provider.complete(history, tools=tool_schemas)

    async def _gate(self, call) -> bool:
        if self.gui_mode:
            return await ApprovalQueue.get().request(call)
        return approve(call)

    async def run(self, user_prompt: str, system: str | None = None) -> AgentResult:
        history: list[Message] = []
        if system:
            history.append(Message(role=Role.system, content=system))
        history.append(Message(role=Role.user, content=user_prompt))

        for _ in range(self.max_steps):
            msg = await self.step(history)
            history.append(msg)
            if not msg.tool_calls:
                return AgentResult(final=msg, transcript=history)

            results: list[ToolResult] = []
            for call in msg.tool_calls:
                if not await self._gate(call):
                    results.append(
                        ToolResult(
                            call_id=call.id,
                            content=f"denied by approval policy: {call.name}",
                            is_error=True,
                        )
                    )
                    continue
                try:
                    out = await tool_registry.invoke(call.name, call.arguments)
                    results.append(ToolResult(call_id=call.id, content=out))
                except Exception as e:
                    results.append(
                        ToolResult(
                            call_id=call.id,
                            content=f"{type(e).__name__}: {e}",
                            is_error=True,
                        )
                    )
            history.append(Message(role=Role.tool, tool_results=results))

        return AgentResult(final=history[-1], transcript=history)

    async def events(
        self, user_prompt: str, system: str | None = None
    ) -> AsyncIterator[dict]:
        """Yield event dicts: {kind, text, node?} consumable by the GUI's SSE stream."""
        history: list[Message] = []
        if system:
            history.append(Message(role=Role.system, content=system))
        history.append(Message(role=Role.user, content=user_prompt))

        info = getattr(self.provider, "info", None)
        prov_label = f"{info.name}/{info.model}" if info else "provider"
        yield {
            "kind": "thought",
            "text": f"dispatching prompt → <mark>{prov_label}</mark>",
            "node": "llm",
        }

        for step_no in range(self.max_steps):
            yield {"kind": "thought", "text": f"step {step_no + 1}", "node": "think"}
            tool_schemas = tool_registry.schemas()
            msg: Message | None = None
            try:
                # Prefer real streaming; fall back to chunked complete() for the
                # typewriter UX when an adapter doesn't override stream_complete.
                stream_fn = getattr(self.provider, "stream_complete", None)
                if stream_fn is None:
                    from hermes.providers.base import fallback_stream_complete

                    iterator = fallback_stream_complete(self.provider, history, tool_schemas)
                else:
                    iterator = stream_fn(history, tool_schemas)
                async for ev in iterator:
                    kind = ev.get("kind")
                    if kind == "delta":
                        yield {"kind": "token", "text": ev["text"], "node": "llm"}
                    elif kind == "final":
                        msg = ev["message"]
            except Exception as e:
                yield {"kind": "error", "text": f"{type(e).__name__}: {e}", "node": "llm"}
                return
            if msg is None:
                yield {"kind": "error", "text": "provider yielded no final message", "node": "llm"}
                return
            history.append(msg)

            if not msg.tool_calls:
                yield {"kind": "result", "text": "✓ final answer", "node": "obs"}
                return

            results: list[ToolResult] = []
            for call in msg.tool_calls:
                yield {
                    "kind": "tool",
                    "text": f"call <mark>{call.name}</mark>({json.dumps(call.arguments)[:120]})",
                    "node": "tool",
                }
                if self.gui_mode:
                    yield {
                        "kind": "approve",
                        "text": f"awaiting approval for <mark>{call.name}</mark>",
                        "node": "tool",
                    }
                approved = await self._gate(call)
                if not approved:
                    yield {
                        "kind": "error",
                        "text": f"✗ denied: {call.name}",
                        "node": "tool",
                    }
                    results.append(
                        ToolResult(call_id=call.id, content="denied", is_error=True)
                    )
                    continue
                try:
                    out = await tool_registry.invoke(call.name, call.arguments)
                    results.append(ToolResult(call_id=call.id, content=out))
                    yield {
                        "kind": "result",
                        "text": f"✓ {call.name} · {out[:160]}",
                        "node": "obs",
                    }
                except Exception as e:
                    err = f"{type(e).__name__}: {e}"
                    results.append(ToolResult(call_id=call.id, content=err, is_error=True))
                    yield {"kind": "error", "text": f"✗ {err}", "node": "tool"}
            history.append(Message(role=Role.tool, tool_results=results))
            yield {"kind": "thought", "text": "looping…", "node": "loop"}

        yield {"kind": "result", "text": "max_steps reached", "node": "obs"}


async def run(prompt: str, system: str | None = None) -> AgentResult:
    return await Agent().run(prompt, system=system)
