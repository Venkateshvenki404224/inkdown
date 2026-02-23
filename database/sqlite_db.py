"""
database/sqlite_db.py — SQLite implementation of DocumentStore.
Uses WAL journal mode and an index on expires_at for efficient cleanup queries.
"""
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Optional

from database.base import DocumentStore

_SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS documents (
    id            TEXT PRIMARY KEY,
    filename      TEXT    NOT NULL,
    content_html  TEXT    NOT NULL,
    toc           TEXT    NOT NULL DEFAULT '[]',
    word_count    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL,
    expires_at    TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_doc_expires ON documents(expires_at);

CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
"""


class SQLiteStore(DocumentStore):

    def __init__(self, db_path: str) -> None:
        self._path = db_path
        self._conn: sqlite3.Connection | None = None

    @property
    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self._path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def init_schema(self) -> None:
        self._connection.executescript(_SCHEMA)
        self._connection.commit()

    def save_document(
        self,
        doc_id: str,
        filename: str,
        content_html: str,
        toc: list,
        word_count: int,
        ttl_hours: int,
    ) -> None:
        now = datetime.now(timezone.utc)
        expires = now + timedelta(hours=ttl_hours)
        self._connection.execute(
            """
            INSERT OR REPLACE INTO documents
                (id, filename, content_html, toc, word_count, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                filename,
                content_html,
                json.dumps(toc),
                word_count,
                now.isoformat(),
                expires.isoformat(),
            ),
        )
        self._connection.commit()

    def get_document(self, doc_id: str) -> Optional[dict]:
        now_iso = datetime.now(timezone.utc).isoformat()
        row = self._connection.execute(
            "SELECT * FROM documents WHERE id = ? AND expires_at > ?",
            (doc_id, now_iso),
        ).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["toc"] = json.loads(d["toc"])
        d["read_time_minutes"] = max(1, d["word_count"] // 200)
        return d

    def cleanup_expired(self) -> int:
        now_iso = datetime.now(timezone.utc).isoformat()
        cur = self._connection.execute(
            "DELETE FROM documents WHERE expires_at <= ?", (now_iso,)
        )
        self._connection.commit()
        return cur.rowcount

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # ── User methods ─────────────────────────────────────────────────────────

    def create_user(self, user_id: str, email: str, password_hash: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self._connection.execute(
            "INSERT INTO users (id, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (user_id, email, password_hash, now),
        )
        self._connection.commit()

    def get_user_by_email(self, email: str) -> Optional[dict]:
        row = self._connection.execute(
            "SELECT id, email, password_hash, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        row = self._connection.execute(
            "SELECT id, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
