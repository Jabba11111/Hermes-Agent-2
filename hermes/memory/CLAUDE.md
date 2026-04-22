# CLAUDE.md — hermes/memory

SQLite (+ FTS5) session transcript and profile store.

## Schema (see `store.py::SCHEMA`)
- `sessions(id, started_at, title)`
- `messages(id, session_id, ts, role, content, tool_calls)` — `tool_calls` is JSON
- `messages_fts` — FTS5 virtual table, synced via `AFTER INSERT` trigger
- `profile(key, value, updated_at)` — key/value bag (Honcho-style user model stub)

## Usage
```python
from hermes.memory import open_store
with open_store() as s:
    sid = s.start_session("chat")
    s.append(sid, "user", "hello")
    hits = s.search("hello")   # FTS5, ranked by bm25
```

## Windows notes
- WAL journal mode is set — SQLite on Windows handles this fine as long as the file is on a local NTFS drive (not a network share).
- DB path = `Settings.db_path()` = `%LOCALAPPDATA%\Hermes\hermes.sqlite`.
- Single `sqlite3.Connection` per `MemoryStore`; not thread-safe. Don't share across asyncio tasks without a lock.
