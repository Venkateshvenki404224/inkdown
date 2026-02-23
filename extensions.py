"""
extensions.py — Flask extension instances created without an app.
Bound to the app via init_app() inside create_app() in app.py.
"""
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from apscheduler.schedulers.background import BackgroundScheduler

# Rate limiter — key on remote IP address
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],   # Limits are set per-route with @limiter.limit()
)

# Background scheduler — used for periodic TTL document cleanup
scheduler = BackgroundScheduler(
    job_defaults={"misfire_grace_time": 60}
)
