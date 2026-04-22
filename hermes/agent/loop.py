"""ReAct-style agent loop. Minimal, synchronous-ish, windows-friendly asyncio."""
from __future__ import annotations

from dataclasses import dataclass, field

from hermes.agent.approval import ApprovalDenied, approve
from hermes.agent.messages import Message, Role, ToolResult
from hermes.agent.provider import Provider, load_provider
from hermes.config import get_settings
from hermes.tools import registry as tool_registry


@dataclass
class AgentResult:
    final: Message
    transcript: list[Message] = field(default_factory=list)


class Agent:
    def __init__(self, provider: Provider | None = None, max_steps: int = 8):
        self.provider = provider or load_provider(get_settings().model_provider)
        self.max_steps = max_steps

    async def step(self, history: list[Message]) -> Message:
        tool_schemas = tool_registry.schemas()
        return await self.provider.complete(history, tools=tool_schemas)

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
                if not approve(call):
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
                except ApprovalDenied as e:
                    results.append(
                        ToolResult(call_id=call.id, content=str(e), is_error=True)
                    )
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


async def run(prompt: str, system: str | None = None) -> AgentResult:
    return await Agent().run(prompt, system=system)
