from datetime import date, timedelta
from decimal import Decimal
import uuid
import pytest
from sqlalchemy.engine import make_url
from loyalty.models import Member, Coupon
from loyalty import create_app
from config import TestingConfig
from loyalty.extensions import db

@pytest.fixture(scope="function") 
def app():
    app = create_app(TestingConfig)
    # Safety check to make sure loyalty_test is being used
    database_url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])

    assert database_url.database == "loyalty_test", (
        "Tests must use the testing database only"
    )

    with app.app_context():
        # Start with a clean testing database
        db.drop_all()
        db.create_all()

        yield app

        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def member():
    test_member = Member(member_id=str(uuid.uuid4()), mobile_hash=uuid.uuid4().hex.ljust(64, "0"),
        email_hash=None, tier="Silver")

    db.session.add(test_member)
    db.session.commit()

    return test_member


@pytest.fixture
def coupon_factory():
    def create_coupon(code="TEST10",coupon_type="percent_off", value=10,
        max_total_uses=10,per_customer_limit=1,
        stackable=True, valid_from=None, valid_to=None):
        coupon = Coupon(
            code=code,
            type=coupon_type,
            value=Decimal(str(value)),
            valid_from=valid_from or date.today() - timedelta(days=10),
            valid_to=valid_to or date.today() + timedelta(days=10),
            max_total_uses=max_total_uses,
            per_customer_limit=per_customer_limit,
            stackable=stackable,
            campaign_id=None
        )

        db.session.add(coupon)
        db.session.commit()
        return coupon
    return create_coupon

