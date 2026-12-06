"""Long-term memory: conversation history, remembered facts, and lessons learned from mistakes.

Everything is stored in a local SQLite file so Jarvis keeps what it learned between restarts.
"""

import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, ts REAL, role TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS facts    (id INTEGER PRIMARY KEY, ts REAL, text TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS lessons  (id INTEGER PRIMARY KEY, ts REAL, text TEXT UNIQUE, source TEXT);
"""


class Memory:
    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(SCHEMA)
            self._db.commit()

    def _exec(self, sql: str, args: tuple = ()) -> list[tuple]:
        with self._lock:
            rows = self._db.execute(sql, args).fetchall()
            self._db.commit()
            return rows

    def add_message(self, role: str, text: str) -> None:
        self._exec("INSERT INTO messages (ts, role, text) VALUES (?, ?, ?)", (time.time(), role, text))

    def recent_messages(self, limit: int = 12) -> list[tuple[str, str]]:
        rows = self._exec("SELECT role, text FROM messages ORDER BY id DESC LIMIT ?", (limit,))
        return list(reversed(rows))

    def add_fact(self, text: str) -> None:
        text = text.strip()
        if text:
            self._exec("INSERT OR IGNORE INTO facts (ts, text) VALUES (?, ?)", (time.time(), text))

    def facts(self, limit: int = 50) -> list[str]:
        return [r[0] for r in self._exec("SELECT text FROM facts ORDER BY id DESC LIMIT ?", (limit,))]

    def add_lesson(self, text: str, source: str) -> None:
        """source is 'user_feedback' or 'action_error'."""
        text = text.strip()
        if text:
            self._exec(
                "INSERT OR IGNORE INTO lessons (ts, text, source) VALUES (?, ?, ?)",
                (time.time(), text, source),
            )

    def lessons(self, limit: int = 30) -> list[str]:
        return [r[0] for r in self._exec("SELECT text FROM lessons ORDER BY id DESC LIMIT ?", (limit,))]
