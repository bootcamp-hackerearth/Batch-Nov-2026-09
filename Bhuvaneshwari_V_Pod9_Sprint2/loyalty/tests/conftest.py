import hashlib
import uuid

from datetime import date, timedelta
from decimal import Decimal

import pytest

from sqlalchemy.engine import make_url

from loyalty import create_app
from loyalty.config import TestingConfig
from loyalty.extensions import db

from loyalty.models.member import Member
from loyalty.models.campaign import Campaign
from loyalty.models.coupon import Coupon


# Create a unique SHA-256 hash
def generate_hash():

    return hashlib.sha256(
        str(uuid.uuid4()).encode()
    ).hexdigest()


# Create Flask testing application
@pytest.fixture(scope="session")
def app():

    app = create_app(TestingConfig)

    database_url = make_url(
        app.config["SQLALCHEMY_DATABASE_URI"]
    )

    # Protect the development database
    assert database_url.database == "loyalty_sprint2_test", (
        "Tests must use the testing database only"
    )

    with app.app_context():

        db.create_all()

    yield app

    with app.app_context():

        db.session.remove()


# Provide database session to each test
@pytest.fixture
def session(app):

    with app.app_context():

        try:

            yield db.session

        finally:

            db.session.rollback()
            db.session.remove()


# Create a sample member
@pytest.fixture
def sample_member(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    return member


# Create a sample campaign
@pytest.fixture
def sample_campaign(session):

    campaign = Campaign(
        campaign_id=str(uuid.uuid4()),
        budget_inr=Decimal("100000.00"),
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30)
    )

    session.add(campaign)
    session.flush()

    return campaign


# Create a sample coupon
@pytest.fixture
def sample_coupon(session, sample_campaign):

    coupon = Coupon(
        code="SAVE-" + uuid.uuid4().hex[:10],
        type="percent_off",
        value=Decimal("10.00"),
        valid_from=date.today(),
        valid_to=date.today() + timedelta(days=30),
        max_total_uses=100,
        campaign_id=sample_campaign.campaign_id,
        min_basket_inr=Decimal("500.00")
    )

    session.add(coupon)
    session.flush()

    return coupon