# CLAUDE.md — hermes/learning

Self-improvement loop. Four small pieces, wired together elsewhere.

## Pieces
- `Nudger.evaluate(transcript)` — emits `Nudge`s at intervals. Pure function.
- `Summarizer.summarise(transcript)` — async; uses the configured provider with a heuristic fallback when no key is present.
- `SkillCreator.create(transcript, summary)` — writes a markdown skill under `skills_dir()`.
- `Profiler` — thin wrapper around the `profile` table in `hermes/memory/store.py`. Honcho's dialectic model can replace this without touching callers.

## Rules
- Summarizer **must** tolerate offline / no-key state — never crash the agent loop for a summary.
- SkillCreator slugs aggressively (48-char cap) to keep filenames safe on NTFS.
- Profiler truncates to 4 KiB per category; larger data belongs in FTS5.
