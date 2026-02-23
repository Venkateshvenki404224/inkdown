"""
tasks.py — APScheduler background jobs for Inkdown.
Jobs are registered in create_app() and must run inside an app context
(background threads have no Flask context by default).
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)


def register_jobs(scheduler: BackgroundScheduler, app) -> None:
    """Register all periodic background jobs."""

    @scheduler.scheduled_job("interval", hours=1, id="cleanup_expired_docs")
    def cleanup_expired_docs() -> None:
        """Delete documents whose TTL has elapsed from the database."""
        with app.app_context():
            from database import get_db
            try:
                db = get_db()
                count = db.cleanup_expired()
                if count:
                    logger.info("Cleanup: removed %d expired document(s).", count)
            except Exception:
                logger.exception("Cleanup job failed.")
