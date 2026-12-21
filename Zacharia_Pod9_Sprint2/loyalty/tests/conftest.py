"""Shared pytest fixtures for unit and integration tests."""

from __future__ import annotations

import pytest
from sqlalchemy import event

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    """Create a Flask app configured for isolated testing."""
    application = create_app("testing")

    with application.app_context():
        # Enforce foreign keys and check constraints on SQLite when using in-memory test DB
        if application.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
            @event.listens_for(db.engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()
