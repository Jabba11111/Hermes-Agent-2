"""Provider contract + shared helpers."""
from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol

from hermes.agent.messages import Message, Role, ToolCall


class ProviderError(RuntimeError):
    pass


async def raise_api_error(response, provider: str) -> None:
    """Turn an httpx Response into an informative ProviderError.

    Async so this helper also works inside ``client.stream(...)`` blocks, where
    the response body hasn't been buffered yet and plain ``.text`` access raises
    httpx.ResponseNotRead. We ``await response.aread()`` first; for already-read
    responses (the non-streaming ``complete()`` path) that's a no-op.

    Stock ``response.raise_for_status()`` only gives ``'400 bad request' for url 'X'``;
    the user never sees what the upstream API actually said. This helper captures
    the response body (JSON error struct or plain text), strips it to <800 chars,
    and raises a single readable ProviderError — including the provider name and
    the HTTP status, so a GUI toast or log entry points straight at the fix.
    """
    if response.is_success:
        return
    # Make .text / .json() safe regardless of streaming state.
    import contextlib
    with contextlib.suppress(Exception):  # pragma: no cover - already read / closed
        await response.aread()
    body = response.text or ""
    snippet = body.strip()
    try:
        data = response.json()
        if isinstance(data, dict):
            err = data.get("error") or data.get("message") or data
            if isinstance(err, dict):
                snippet = (
                    err.get("message") or err.get("error") or err.get("detail") or str(err)
                )
            elif isinstance(err, str):
                snippet = err
    except Exception:  # pragma: no cover - body isn't JSON
        pass
    if len(snippet) > 800:
        snippet = snippet[:800] + "…"
    raise ProviderError(
        f"{provider} API {response.status_code}: {snippet}"
    )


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

    async def stream_complete(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> AsyncIterator[dict]:
        """Streamed turn that yields ``{"kind": "delta", "text": str}`` events while the
        model is still emitting tokens, and a final ``{"kind": "final", "message": Message}``
        event with the complete assistant message (including any tool calls).

        Default fallback: call ``complete()``, then chunk the resulting text for a
        typewriter-style UX. Adapters that can stream tool-calls cleanly should override.
        """
        ...


async def fallback_stream_complete(
    provider: Provider,
    messages: list[Message],
    tools: list[dict] | None,
    *,
    chunk_size: int = 6,
    chunk_delay: float = 0.01,
) -> AsyncIterator[dict]:
    """Default `stream_complete` for adapters that don't override it."""
    import asyncio

    msg = await provider.complete(messages, tools)
    text = msg.content or ""
    for i in range(0, len(text), chunk_size):
        yield {"kind": "delta", "text": text[i : i + chunk_size]}
        if chunk_delay:
            await asyncio.sleep(chunk_delay)
    yield {"kind": "final", "message": msg}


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
