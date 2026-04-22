"""Canonical message/tool shapes used by the agent loop and providers."""
from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Role(StrEnum):
    system = "system"
    user = "user"
    assistant = "assistant"
    tool = "tool"


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    # Free-form provider-specific payload that must round-trip verbatim — e.g.
    # Gemini's `thoughtSignature` for reasoning models, which the API rejects
    # the next turn if missing. Adapters populate this on parse and read it
    # back on serialise. Nothing in the core loop inspects the contents.
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    call_id: str
    content: str
    is_error: bool = False


class Message(BaseModel):
    role: Role
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: list[ToolResult] = Field(default_factory=list)
    name: str | None = None
