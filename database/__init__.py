"""
database/__init__.py — DB factory.

The database instance is stored on current_app.extensions so the same
connection is reused across all requests for a given Flask app instance.
This avoids the `:memory:` SQLite isolation problem in tests (where each
per-request g would get a fresh in-memory DB) and reduces connection churn
in production (single connection per WSGI worker process).
"""
from flask import current_app
from database.base import DocumentStore


def get_db() -> DocumentStore:
    """
    Returns the database connection for this Flask app instance.
    Created once on first call, then cached on current_app.extensions.
    """
    if "inkdown_db" not in current_app.extensions:
        cfg = current_app.config
        if cfg.get("DB_TYPE", "sqlite") == "mongodb":
            from database.mongo_db import MongoStore
            db = MongoStore(cfg["MONGO_URI"])
        else:
            from database.sqlite_db import SQLiteStore
            db = SQLiteStore(cfg["SQLITE_PATH"])
        db.init_schema()
        current_app.extensions["inkdown_db"] = db
    return current_app.extensions["inkdown_db"]


def teardown_db(exception=None):
    """
    Registered with app.teardown_appcontext in create_app().
    No-op: the DB is app-scoped, not request-scoped.
    The connection closes naturally when the process exits.
    """
    pass
