import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-insecure-jwt-secret-change-in-production")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'dataguard_dev.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_EXPIRES_SECONDS", "900"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_REFRESH_EXPIRES_SECONDS", "604800"))
    )
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if origin.strip()
    ]

    STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")
    STORAGE_LOCAL_PATH = os.getenv(
        "STORAGE_LOCAL_PATH",
        str(BASE_DIR / "storage" / "uploads"),
    )
    MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "100"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    PASSWORD_RESET_EXPIRES_MINUTES = int(
        os.getenv("PASSWORD_RESET_EXPIRES_MINUTES", "30")
    )
    EXPOSE_RESET_TOKEN_FOR_DEV = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    EXPOSE_RESET_TOKEN_FOR_DEV = os.getenv("EXPOSE_RESET_TOKEN_FOR_DEV", "false").lower() == "true"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SECRET_KEY = "test-secret-key-for-dataguard-unit-tests-only"
    JWT_SECRET_KEY = "test-jwt-secret-key-for-dataguard-unit-tests-32b"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=1)


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False

    def __init__(self):
        if (
            not os.getenv("SECRET_KEY")
            or os.getenv("SECRET_KEY", "").startswith("dev-insecure")
        ):
            raise RuntimeError("SECRET_KEY must be set to a strong value in production.")
        if (
            not os.getenv("JWT_SECRET_KEY")
            or os.getenv("JWT_SECRET_KEY", "").startswith("dev-insecure")
        ):
            raise RuntimeError("JWT_SECRET_KEY must be set to a strong value in production.")
        if not os.getenv("DATABASE_URL"):
            raise RuntimeError("DATABASE_URL must be configured in production.")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
