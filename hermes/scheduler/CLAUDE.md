# CLAUDE.md — hermes/scheduler

Tiny asyncio cron.

## API
- `Job(name, fn, interval_sec=None, daily_at="HH:MM")`
- `CronScheduler.add(job)` → `await scheduler.start()` / `await scheduler.stop()`

## Rules
- No background services / Windows Task Scheduler hooks — lives in the agent process.
- For heavy scheduling needs (cron strings, persistent jobstore), install APScheduler and register a plugin that replaces this scheduler. Core stays dep-free.
- Exceptions inside a job are logged, not raised — one failing job must not stop others.
