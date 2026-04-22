"""Subagent spawning using multiprocessing (spawn start-method — Windows-safe).

The spawn helper records parent/child relationships in a process-local registry
so the GUI can render a real tree. Each spawn returns a `SubagentHandle` with a
stable `id`; pass that id as `parent_id` on a follow-up spawn to nest deeper.
"""
from __future__ import annotations

import multiprocessing as mp
import time
import uuid
from dataclasses import dataclass, field

_ctx = mp.get_context("spawn")


def _worker(prompt: str, system: str | None, q: mp.Queue) -> None:
    import asyncio

    from hermes.agent import Agent

    async def _run():
        return await Agent().run(prompt, system=system)

    result = asyncio.run(_run())
    q.put({"content": result.final.content, "turns": len(result.transcript)})


@dataclass
class SubagentHandle:
    id: str
    parent_id: str | None
    name: str
    task: str
    depth: int
    started_at: float
    process: mp.Process
    queue: mp.Queue
    children: list[str] = field(default_factory=list)

    @property
    def running(self) -> bool:
        return self.process.is_alive()

    def wait(self, timeout: float | None = None) -> dict:
        self.process.join(timeout)
        if self.process.is_alive():
            self.process.terminate()
            return {"error": "timeout"}
        if not self.queue.empty():
            return self.queue.get()
        return {"error": "no-result"}


# Process-local registry. The GUI's _state mirrors a serialised view of this.
_REGISTRY: dict[str, SubagentHandle] = {}


def registry() -> dict[str, SubagentHandle]:
    return _REGISTRY


def spawn(
    prompt: str,
    system: str | None = None,
    *,
    name: str | None = None,
    parent_id: str | None = None,
) -> SubagentHandle:
    parent = _REGISTRY.get(parent_id) if parent_id else None
    depth = (parent.depth + 1) if parent else 0

    q: mp.Queue = _ctx.Queue()
    p = _ctx.Process(target=_worker, args=(prompt, system, q))
    handle = SubagentHandle(
        id=str(uuid.uuid4()),
        parent_id=parent.id if parent else None,
        name=name or f"sub-{len(_REGISTRY) + 1}",
        task=prompt[:120],
        depth=depth,
        started_at=time.time(),
        process=p,
        queue=q,
    )
    _REGISTRY[handle.id] = handle
    if parent is not None:
        parent.children.append(handle.id)
    p.start()
    return handle


def serialised() -> list[dict]:
    """Flat depth-ordered list suitable for the tree view."""
    out: list[dict] = []

    def walk(node: SubagentHandle) -> None:
        result = None
        if not node.running and not node.queue.empty():
            try:
                result = node.queue.get_nowait()
            except Exception:  # pragma: no cover
                result = None
        out.append({
            "id": node.id,
            "parent_id": node.parent_id,
            "name": node.name,
            "task": node.task,
            "depth": node.depth,
            "started_at": node.started_at,
            "running": node.running,
            "done": (not node.running),
            "result": result,
            "root": node.parent_id is None,
        })
        for cid in node.children:
            child = _REGISTRY.get(cid)
            if child is not None:
                walk(child)

    for h in _REGISTRY.values():
        if h.parent_id is None:
            walk(h)
    return out


def clear_finished() -> int:
    """Drop completed subagents from the registry. Returns count removed."""
    removed = 0
    for hid in list(_REGISTRY):
        h = _REGISTRY[hid]
        if not h.running:
            # also remove from parent.children
            if h.parent_id and h.parent_id in _REGISTRY:
                parent = _REGISTRY[h.parent_id]
                parent.children = [c for c in parent.children if c != hid]
            del _REGISTRY[hid]
            removed += 1
    return removed
