import os

from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv
from cachelib.file import FileSystemCache


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("CLIENT_SECRET_KEY")

    API_BASE_URL = os.getenv(
        "API_BASE_URL",
        "http://127.0.0.1:5001"
    ).rstrip("/")

    API_TIMEOUT = 10

    SESSION_TYPE = "cachelib"
    SESSION_PERMANENT = True
    SESSION_COOKIE_NAME = "leave_management_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.getenv(
            "SESSION_COOKIE_SECURE", "False"
        ).lower() == "true"
    )

    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = False

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 1800

    MAX_CONTENT_LENGTH = 1024 * 1024

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR = BASE_DIR / "logs"
    LOG_MAX_BYTES = 1024 * 1024
    LOG_BACKUP_COUNT = 3