"""Approval gate for tool calls.

Two paths:

1. **Sync** `approve(call)` — used by the headless agent loop. Honours
   `Settings.approval_mode` (`auto` / `never` / fallback read-only allowlist).

2. **Async** `ApprovalQueue` — used when a GUI/TUI is attached. The agent
   adds a request to the queue and awaits a decision; the GUI reads
   `pending` and resolves each call via `resolve(id, approve)`.
"""
from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from hermes.agent.messages import ToolCall
from hermes.config import get_settings


class ApprovalDenied(Exception):
    pass


def approve(call: ToolCall) -> bool:
    mode = get_settings().approval_mode
    if mode == "auto":
        return True
    if mode == "never":
        return False
    readonly = {"fs_read", "http_get", "clock", "web_search"}
    return call.name in readonly


@dataclass
class _PendingApproval:
    id: str
    name: str
    arguments: dict[str, Any]
    created_at: float
    event: asyncio.Event = field(repr=False)
    decision: bool = False


class ApprovalQueue:
    """Process-wide queue, async-friendly. Singleton via ``ApprovalQueue.get()``."""

    _instance: "ApprovalQueue | None" = None

    def __init__(self) -> None:
        self._pending: dict[str, _PendingApproval] = {}

    @classmethod
    def get(cls) -> "ApprovalQueue":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def request(self, call: ToolCall, timeout: float = 300.0) -> bool:
        item = _PendingApproval(
            id=str(uuid.uuid4()),
            name=call.name,
            arguments=dict(call.arguments),
            created_at=time.time(),
            event=asyncio.Event(),
        )
        self._pending[item.id] = item
        try:
            await asyncio.wait_for(item.event.wait(), timeout=timeout)
            return item.decision
        except TimeoutError:
            return False
        finally:
            self._pending.pop(item.id, None)

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "id": p.id,
                "name": p.name,
                "arguments": p.arguments,
                "created_at": p.created_at,
            }
            for p in self._pending.values()
        ]

    def resolve(self, approval_id: str, approved: bool) -> bool:
        item = self._pending.get(approval_id)
        if item is None:
            return False
        item.decision = approved
        item.event.set()
        return True

    def clear(self) -> None:
        for p in list(self._pending.values()):
            p.decision = False
            p.event.set()
        self._pending.clear()
