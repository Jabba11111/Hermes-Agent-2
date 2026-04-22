# CLAUDE.md — hermes/skills

Markdown-based skills. One file = one skill.

## File format
```md
---
name: my-skill
triggers: [when to invoke]
---
Body: free-form instructions the agent reads when the skill is loaded.
```

- Front-matter is YAML between `---` fences; parsed into `skill.metadata`.
- Missing front-matter is fine; `name` defaults to the filename stem.
- Files live under `%LOCALAPPDATA%\Hermes\skills` (via `Settings.skills_dir()`).

## Self-improvement hook
`Skill.append_observation(note)` appends an HTML-commented observation to the skill file. Use this when the agent records a lesson learned. Do **not** rewrite the whole skill mid-session — append only.

## Loading
`hermes.skills.load_all()` returns a fresh `SkillRegistry`. Loading is cheap (glob + file read); call per-session, not per-turn.
