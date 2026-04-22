"""Honcho-style dialectic user profiler stub.

Stores simple observations in the SQLite `profile` table keyed by category.
A real Honcho integration plugs in by replacing `record`/`query`.
"""
from __future__ import annotations

from hermes.memory import open_store


class Profiler:
    def record(self, category: str, observation: str) -> None:
        with open_store() as s:
            existing = s.get_profile(category) or ""
            merged = (existing + "\n" + observation).strip()
            s.set_profile(category, merged[-4096:])

    def query(self, category: str) -> str | None:
        with open_store() as s:
            return s.get_profile(category)
