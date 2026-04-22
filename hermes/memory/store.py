"""SQLite + FTS5 memory store. Cross-session transcript + profile."""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from hermes.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    started_at REAL NOT NULL,
    title TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    ts REAL NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    tool_calls TEXT
);
CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
    content, role, content='messages', content_rowid='id'
);
CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO messages_fts(rowid, content, role) VALUES (new.id, new.content, new.role);
END;
CREATE TABLE IF NOT EXISTS profile (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at REAL NOT NULL
);
"""


class MemoryStore:
    def __init__(self, path: Path):
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def start_session(self, title: str | None = None) -> int:
        cur = self._conn.execute(
            "INSERT INTO sessions(started_at, title) VALUES(?, ?)",
            (time.time(), title),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def append(
        self,
        session_id: int,
        role: str,
        content: str,
        tool_calls: list | None = None,
    ) -> None:
        self._conn.execute(
            "INSERT INTO messages(session_id, ts, role, content, tool_calls) VALUES(?,?,?,?,?)",
            (session_id, time.time(), role, content, json.dumps(tool_calls or [])),
        )
        self._conn.commit()

    def search(self, query: str, limit: int = 10) -> list[tuple[int, str, str]]:
        cur = self._conn.execute(
            """
            SELECT m.id, m.role, snippet(messages_fts, 0, '[', ']', '…', 12)
            FROM messages_fts
            JOIN messages m ON m.id = messages_fts.rowid
            WHERE messages_fts MATCH ?
            ORDER BY bm25(messages_fts) LIMIT ?
            """,
            (query, limit),
        )
        return cur.fetchall()

    def set_profile(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO profile(key, value, updated_at) VALUES(?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, time.time()),
        )
        self._conn.commit()

    def get_profile(self, key: str) -> str | None:
        cur = self._conn.execute("SELECT value FROM profile WHERE key=?", (key,))
        row = cur.fetchone()
        return row[0] if row else None

    def close(self) -> None:
        self._conn.close()


@contextmanager
def open_store():
    s = MemoryStore(get_settings().db_path())
    try:
        yield s
    finally:
        s.close()
