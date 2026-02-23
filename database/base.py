"""
database/base.py — Abstract DocumentStore interface.
Both SQLiteStore and MongoStore must satisfy this contract.
"""
from abc import ABC, abstractmethod
from typing import Optional


class DocumentStore(ABC):

    @abstractmethod
    def init_schema(self) -> None:
        """Create tables / collections / indexes if they don't exist."""

    @abstractmethod
    def save_document(
        self,
        doc_id: str,
        filename: str,
        content_html: str,
        toc: list,
        word_count: int,
        ttl_hours: int,
    ) -> None:
        """Persist a rendered document."""

    @abstractmethod
    def get_document(self, doc_id: str) -> Optional[dict]:
        """
        Return the document dict or None if not found / expired.

        Returned dict keys:
            id, filename, content_html, toc (list),
            word_count, read_time_minutes, created_at (ISO str), expires_at (ISO str)
        """

    @abstractmethod
    def cleanup_expired(self) -> int:
        """Delete expired documents. Returns count deleted."""

    @abstractmethod
    def close(self) -> None:
        """Release any held resources."""

    # ── User methods ─────────────────────────────────────────────────────────

    @abstractmethod
    def create_user(self, user_id: str, email: str, password_hash: str) -> None:
        """Insert a new user row. Raises on duplicate email."""

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[dict]:
        """Return user dict (id, email, password_hash, created_at) or None."""

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        """Return user dict (id, email, created_at) or None."""
