"""
database/mongo_db.py — MongoDB implementation of DocumentStore.
Uses a native TTL index on expires_at so MongoDB auto-deletes expired documents.
cleanup_expired() is a no-op here; it exists to satisfy the interface.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from database.base import DocumentStore


class MongoStore(DocumentStore):

    def __init__(self, uri: str) -> None:
        from pymongo import MongoClient, ASCENDING
        self._client = MongoClient(uri)
        db = self._client.get_default_database()
        self._docs = db["documents"]
        self._users = db["users"]
        self._ASCENDING = ASCENDING

    def init_schema(self) -> None:
        # Create TTL index — MongoDB deletes docs when now() > expires_at
        self._docs.create_index(
            [("expires_at", self._ASCENDING)],
            expireAfterSeconds=0,
            name="ttl_expires_at",
            background=True,
        )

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
        self._docs.replace_one(
            {"_id": doc_id},
            {
                "_id": doc_id,
                "filename": filename,
                "content_html": content_html,
                "toc": toc,
                "word_count": word_count,
                "created_at": now,
                "expires_at": expires,
            },
            upsert=True,
        )

    def get_document(self, doc_id: str) -> Optional[dict]:
        doc = self._docs.find_one(
            {"_id": doc_id, "expires_at": {"$gt": datetime.now(timezone.utc)}}
        )
        if doc is None:
            return None
        return {
            "id": str(doc["_id"]),
            "filename": doc["filename"],
            "content_html": doc["content_html"],
            "toc": doc["toc"],
            "word_count": doc["word_count"],
            "read_time_minutes": max(1, doc["word_count"] // 200),
            "created_at": doc["created_at"].isoformat(),
            "expires_at": doc["expires_at"].isoformat(),
        }

    def cleanup_expired(self) -> int:
        # MongoDB TTL index handles deletion automatically (runs every ~60s).
        # Manual sweep provided for interface completeness.
        result = self._docs.delete_many(
            {"expires_at": {"$lt": datetime.now(timezone.utc)}}
        )
        return result.deleted_count

    def close(self) -> None:
        self._client.close()

    # ── User methods ─────────────────────────────────────────────────────────

    def create_user(self, user_id: str, email: str, password_hash: str) -> None:
        self._users.insert_one({
            "_id": user_id,
            "email": email,
            "password_hash": password_hash,
            "created_at": datetime.now(timezone.utc),
        })

    def get_user_by_email(self, email: str) -> Optional[dict]:
        doc = self._users.find_one({"email": email})
        if doc is None:
            return None
        return {
            "id": str(doc["_id"]),
            "email": doc["email"],
            "password_hash": doc["password_hash"],
            "created_at": doc["created_at"].isoformat(),
        }

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        doc = self._users.find_one({"_id": user_id})
        if doc is None:
            return None
        return {
            "id": str(doc["_id"]),
            "email": doc["email"],
            "created_at": doc["created_at"].isoformat(),
        }
