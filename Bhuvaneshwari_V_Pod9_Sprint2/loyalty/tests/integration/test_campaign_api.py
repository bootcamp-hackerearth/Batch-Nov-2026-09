from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from sqlalchemy import delete

from loyalty.extensions import db

from loyalty.models.campaign import Campaign

from loyalty.models.coupon import Coupon


@pytest.fixture
def campaign_case(app):

    campaign_id = f"TEST-{uuid4().hex[:12]}"

    coupon_code = f"COUPON-{uuid4().hex[:12]}"

    today = date.today()

    with app.app_context():

        assert app.config["TESTING"]

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

        campaign = Campaign(

            campaign_id=campaign_id,

            budget_inr=Decimal("100000.00"),

            alert_threshold_pct=80,

            start_date=today - timedelta(days=1),

            end_date=today + timedelta(days=30)
        )

        db.session.add(campaign)

        db.session.commit()

    try:

        yield campaign_id, coupon_code

    finally:

        with app.app_context():

            db.session.execute(

                delete(Coupon)

                .where(
                    Coupon.code == coupon_code
                )
            )

            db.session.execute(

                delete(Campaign)

                .where(
                    Campaign.campaign_id == campaign_id
                )
            )

            db.session.commit()


# Test exact threshold, below threshold and above budget
@pytest.mark.parametrize(

    "expected_liability, expected_alert",

    [

        (0, False),

        (79999, False),

        (80000, True),

        (90000, True),

        (110000, True)
    ]
)
def test_t07_alert_threshold(

    app,

    campaign_case,

    expected_liability,

    expected_alert
):

    campaign_id, coupon_code = campaign_case

    today = date.today()

    if expected_liability > 0:

        with app.app_context():

            coupon = Coupon(

                code=coupon_code,

                type="fixed_off",

                value=Decimal("1.00"),

                valid_from=today - timedelta(days=1),

                valid_to=today + timedelta(days=5),

                max_total_uses=expected_liability,

                per_customer_limit=1,

                stackable=False,

                campaign_id=campaign_id,

                min_basket_inr=Decimal("0.00")
            )

            db.session.add(coupon)

            db.session.commit()

    client = app.test_client()

    response = client.get(

        f"/api/v1/campaigns/{campaign_id}/liability"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert (
        data["liability_inr"]
        == float(expected_liability)
    )

    assert data["budget_inr"] == 100000.0

    assert data["alert"] is expected_alert


# Unknown campaign
def test_unknown_campaign(app):

    client = app.test_client()

    campaign_id = f"UNKNOWN-{uuid4().hex[:12]}"

    response = client.get(

        f"/api/v1/campaigns/{campaign_id}/liability"
    )

    assert response.status_code == 404