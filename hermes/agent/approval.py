"""Approval gate for tool calls. Ask / auto / never, per settings."""
from __future__ import annotations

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
    # ask-mode is interactive; the CLI overrides this hook with a rich prompt.
    # Default safe behaviour when no UI is attached: allow read-only, deny writes.
    readonly = {"fs_read", "http_get", "clock", "web_search"}
    return call.name in readonly
