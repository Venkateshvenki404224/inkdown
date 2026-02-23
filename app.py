"""
app.py — Application Factory for Inkdown Markdown Viewer.

Usage:
    from app import create_app
    app = create_app()            # uses FLASK_ENV env var
    app = create_app("testing")   # explicit config name
"""
import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()


def create_app(config_name: str | None = None) -> Flask:
    """
    Create and configure the Flask application.

    Args:
        config_name: One of "development", "production", "testing".
                     Defaults to the FLASK_ENV environment variable,
                     falling back to "development".
    """
    from config import configs

    app = Flask(__name__, static_folder="static", template_folder="templates")

    # ── Configuration ────────────────────────────────────────────────────────
    env = config_name or os.environ.get("FLASK_ENV", "development")
    app.config.from_object(configs[env])

    # ── Extensions ──────────────────────────────────────────────────────────
    from extensions import limiter
    limiter.init_app(app)

    # ── Database teardown ────────────────────────────────────────────────────
    from database import teardown_db
    app.teardown_appcontext(teardown_db)

    # ── Background scheduler (disabled in tests to avoid thread leaks) ───────
    if not app.config.get("TESTING"):
        from extensions import scheduler
        from tasks import register_jobs

        register_jobs(scheduler, app)

        if not scheduler.running:
            scheduler.start()

    # ── Blueprints ───────────────────────────────────────────────────────────
    from blueprints.pages import pages_bp
    from blueprints.viewer import viewer_bp
    from blueprints.auth import auth_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(viewer_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # ── Auth + globals context processor ────────────────────────────────────
    @app.context_processor
    def inject_globals():
        from core.auth import get_current_user
        return {
            "current_user": get_current_user(),
            "github_repo_url": app.config.get("GITHUB_REPO_URL", ""),
        }

    # ── Error handlers ───────────────────────────────────────────────────────
    from core.exceptions import register_error_handlers
    register_error_handlers(app)

    # ── Seed example documents ───────────────────────────────────────────────
    if not app.config.get("TESTING"):
        from seeds import seed_examples
        seed_examples(app)

    return app
