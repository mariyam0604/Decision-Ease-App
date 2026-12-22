import os
from datetime import timedelta


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip().strip("'\"")
    if not url:
        # Local development: a SQLite file inside the "instance" folder.
        return "sqlite:///decision_ease.db"
    # Providers hand out "postgres://" or "postgresql://". SQLAlchemy 2.1 would then look for
    # the newer "psycopg" (v3) driver, but we install "psycopg2", so name the driver explicitly.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg2://" + url[len(prefix):]
            break
    return url


class Config:
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sessions and cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # switched on in ProductionConfig
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(days=14)

    WTF_CSRF_TIME_LIMIT = 3600
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB request limit (photos are checked again at 8 MB)
    DATA_ENCRYPTION_KEY = os.environ.get("DATA_ENCRYPTION_KEY", "")

    # Email (password reset and verification). Sent through Brevo's HTTPS API, because Render's free
    # plan blocks the normal SMTP ports. Without these settings the app still works; it just can't email.
    BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "").strip()
    MAIL_FROM_EMAIL = os.environ.get("MAIL_FROM_EMAIL", "").strip()
    MAIL_FROM_NAME = os.environ.get("MAIL_FROM_NAME", "Decision Ease").strip()
    MAIL_BACKEND = ""      # "" = choose automatically: brevo, console (development) or none
    MAIL_ASYNC = True      # send in the background so the page doesn't wait on the email provider
    # The address links in emails point to. Set it in production so a forged Host header can't redirect them.
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "").strip().rstrip("/")
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_HEADERS_ENABLED = True
    FORCE_HTTPS = False


class DevelopmentConfig(Config):
    DEBUG = True
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-only-insecure-key"


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    FORCE_HTTPS = True
    # No fallback on purpose: the app refuses to start without a real key.
    SECRET_KEY = os.environ.get("SECRET_KEY")


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    MAIL_BACKEND = "memory"  # emails are collected in app.extensions["mail_outbox"]
    MAIL_ASYNC = False


def get_config():
    env = os.environ.get("FLASK_ENV", "production").lower()
    if env == "development":
        return DevelopmentConfig
    return ProductionConfig
