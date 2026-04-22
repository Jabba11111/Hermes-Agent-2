"""Anthropic Claude via Messages API."""
from __future__ import annotations

import os
from collections.abc import AsyncIterator
from typing import Any

import httpx

from hermes.agent.messages import Message, Role, ToolCall
from hermes.providers.base import ProviderError, ProviderInfo


class AnthropicProvider:
    api_base = "https://api.anthropic.com/v1"
    api_version = "2023-06-01"

    def __init__(
        self,
        model: str = "claude-opus-4-7",
        api_key: str | None = None,
        max_tokens: int = 4096,
    ) -> None:
        self.api_key = api_key or os.environ.get("HERMES_ANTHROPIC_API_KEY") or os.environ.get(
            "ANTHROPIC_API_KEY"
        )
        if not self.api_key:
            raise ProviderError("missing ANTHROPIC_API_KEY / HERMES_ANTHROPIC_API_KEY")
        self.model = model
        self.max_tokens = max_tokens
        self.info = ProviderInfo(name="anthropic", model=model)

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
            "content-type": "application/json",
        }

    def _build_payload(
        self, messages: list[Message], tools: list[dict] | None, stream: bool
    ) -> dict[str, Any]:
        system = "\n\n".join(m.content for m in messages if m.role == Role.system) or None
        conv: list[dict] = []
        for m in messages:
            if m.role == Role.system:
                continue
            if m.role == Role.tool:
                conv.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": tr.call_id,
                                "content": tr.content,
                                "is_error": tr.is_error,
                            }
                            for tr in m.tool_results
                        ],
                    }
                )
                continue
            content: list[dict] = []
            if m.content:
                content.append({"type": "text", "text": m.content})
            for tc in m.tool_calls:
                content.append(
                    {"type": "tool_use", "id": tc.id, "name": tc.name, "input": tc.arguments}
                )
            conv.append({"role": m.role.value, "content": content})

        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": conv,
            "stream": stream,
        }
        if system:
            payload["system"] = system
        if tools:
            payload["tools"] = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": t.get("input_schema", {"type": "object"}),
                }
                for t in tools
            ]
        return payload

    async def complete(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> Message:
        payload = self._build_payload(messages, tools, stream=False)
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(
                f"{self.api_base}/messages", json=payload, headers=self._headers()
            )
            r.raise_for_status()
            data = r.json()
        text = ""
        calls: list[ToolCall] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text += block.get("text", "")
            elif block.get("type") == "tool_use":
                calls.append(
                    ToolCall(
                        id=block.get("id", ""),
                        name=block.get("name", ""),
                        arguments=block.get("input", {}),
                    )
                )
        return Message(role=Role.assistant, content=text, tool_calls=calls)

    async def stream(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> AsyncIterator[str]:
        payload = self._build_payload(messages, tools, stream=True)
        async with httpx.AsyncClient(timeout=None) as client, client.stream(
            "POST", f"{self.api_base}/messages", json=payload, headers=self._headers()
        ) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                import json

                try:
                    evt = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if evt.get("type") == "content_block_delta":
                    delta = evt.get("delta", {})
                    if delta.get("type") == "text_delta":
                        yield delta.get("text", "")
