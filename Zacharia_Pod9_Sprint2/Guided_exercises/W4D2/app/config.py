"""Configuration classes reading settings from environment variables."""

from __future__ import annotations

import os


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse a boolean environment variable safely."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration shared across environments."""

    APP_NAME: str = os.environ.get("APP_NAME", "W4D2 Student API")
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key")
    DEBUG: bool = _env_bool("FLASK_DEBUG", False)
    TESTING: bool = False
    JSON_SORT_KEYS: bool = False


class DevelopmentConfig(Config):
    """Local development configuration."""

    ENV_NAME: str = "development"
    DEBUG: bool = _env_bool("FLASK_DEBUG", True)


class TestingConfig(Config):
    """Automated testing configuration."""

    ENV_NAME: str = "testing"
    TESTING: bool = True
    DEBUG: bool = False


class ProductionConfig(Config):
    """Production configuration."""

    ENV_NAME: str = "production"
    DEBUG: bool = False


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
