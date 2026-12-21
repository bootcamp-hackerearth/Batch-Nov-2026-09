
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from extensions import db
from loyalty.models.coupon import Coupon


def test_t04_coupon_reuse_acceptance(app, client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9300000001"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    # Create a coupon with a one-use customer limit.
    with app.app_context():
        coupon = Coupon(
            code="T04-REUSE-001",
            type="fixed_off",
            value=Decimal("10.00"),
            min_basket_inr=Decimal("50.00"),
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=30),
            max_total_uses=100,
            per_customer_limit=1,
            stackable=False
        )

        db.session.add(coupon)
        db.session.commit()

    # Prepare the coupon validation request.
    validation_data = {
        "code": "T04-REUSE-001",
        "member_id": member_id,
        "basket_total_inr": 100,
        "items": [
            {
                "sku_id": "SKU-001",
                "qty": 1,
                "unit_price": 100
            }
        ]
    }

    # First validation should be successful.
    first_validation = client.post(
        "/api/v1/coupons/validate",
        json=validation_data
    )

    first_result = first_validation.get_json()

    assert first_validation.status_code == 200
    assert first_result["valid"] is True
    assert first_result["discount_inr"] == 10.0

    # Redeem the coupon for the first transaction.
    redeem_response = client.post(
        "/api/v1/coupons/redeem",
        json={
            "code": "T04-REUSE-001",
            "member_id": member_id,
            "txn_id": str(uuid4()),
            "discount_inr": first_result["discount_inr"]
        }
    )

    assert redeem_response.status_code == 201

    # The same member must not be able to reuse the coupon.
    second_validation = client.post(
        "/api/v1/coupons/validate",
        json=validation_data
    )

    second_result = second_validation.get_json()

    assert second_validation.status_code == 200
    assert second_result["valid"] is False
    assert second_result["reason"] == "limit reached"
