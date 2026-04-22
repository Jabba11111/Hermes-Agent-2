# CLAUDE.md — hermes/subagent

Subagent spawning via `multiprocessing` with the **spawn** start-method (Windows-safe).

## Why spawn
Windows has no `fork()`. Using `get_context("spawn")` ensures parity with macOS and predictable behaviour: each subagent is a clean interpreter with its own imports.

## Rules
- The worker function must be **importable at module level** — lambdas and closures can't be pickled. `_worker` lives at module scope on purpose.
- Subagents run a fresh `Agent()`. They do **not** inherit the parent's in-memory state; they read config from env vars + `%LOCALAPPDATA%\Hermes`.
- Always `handle.wait(timeout=...)` — unbounded waits on a dead child hang forever on Windows.
