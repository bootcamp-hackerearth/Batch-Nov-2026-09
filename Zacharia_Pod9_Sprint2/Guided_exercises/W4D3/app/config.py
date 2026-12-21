"""Configuration classes for W4D3."""

from __future__ import annotations

import os


class Config:
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key")
    CORS_ORIGINS: str = os.environ.get("CORS_ORIGINS", "http://localhost:5001")
    JSON_SORT_KEYS: bool = False
    DEBUG: bool = False
    TESTING: bool = False


class DevelopmentConfig(Config):
    ENV_NAME: str = "development"
    DEBUG: bool = True


class TestingConfig(Config):
    ENV_NAME: str = "testing"
    TESTING: bool = True


class ProductionConfig(Config):
    ENV_NAME: str = "production"


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
