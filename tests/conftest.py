"""
tests/conftest.py — Shared pytest fixtures for Inkdown tests.
"""
import io
import uuid

import pytest
from werkzeug.security import generate_password_hash

from app import create_app

_TEST_EMAIL = "test@example.com"
_TEST_PASSWORD = "testpassword123"


@pytest.fixture(scope="session")
def app():
    """Application configured for testing (SQLite :memory:, rate limiting off)."""
    application = create_app("testing")
    application.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SECRET_KEY="test-secret",
        SERVER_NAME="localhost",
    )
    with application.app_context():
        yield application


@pytest.fixture
def client(app):
    """Flask test client (unauthenticated)."""
    return app.test_client()


@pytest.fixture
def auth_client(app):
    """
    Flask test client pre-authenticated as test@example.com.

    Because get_db() is now app-scoped (stored on current_app.extensions),
    the user created here persists across all requests on this client.
    """
    from database import get_db

    with app.app_context():
        db = get_db()
        if not db.get_user_by_email(_TEST_EMAIL):
            db.create_user(
                str(uuid.uuid4()),
                _TEST_EMAIL,
                generate_password_hash(_TEST_PASSWORD),
            )

    c = app.test_client()
    c.post(
        "/auth/login",
        data={"email": _TEST_EMAIL, "password": _TEST_PASSWORD},
        follow_redirects=False,
    )
    return c


@pytest.fixture
def md_file():
    """
    Factory that returns a FileStorage-like BytesIO for upload tests.
    Usage: file = md_file("# Hello")
    """
    def _make(content: str = "# Hello\n\nWorld.", filename: str = "test.md"):
        return (
            io.BytesIO(content.encode("utf-8")),
            filename,
        )
    return _make
