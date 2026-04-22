"""Periodic nudger: walks the current transcript and emits system-level
suggestions ("you've observed X three times — consider saving as a skill").
"""
from __future__ import annotations

from dataclasses import dataclass

from hermes.agent.messages import Message, Role


@dataclass
class Nudge:
    reason: str
    suggestion: str


class Nudger:
    def __init__(self, every_n_turns: int = 6) -> None:
        self.every = every_n_turns

    def evaluate(self, transcript: list[Message]) -> list[Nudge]:
        user_turns = [m for m in transcript if m.role == Role.user]
        nudges: list[Nudge] = []
        if len(user_turns) and len(user_turns) % self.every == 0:
            nudges.append(
                Nudge(
                    reason="turn_cadence",
                    suggestion=(
                        "Consider summarising this session with the summarizer "
                        "and promoting repeated patterns into a skill."
                    ),
                )
            )
        return nudges
