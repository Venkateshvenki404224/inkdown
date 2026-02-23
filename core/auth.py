"""
core/auth.py — Authentication helpers.

login_required: decorator that redirects unauthenticated browsers to /auth/login
                and returns 401 JSON for API clients.
get_current_user: returns the current user dict from the DB (or None).
"""
from functools import wraps

from flask import jsonify, redirect, request, session, url_for


def login_required(f):
    """
    Protect a route so only authenticated users can access it.
    - Browser clients → redirect to /auth/login?next=<path>
    - API clients (Accept: application/json) → 401 JSON
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            best = request.accept_mimetypes.best_match(
                ["application/json", "text/html"]
            )
            if best == "application/json":
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("auth.login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def get_current_user() -> dict | None:
    """
    Return the current user dict {id, email, created_at} or None.
    Uses Flask's g-backed DB connection so no extra round-trip within a request.
    """
    user_id = session.get("user_id")
    if not user_id:
        return None
    from database import get_db
    return get_db().get_user_by_id(user_id)
