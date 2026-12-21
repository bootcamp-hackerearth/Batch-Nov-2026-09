"""Flask extensions backed by a plain SQLAlchemy 2.0 DeclarativeBase."""

from __future__ import annotations

from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Plain SQLAlchemy declarative base shared across models and jobs."""


# Wire plain SQLAlchemy Base into Flask-SQLAlchemy so models stay framework-agnostic
# while still supporting Flask-Migrate and request-scoped session management.
db = SQLAlchemy(model_class=Base)
migrate = Migrate()
cors = CORS()
