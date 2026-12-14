"""Application configuration (environment-based)."""
import os, secrets
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    IS_PRODUCTION = (
        os.environ.get("VERCEL") == "1"
        or os.environ.get("FLASK_ENV", "").lower() == "production"
        or os.environ.get("APP_ENV", "").lower() == "production"
    )
    if not SECRET_KEY:
        if IS_PRODUCTION:
            raise RuntimeError("SECRET_KEY must be set in production.")
        # Local development fallback; sessions reset when the process restarts.
        SECRET_KEY = secrets.token_hex(32)

    DATABASE_URL = os.environ.get("DATABASE_URL")
    if DATABASE_URL:
        # SQLAlchemy must use the psycopg 3 dialect for Neon PostgreSQL URLs.
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://"):]
        elif DATABASE_URL.startswith("postgresql://"):
            DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "instance", "wastewise.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_ENABLED = True
    EXPIRY_WARNING_DAYS = 7
