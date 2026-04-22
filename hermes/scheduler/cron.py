"""Tiny asyncio-based cron. Each job has an interval (seconds) or a simple
HH:MM daily spec. Good enough for "run the daily report at 07:00" without a
background-service dep. For heavy schedules, install APScheduler and wire it
via a plugin.
"""
from __future__ import annotations

import asyncio
import datetime as dt
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass
class Job:
    name: str
    fn: Callable[[], Awaitable[None]]
    interval_sec: int | None = None
    daily_at: str | None = None  # "HH:MM" 24h


class CronScheduler:
    def __init__(self) -> None:
        self._jobs: list[Job] = []
        self._tasks: list[asyncio.Task] = []
        self._stop = asyncio.Event()

    def add(self, job: Job) -> None:
        self._jobs.append(job)

    async def start(self) -> None:
        self._stop.clear()
        for j in self._jobs:
            self._tasks.append(asyncio.create_task(self._run_job(j)))

    async def stop(self) -> None:
        self._stop.set()
        for t in self._tasks:
            t.cancel()
        self._tasks.clear()

    async def _run_job(self, job: Job) -> None:
        while not self._stop.is_set():
            delay = self._next_delay(job)
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=delay)
                return
            except TimeoutError:
                pass
            try:
                await job.fn()
            except Exception as e:
                print(f"[cron] {job.name} failed: {e!r}")

    def _next_delay(self, job: Job) -> float:
        if job.interval_sec:
            return float(job.interval_sec)
        if job.daily_at:
            hh, mm = map(int, job.daily_at.split(":"))
            now = dt.datetime.now()
            target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if target <= now:
                target += dt.timedelta(days=1)
            return (target - now).total_seconds()
        return 3600.0
