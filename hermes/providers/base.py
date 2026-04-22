"""Provider contract + shared helpers."""
from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol

from hermes.agent.messages import Message, Role, ToolCall


class ProviderError(RuntimeError):
    pass


@dataclass
class ProviderInfo:
    name: str
    model: str
    supports_tools: bool = True
    supports_streaming: bool = True
    extra: dict[str, Any] = field(default_factory=dict)


class Provider(Protocol):
    info: ProviderInfo

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> Message: ...

    async def stream(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> AsyncIterator[str]:
        """Yield text deltas. Adapters that can't stream fall back to `complete`."""
        ...


def messages_to_openai(messages: list[Message]) -> list[dict]:
    """Canonical → OpenAI Chat Completions shape. Shared by OpenAI-compatible endpoints."""
    out: list[dict] = []
    for m in messages:
        if m.role == Role.tool:
            for tr in m.tool_results:
                out.append(
                    {
                        "role": "tool",
                        "tool_call_id": tr.call_id,
                        "content": tr.content,
                    }
                )
            continue
        msg: dict[str, Any] = {"role": m.role.value, "content": m.content or ""}
        if m.tool_calls:
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": _json_dumps(tc.arguments)},
                }
                for tc in m.tool_calls
            ]
        out.append(msg)
    return out


def openai_tool_schemas(tools: list[dict] | None) -> list[dict] | None:
    if not tools:
        return None
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t.get("input_schema", {"type": "object", "properties": {}}),
            },
        }
        for t in tools
    ]


def parse_openai_response(choice: dict) -> Message:
    msg = choice.get("message", {})
    calls = []
    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function", {})
        calls.append(
            ToolCall(
                id=tc.get("id", ""),
                name=fn.get("name", ""),
                arguments=_json_loads(fn.get("arguments", "{}")),
            )
        )
    return Message(role=Role.assistant, content=msg.get("content") or "", tool_calls=calls)


def _json_dumps(d: dict) -> str:
    import json

    return json.dumps(d)


def _json_loads(s: str) -> dict:
    import json

    if not s:
        return {}
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return {"_raw": s}
