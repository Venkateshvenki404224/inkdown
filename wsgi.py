"""
wsgi.py — WSGI entry point for Inkdown.

Development:   python wsgi.py
Production:    gunicorn wsgi:app --workers 4 --bind 0.0.0.0:8000
"""
import os
from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "production"))

if __name__ == "__main__":
    dev_app = create_app("development")
    dev_app.run(debug=True, host="0.0.0.0", port=5000)
