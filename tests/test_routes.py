"""
tests/test_routes.py — Integration tests for all HTTP routes.
"""
import io
import json
import pytest


def make_upload(content: str = "# Hello\n\nWorld.", filename: str = "test.md"):
    return {
        "file": (io.BytesIO(content.encode("utf-8")), filename),
    }


# ── Health check ───────────────────────────────────────────────────────────────

class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        data = r.get_json()
        assert data["status"] == "ok"
        assert "db_type" in data


# ── Landing page ───────────────────────────────────────────────────────────────

class TestLanding:
    def test_landing_renders(self, client):
        r = client.get("/")
        assert r.status_code == 200
        assert b"Inkdown" in r.data

    def test_landing_has_viewer_link(self, client):
        r = client.get("/")
        assert b"/viewer" in r.data


# ── Viewer (empty state) ───────────────────────────────────────────────────────

class TestViewerEmpty:
    def test_unauthenticated_viewer_redirects_to_login(self, client):
        r = client.get("/viewer", follow_redirects=False)
        assert r.status_code == 302
        assert "/auth/login" in r.headers["Location"]

    def test_empty_state_renders(self, auth_client):
        r = auth_client.get("/viewer")
        assert r.status_code == 200
        assert b"upload" in r.data.lower()


# ── Upload (requires authentication) ──────────────────────────────────────────

