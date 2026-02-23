"""
blueprints/pages/routes.py — Public marketing pages and health check.
"""
from flask import Blueprint, jsonify, render_template, current_app

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def landing():
    return render_template("pages/landing.html")


@pages_bp.route("/about")
def about():
    return render_template("pages/about.html")


@pages_bp.route("/terms")
def terms():
    return render_template("pages/legal.html", section="terms")


@pages_bp.route("/privacy")
def privacy():
    return render_template("pages/legal.html", section="privacy")


@pages_bp.route("/health")
def health():
    """
    Health check endpoint — used by load balancers, uptime monitors, Docker HEALTHCHECK.
    Always returns 200 with basic runtime info.
    """
    return jsonify({
        "status": "ok",
        "db_type": current_app.config.get("DB_TYPE", "sqlite"),
    }), 200
