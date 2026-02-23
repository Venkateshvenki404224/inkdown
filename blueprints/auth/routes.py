"""
blueprints/auth/routes.py — Authentication: login, signup, logout.

Uses werkzeug.security for password hashing (pbkdf2:sha256) and Flask's
signed-cookie session to track the logged-in user_id.

Open-redirect defence: the `next` query parameter is only followed when it
starts with "/" and does not start with "//" (protocol-relative URLs).
"""
import uuid

from flask import (
    Blueprint, flash, redirect, render_template,
    request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db

auth_bp = Blueprint("auth", __name__)


def _safe_next(next_url: str) -> str:
    """Return next_url only if it is a safe relative path, else /viewer."""
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return next_url
    return url_for("viewer.viewer")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("viewer.viewer"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_db().get_user_by_email(email)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            return redirect(_safe_next(request.args.get("next", "")))

        flash("Invalid email or password.", "error")

    return render_template("auth/login.html")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("viewer.viewer"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("auth/signup.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("auth/signup.html")

        db = get_db()
        if db.get_user_by_email(email):
            flash("An account with this email already exists.", "error")
            return render_template("auth/signup.html")

        user_id = str(uuid.uuid4())
        db.create_user(user_id, email, generate_password_hash(password))

        session["user_id"] = user_id
        flash("Account created! Welcome to Inkdown.", "success")
        return redirect(url_for("viewer.viewer"))

    return render_template("auth/signup.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    return redirect(url_for("pages.landing"))
