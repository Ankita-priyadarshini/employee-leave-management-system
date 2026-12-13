import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("API_SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///leave_management.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    JWT_ACCESS_TOKEN_EXPIRES = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "1800")
    )

    CACHE_TYPE = os.getenv("CACHE_TYPE", "SimpleCache")

    CACHE_DEFAULT_TIMEOUT = int(
        os.getenv("CACHE_DEFAULT_TIMEOUT", "60")
    )

    CACHE_THRESHOLD = 500

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    LOG_DIR = BASE_DIR / "logs"

    LOG_MAX_BYTES = 1024 * 1024

    LOG_BACKUP_COUNT = 3

    SQLALCHEMY_ENGINE_OPTIONS = {
        "hide_parameters": True
    }

    JWT_TOKEN_LOCATION = ["headers"]

    MAX_CONTENT_LENGTH = 1024 * 1024