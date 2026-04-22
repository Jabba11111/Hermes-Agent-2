"""Shared implementation for OpenAI-compatible endpoints (OpenAI, OpenRouter,
NVIDIA NIM, Xiaomi MiMo, z.ai, Kimi/Moonshot, MiniMax, self-hosted vLLM, …).
Subclasses just set `base_url`, `api_key_env`, and `default_model`.
"""
from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator

import httpx

from hermes.agent.messages import Message, Role
from hermes.providers.base import (
    ProviderError,
    ProviderInfo,
    messages_to_openai,
    openai_tool_schemas,
    parse_openai_response,
)


class OpenAICompatible:
    base_url: str = "https://api.openai.com/v1"
    api_key_env: str = "OPENAI_API_KEY"
    default_model: str = "gpt-4o"
    provider_name: str = "openai"
    default_headers: dict[str, str] = {}

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.model = model or self.default_model
        self.base_url = (base_url or self.base_url).rstrip("/")
        self.api_key = api_key or os.environ.get(f"HERMES_{self.api_key_env}") or os.environ.get(
            self.api_key_env
        )
        if not self.api_key and self.api_key_env:
            raise ProviderError(f"missing {self.api_key_env}")
        self.info = ProviderInfo(name=self.provider_name, model=self.model)

    def _headers(self) -> dict[str, str]:
        h = {
            "Authorization": f"Bearer {self.api_key}" if self.api_key else "",
            "Content-Type": "application/json",
        }
        h.update(self.default_headers)
        return {k: v for k, v in h.items() if v}

    def _payload(
        self, messages: list[Message], tools: list[dict] | None, stream: bool
    ) -> dict:
        p: dict = {
            "model": self.model,
            "messages": messages_to_openai(messages),
            "stream": stream,
        }
        schemas = openai_tool_schemas(tools)
        if schemas:
            p["tools"] = schemas
        return p

    async def complete(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> Message:
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(
                f"{self.base_url}/chat/completions",
                json=self._payload(messages, tools, stream=False),
                headers=self._headers(),
            )
            r.raise_for_status()
            data = r.json()
        choices = data.get("choices") or []
        if not choices:
            return Message(role=Role.assistant, content="")
        return parse_openai_response(choices[0])

    async def stream(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> AsyncIterator[str]:
        async with httpx.AsyncClient(timeout=None) as client, client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            json=self._payload(messages, tools, stream=True),
            headers=self._headers(),
        ) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    evt = json.loads(data)
                except json.JSONDecodeError:
                    continue
                for ch in evt.get("choices", []):
                    delta = ch.get("delta", {}).get("content")
                    if delta:
                        yield delta
