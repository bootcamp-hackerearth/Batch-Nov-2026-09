"""Application configuration classes loaded from environment variables."""

from __future__ import annotations

import os
from decimal import Decimal

from dotenv import load_dotenv

# Ensure .env values are loaded before class-level env lookups execute.
load_dotenv()


def _parse_cors_origins(raw: str | None) -> list[str]:
    """Parse comma-separated CORS origins, ignoring blanks."""
    if not raw:
        return ["http://localhost:3000", "http://127.0.0.1:5173"]
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:3000"]


class BaseConfig:
    """Shared base configuration for all environments."""

    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///instance/loyalty_dev.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_pre_ping": True,
        "pool_recycle": 1800,
    }

    # Sensibly restricted CORS origins (never wildcard '*' by default)
    CORS_ORIGINS: list[str] = _parse_cors_origins(os.getenv("CORS_ORIGINS"))

    # Loyalty & coupon constants (TDD Section 19 / BRD Section 17)
    POINTS_PER_100_INR: int = int(os.getenv("POINTS_PER_100_INR", "1"))
    POINT_VALUE_INR: Decimal = Decimal(os.getenv("POINT_VALUE_INR", "0.25"))
    MIN_REDEEM_POINTS: int = int(os.getenv("MIN_REDEEM_POINTS", "200"))
    REDEEM_STEP_POINTS: int = int(os.getenv("REDEEM_STEP_POINTS", "50"))
    EXPIRY_DAYS: int = int(os.getenv("EXPIRY_DAYS", "365"))
    GOLD_THRESHOLD: int = int(os.getenv("GOLD_THRESHOLD", "5000"))
    PLATINUM_THRESHOLD: int = int(os.getenv("PLATINUM_THRESHOLD", "20000"))
    ALERT_THRESHOLD_PCT: int = int(os.getenv("ALERT_THRESHOLD_PCT", "80"))
    ENABLE_SCHEDULER: bool = os.getenv("ENABLE_SCHEDULER", "true").lower() == "true"


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG: bool = True


class TestingConfig(BaseConfig):
    """Automated test suite configuration."""

    TESTING: bool = True
    DEBUG: bool = False
    ENABLE_SCHEDULER: bool = False
    SQLALCHEMY_DATABASE_URI: str = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS: dict = {}


class ProductionConfig(BaseConfig):
    """Production configuration requiring explicit secrets from environment."""

    DEBUG: bool = False

    @classmethod
    def validate(cls) -> None:
        """Fail fast if required secrets are missing or left as placeholders."""
        secret = os.getenv("SECRET_KEY", "")
        db_url = os.getenv("DATABASE_URL", "")
        if not secret or "placeholder" in secret or "change" in secret.lower():
            raise RuntimeError("Production SECRET_KEY must be explicitly set via environment.")
        if not db_url:
            raise RuntimeError("Production DATABASE_URL must be explicitly set via environment.")


CONFIG_BY_NAME: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
