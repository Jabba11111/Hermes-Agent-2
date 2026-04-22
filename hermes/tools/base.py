"""Tool interface + decorator."""
from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

ToolFn = Callable[..., Awaitable[str] | str]


@dataclass
class Tool:
    name: str
    description: str
    fn: ToolFn
    schema: dict[str, Any]

    async def invoke(self, arguments: dict[str, Any]) -> str:
        result = self.fn(**arguments)
        if inspect.isawaitable(result):
            result = await result
        return str(result)


def tool(name: str, description: str, schema: dict[str, Any] | None = None):
    """Decorator: register a function in the global tool registry on import."""
    from hermes.tools import registry  # local import to avoid cycles

    def decorator(fn: ToolFn) -> ToolFn:
        registry.register(
            Tool(
                name=name,
                description=description,
                fn=fn,
                schema=schema or {"type": "object", "properties": {}},
            )
        )
        return fn

    return decorator
