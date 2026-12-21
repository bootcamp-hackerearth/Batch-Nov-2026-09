"""Configuration classes reading DATABASE_URL and app settings from environment."""

from __future__ import annotations

import os


class Config:
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://root:password@localhost:3306/library_orm_db",
    )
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
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"


class ProductionConfig(Config):
    ENV_NAME: str = "production"


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
