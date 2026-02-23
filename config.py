"""
config.py — Centralised configuration for Inkdown.
All environment variables are read here; nothing else calls os.environ directly.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-key-change-in-prod")
    DB_TYPE = os.environ.get("DB_TYPE", "sqlite").lower()
    SQLITE_PATH = os.environ.get("SQLITE_PATH", "./inkdown.db")
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/inkdown")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    DOCUMENT_TTL_HOURS = int(os.environ.get("DOCUMENT_TTL_HOURS", "24"))
    RATELIMIT_STORAGE_URL = os.environ.get("RATELIMIT_STORAGE_URL", "memory://")
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    GITHUB_REPO_URL = os.environ.get("GITHUB_REPO_URL", "https://github.com/your-username/inkdown")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    TESTING = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    DB_TYPE = "sqlite"
    SQLITE_PATH = ":memory:"
    RATELIMIT_ENABLED = False
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024   # more lenient in tests


configs = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
