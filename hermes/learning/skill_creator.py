"""Promote transcript patterns into markdown skills."""
from __future__ import annotations

import re
from pathlib import Path

from hermes.agent.messages import Message, Role
from hermes.config import get_settings


class SkillCreator:
    def propose_name(self, transcript: list[Message]) -> str:
        first = next((m.content for m in transcript if m.role == Role.user and m.content), "skill")
        slug = re.sub(r"[^a-z0-9]+", "-", first.lower()).strip("-")[:48] or "skill"
        return slug

    def create(self, transcript: list[Message], summary: str, name: str | None = None) -> Path:
        skills_dir = get_settings().skills_dir()
        slug = name or self.propose_name(transcript)
        path = skills_dir / f"{slug}.md"
        body = (
            "---\n"
            f"name: {slug}\n"
            "source: auto-generated\n"
            "---\n"
            "# Summary\n"
            f"{summary}\n\n"
            "# Triggers\n"
            "- When a user message matches this pattern, reuse this skill.\n\n"
            "# Notes\n"
            "Agent may append observations over time via Skill.append_observation.\n"
        )
        path.write_text(body, encoding="utf-8")
        return path
