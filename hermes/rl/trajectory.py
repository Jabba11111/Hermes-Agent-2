"""Trajectory datatypes + batch generator."""
from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from hermes.agent import Agent
from hermes.agent.messages import Message


@dataclass
class TrajectoryStep:
    role: str
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)


@dataclass
class Trajectory:
    prompt: str
    steps: list[TrajectoryStep]
    reward: float | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


@dataclass
class TrajectoryBatch:
    trajectories: list[Trajectory]

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for t in self.trajectories:
                f.write(t.to_json() + "\n")
        return path


def _message_to_step(m: Message) -> TrajectoryStep:
    return TrajectoryStep(
        role=m.role.value,
        content=m.content,
        tool_calls=[tc.model_dump() for tc in m.tool_calls],
        tool_results=[tr.model_dump() for tr in m.tool_results],
    )


async def generate(prompts: list[str], system: str | None = None) -> TrajectoryBatch:
    agent = Agent()

    async def one(p: str) -> Trajectory:
        res = await agent.run(p, system=system)
        return Trajectory(prompt=p, steps=[_message_to_step(m) for m in res.transcript])

    trajs = await asyncio.gather(*(one(p) for p in prompts))
    return TrajectoryBatch(trajectories=list(trajs))
