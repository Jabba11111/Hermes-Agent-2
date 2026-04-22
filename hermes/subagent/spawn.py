"""Subagent spawning using multiprocessing (spawn start-method — Windows-safe).

Spawned subagents communicate JSON-RPC over stdio. The parent only waits on a
result via a `multiprocessing.Queue`; it does not share interpreter state
(no fork, no threading races).
"""
from __future__ import annotations

import multiprocessing as mp
from dataclasses import dataclass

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
    process: mp.Process
    queue: mp.Queue

    def wait(self, timeout: float | None = None) -> dict:
        self.process.join(timeout)
        if self.process.is_alive():
            self.process.terminate()
            return {"error": "timeout"}
        if not self.queue.empty():
            return self.queue.get()
        return {"error": "no-result"}


def spawn(prompt: str, system: str | None = None) -> SubagentHandle:
    q: mp.Queue = _ctx.Queue()
    p = _ctx.Process(target=_worker, args=(prompt, system, q))
    p.start()
    return SubagentHandle(process=p, queue=q)
