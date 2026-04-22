"""Skills are markdown files under %LOCALAPPDATA%\\Hermes\\skills.

Front-matter (YAML between `---` markers) is parsed for metadata.
The self-improvement hook appends observations to the file when the
agent signals a useful refinement.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from hermes.config import get_settings


@dataclass
class Skill:
    name: str
    path: Path
    body: str
    metadata: dict = field(default_factory=dict)

    def append_observation(self, note: str) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"\n\n<!-- observation -->\n{note}\n")


class SkillRegistry:
    def __init__(self, root: Path):
        self.root = root
        self.skills: dict[str, Skill] = {}

    def load(self) -> None:
        self.skills.clear()
        for md in self.root.glob("*.md"):
            text = md.read_text(encoding="utf-8")
            metadata, body = _split_frontmatter(text)
            name = metadata.get("name") or md.stem
            self.skills[name] = Skill(name=name, path=md, body=body, metadata=metadata)

    def get(self, name: str) -> Skill | None:
        return self.skills.get(name)

    def names(self) -> list[str]:
        return sorted(self.skills)


def _split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    _, _, rest = text.partition("---")
    fm, _, body = rest.partition("---")
    try:
        data = yaml.safe_load(fm) or {}
    except yaml.YAMLError:
        data = {}
    return data, body.lstrip("\n")


def load_all() -> SkillRegistry:
    r = SkillRegistry(get_settings().skills_dir())
    r.load()
    return r
