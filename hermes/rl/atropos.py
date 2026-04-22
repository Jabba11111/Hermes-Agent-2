"""Atropos-compatible RL environment shim.

Atropos (https://github.com/NousResearch/atropos) ships environments as a
library of callable classes with `reset()` / `step(action)` semantics. This
module provides a thin adapter so a Hermes Agent can be evaluated inside one.
The real runtime hooks into Atropos at training time — kept behind an import
guard so the core doesn't pull RL deps.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class AtroposStep:
    observation: str
    reward: float
    done: bool
    info: dict[str, Any]


class AtroposEnv:
    """Minimal env contract. Subclass or wrap Atropos envs."""

    def reset(self) -> str: ...
    def step(self, action: str) -> AtroposStep: ...
