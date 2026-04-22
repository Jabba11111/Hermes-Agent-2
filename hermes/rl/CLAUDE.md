# CLAUDE.md — hermes/rl

Trajectory generation + compression + Atropos shim.

## Pieces
- `Trajectory` / `TrajectoryStep` / `TrajectoryBatch` — dataclasses, JSONL-friendly.
- `generate(prompts)` — runs the current `Agent` over each prompt in parallel; collects the full transcript.
- `compress_trajectory(path)` — zstd (preferred) or gzip fallback. Decompresses via `decompress_trajectory`.
- `AtroposEnv` — thin interface matching Atropos env contracts (`reset` + `step`). Real RL envs plug in on top.

## Rules
- Keep trajectories as JSONL on disk — every row is one full trajectory. Plays well with streaming trainers.
- Don't silently drop tool calls from trajectories — they're the most valuable signal for tool-calling model training.
