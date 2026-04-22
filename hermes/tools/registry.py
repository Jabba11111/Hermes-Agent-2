"""Global in-process tool registry."""
from __future__ import annotations

from typing import Any

from hermes.tools.base import Tool

_tools: dict[str, Tool] = {}


def register(t: Tool) -> None:
    _tools[t.name] = t


def get(name: str) -> Tool:
    if name not in _tools:
        raise KeyError(f"unknown tool: {name}")
    return _tools[name]


def names() -> list[str]:
    return sorted(_tools)


def schemas() -> list[dict[str, Any]]:
    return [
        {"name": t.name, "description": t.description, "input_schema": t.schema}
        for t in _tools.values()
    ]


async def invoke(name: str, arguments: dict[str, Any]) -> str:
    return await get(name).invoke(arguments)