class TestUpload:
    def test_unauthenticated_upload_redirects_to_login(self, client):
        """Unauthenticated POST /upload must redirect to login."""
        r = client.post(
            "/upload",
            data=make_upload(),
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        assert r.status_code == 302
        assert "/auth/login" in r.headers["Location"]

    def test_unauthenticated_upload_returns_401_json(self, client):
        r = client.post(
            "/upload",
            data=make_upload(),
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 401

    def test_upload_valid_file_redirects(self, auth_client):
        r = auth_client.post(
            "/upload",
            data=make_upload(),
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        assert r.status_code == 302
        assert "/viewer/" in r.headers["Location"]

    def test_upload_returns_json(self, auth_client):
        r = auth_client.post(
            "/upload",
            data=make_upload(),
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 201
        data = r.get_json()
        assert "id" in data
        assert "url" in data
        assert "word_count" in data

    def test_upload_no_file_redirects(self, auth_client):
        r = auth_client.post(
            "/upload",
            data={},
            content_type="multipart/form-data",
            follow_redirects=False,
        )
        assert r.status_code == 302

    def test_upload_wrong_extension_rejected(self, auth_client):
        r = auth_client.post(
            "/upload",
            data={"file": (io.BytesIO(b"not markdown"), "evil.exe")},
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 400

    def test_upload_null_bytes_rejected(self, auth_client):
        r = auth_client.post(
            "/upload",
            data={"file": (io.BytesIO(b"# Hello\x00"), "test.md")},
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 400

    def test_upload_xss_sanitised(self, auth_client):
        content = "# Safe\n\n<script>alert(1)</script>"
        r = auth_client.post(
            "/upload",
            data=make_upload(content),
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        assert r.status_code == 200
        assert b"<script>" not in r.data

    def test_upload_and_view(self, auth_client):
        upload = auth_client.post(
            "/upload",
            data=make_upload("# My Doc\n\nContent here."),
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        doc_id = upload.get_json()["id"]
        r = auth_client.get(f"/viewer/{doc_id}")
        assert r.status_code == 200
        assert b"My Doc" in r.data


# ── View document ──────────────────────────────────────────────────────────────

class TestViewDocument:
    def test_unauthenticated_view_redirects_to_login(self, client):
        r = client.get("/viewer/00000000-0000-0000-0000-000000000000", follow_redirects=False)
        assert r.status_code == 302
        assert "/auth/login" in r.headers["Location"]

    def test_invalid_uuid_returns_404(self, auth_client):
        r = auth_client.get("/viewer/not-a-real-uuid")
        assert r.status_code == 404

    def test_nonexistent_uuid_returns_404(self, auth_client):
        r = auth_client.get("/viewer/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404

    def test_json_response_excludes_html(self, auth_client):
        upload = auth_client.post(
            "/upload",
            data=make_upload("# Title\n\nBody."),
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        doc_id = upload.get_json()["id"]
        r = auth_client.get(
            f"/viewer/{doc_id}",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 200
        data = r.get_json()
        assert "id" in data
        assert "filename" in data
        assert "content_html" not in data  # HTML not in JSON metadata


# ── Examples ───────────────────────────────────────────────────────────────────

class TestExamples:
    def test_unauthenticated_example_redirects_to_login(self, client):
        r = client.get("/examples/readme", follow_redirects=False)
        assert r.status_code == 302
        assert "/auth/login" in r.headers["Location"]

    def test_readme_example(self, auth_client):
        r = auth_client.get("/examples/readme")
        assert r.status_code == 200
        assert b"Inkdown" in r.data

    def test_guide_example(self, auth_client):
        r = auth_client.get("/examples/guide")
        assert r.status_code == 200

    def test_blog_example(self, auth_client):
        r = auth_client.get("/examples/blog")
        assert r.status_code == 200

    def test_invalid_slug_returns_404(self, auth_client):
        r = auth_client.get("/examples/nonexistent")
        assert r.status_code == 404

    def test_example_json_response(self, auth_client):
        r = auth_client.get(
            "/examples/readme",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 200
        data = r.get_json()
        assert "word_count" in data
        assert "content_html" not in data


# ── Auth ───────────────────────────────────────────────────────────────────────

class TestAuth:
    def test_login_get(self, client):
        r = client.get("/auth/login")
        assert r.status_code == 200

    def test_signup_get(self, client):
        r = client.get("/auth/signup")
        assert r.status_code == 200

    def test_signup_creates_user_and_redirects(self, client):
        import uuid as _uuid
        unique_email = f"new_{_uuid.uuid4().hex[:8]}@example.com"
        r = client.post(
            "/auth/signup",
            data={"email": unique_email, "password": "strongpass99"},
            follow_redirects=False,
        )
        assert r.status_code == 302
        assert "/viewer" in r.headers["Location"]

    def test_signup_duplicate_email_rejected(self, app):
        """Signing up with an already-registered email re-renders the form."""
        import uuid as _uuid
        from database import get_db
        from werkzeug.security import generate_password_hash

        email = f"dupe_{_uuid.uuid4().hex[:8]}@example.com"
        # Create the user directly in the app-scoped DB
        with app.app_context():
            get_db().create_user(
                str(_uuid.uuid4()), email, generate_password_hash("pass12345")
            )
        # Try to sign up with the same email via an unauthenticated client
        c = app.test_client()
        r = c.post(
            "/auth/signup",
            data={"email": email, "password": "newpass123"},
            follow_redirects=False,
        )
        # Re-renders signup form with error (200)
        assert r.status_code == 200

    def test_signup_short_password_rejected(self, client):
        r = client.post(
            "/auth/signup",
            data={"email": "short@example.com", "password": "abc"},
            follow_redirects=False,
        )
        assert r.status_code == 200  # re-renders form with error

    def test_login_valid_credentials(self, client):
        r = client.post(
            "/auth/login",
            data={"email": "test@example.com", "password": "testpassword123"},
            follow_redirects=False,
        )
        assert r.status_code == 302

    def test_login_wrong_password(self, client):
        r = client.post(
            "/auth/login",
            data={"email": "test@example.com", "password": "wrongpassword"},
            follow_redirects=False,
        )
        # Re-renders login page with error flash
        assert r.status_code == 200

    def test_logout_redirects(self, auth_client):
        r = auth_client.post("/auth/logout", follow_redirects=False)
        assert r.status_code == 302


# ── Error pages ────────────────────────────────────────────────────────────────

class TestErrorPages:
    def test_404_page(self, client):
        r = client.get("/this-route-does-not-exist-at-all")
        assert r.status_code == 404
        assert b"404" in r.data

    def test_404_json(self, client):
        r = client.get(
            "/this-route-does-not-exist-at-all",
            headers={"Accept": "application/json"},
        )
        assert r.status_code == 404
        data = r.get_json()
        assert "error" in data
