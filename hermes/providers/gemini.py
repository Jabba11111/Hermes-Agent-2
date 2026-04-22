"""Google Gemini via the v1beta `generateContent` REST endpoint.

Full tool-calling support through `functionDeclarations`. Streaming uses the
`streamGenerateContent` endpoint with SSE.
"""
from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from typing import Any

import httpx

from hermes.agent.messages import Message, Role, ToolCall
from hermes.providers.base import ProviderError, ProviderInfo, raise_api_error


class GeminiProvider:
    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(
        self, model: str = "gemini-2.0-flash", api_key: str | None = None
    ) -> None:
        self.api_key = api_key or os.environ.get("HERMES_GEMINI_API_KEY") or os.environ.get(
            "GEMINI_API_KEY"
        )
        if not self.api_key:
            raise ProviderError("missing GEMINI_API_KEY / HERMES_GEMINI_API_KEY")
        self.model = model
        self.info = ProviderInfo(name="gemini", model=model)

    def _url(self, method: str) -> str:
        return f"{self.base_url}/models/{self.model}:{method}?key={self.api_key}"

    def _contents(self, messages: list[Message]) -> tuple[str | None, list[dict]]:
        system_texts = [m.content for m in messages if m.role == Role.system and m.content]
        sys_instruction = "\n\n".join(system_texts) or None

        # Build a call_id → tool_name map from earlier assistant messages so we can
        # fill functionResponse.name correctly. Gemini rejects the turn otherwise —
        # it demands the tool name there, not our internal call identifier.
        call_id_to_name: dict[str, str] = {}
        for m in messages:
            if m.role == Role.assistant:
                for tc in m.tool_calls:
                    if tc.id and tc.name:
                        call_id_to_name[tc.id] = tc.name

        contents: list[dict] = []
        for m in messages:
            if m.role == Role.system:
                continue
            if m.role == Role.tool:
                for tr in m.tool_results:
                    tool_name = call_id_to_name.get(tr.call_id, tr.call_id)
                    contents.append(
                        {
                            "role": "user",
                            "parts": [
                                {
                                    "functionResponse": {
                                        "name": tool_name,
                                        "response": {"content": tr.content},
                                    }
                                }
                            ],
                        }
                    )
                continue
            role = "model" if m.role == Role.assistant else "user"
            parts: list[dict] = []
            if m.content:
                parts.append({"text": m.content})
            for tc in m.tool_calls:
                part: dict[str, Any] = {
                    "functionCall": {"name": tc.name, "args": tc.arguments}
                }
                # Gemini reasoning models require the thoughtSignature from the
                # original response to be echoed back, otherwise the next turn
                # rejects with "Function call is missing a thought_signature".
                sig = tc.metadata.get("thought_signature") if tc.metadata else None
                if sig:
                    part["thoughtSignature"] = sig
                parts.append(part)
            contents.append({"role": role, "parts": parts or [{"text": ""}]})
        return sys_instruction, contents

    def _payload(self, messages: list[Message], tools: list[dict] | None) -> dict[str, Any]:
        sys_instruction, contents = self._contents(messages)
        payload: dict[str, Any] = {"contents": contents}
        if sys_instruction:
            payload["systemInstruction"] = {"parts": [{"text": sys_instruction}]}
        if tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": t["name"],
                            "description": t["description"],
                            "parameters": t.get(
                                "input_schema", {"type": "object", "properties": {}}
                            ),
                        }
                        for t in tools
                    ]
                }
            ]
        return payload

    async def complete(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> Message:
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(self._url("generateContent"), json=self._payload(messages, tools))
            await raise_api_error(r, "gemini")
            data = r.json()
        return _parse_gemini(data)

    async def stream(
        self, messages: list[Message], tools: list[dict] | None = None
    ) -> AsyncIterator[str]:
        async with httpx.AsyncClient(timeout=None) as client, client.stream(
            "POST",
            self._url("streamGenerateContent") + "&alt=sse",
            json=self._payload(messages, tools),
        ) as r:
            await raise_api_error(r, "gemini")
            async for line in r.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload:
                    continue
                try:
                    evt = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                for cand in evt.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        if "text" in part:
                            yield part["text"]

    async def stream_complete(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
    ) -> AsyncIterator[dict]:
        """Streamed turn for Gemini. Accumulates text + functionCalls across SSE chunks."""
        accumulated_text = ""
        calls: list[ToolCall] = []

        async with httpx.AsyncClient(timeout=None) as client, client.stream(
            "POST",
            self._url("streamGenerateContent") + "&alt=sse",
            json=self._payload(messages, tools),
        ) as r:
            await raise_api_error(r, "gemini")
            async for line in r.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload:
                    continue
                try:
                    evt = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                for cand in evt.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        if "text" in part:
                            accumulated_text += part["text"]
                            yield {"kind": "delta", "text": part["text"]}
                        elif "functionCall" in part:
                            fc = part["functionCall"]
                            meta: dict[str, Any] = {}
                            if part.get("thoughtSignature"):
                                meta["thought_signature"] = part["thoughtSignature"]
                            calls.append(
                                ToolCall(
                                    id=f"gem-{len(calls)}",
                                    name=fc.get("name", ""),
                                    arguments=fc.get("args", {}),
                                    metadata=meta,
                                )
                            )

        yield {
            "kind": "final",
            "message": Message(role=Role.assistant, content=accumulated_text, tool_calls=calls),
        }


def _parse_gemini(data: dict) -> Message:
    candidates = data.get("candidates", [])
    if not candidates:
        return Message(role=Role.assistant, content="")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = ""
    calls: list[ToolCall] = []
    for p in parts:
        if "text" in p:
            text += p["text"]
        elif "functionCall" in p:
            fc = p["functionCall"]
            meta: dict[str, Any] = {}
            # thoughtSignature lives on the Part (sibling of functionCall), not inside it
            if p.get("thoughtSignature"):
                meta["thought_signature"] = p["thoughtSignature"]
            calls.append(
                ToolCall(
                    id=f"gem-{len(calls)}",
                    name=fc.get("name", ""),
                    arguments=fc.get("args", {}),
                    metadata=meta,
                )
            )
    return Message(role=Role.assistant, content=text, tool_calls=calls)
