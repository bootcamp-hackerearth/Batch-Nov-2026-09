
import os

import pytest

from app import create_app
from extensions import db
from loyalty.models import (
    Member,
    PointsLedger,
    PointsRedemptionAllocation,
    Coupon,
    Campaign,
    CouponRedemption
)


@pytest.fixture(scope="session")
def app():
    test_database_url = os.getenv("TEST_DATABASE_URL")

    if not test_database_url:
        raise RuntimeError("TEST_DATABASE_URL is missing from .env")

    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": test_database_url
    })

    with test_app.app_context():
        db.create_all()

    yield test_app

    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_database(app):
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()

    yield

    with app.app_context():
        db.session.remove()
