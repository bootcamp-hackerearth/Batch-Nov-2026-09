
from datetime import date, timedelta
from decimal import Decimal

from extensions import db
from loyalty.models.coupon import Coupon


def test_t05_coupon_stacking_acceptance(app, client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9300000005"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    # Create two non-stackable percentage coupons.
    with app.app_context():
        first_coupon = Coupon(
            code="T05-COUPON-001",
            type="percent_off",
            value=Decimal("10.00"),
            min_basket_inr=Decimal("50.00"),
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=30),
            max_total_uses=100,
            per_customer_limit=1,
            stackable=False
        )

        second_coupon = Coupon(
            code="T05-COUPON-002",
            type="percent_off",
            value=Decimal("15.00"),
            min_basket_inr=Decimal("50.00"),
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=30),
            max_total_uses=100,
            per_customer_limit=1,
            stackable=False
        )

        db.session.add_all([first_coupon, second_coupon])
        db.session.commit()

    # Validate the first coupon together with the second coupon.
    response = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "T05-COUPON-001",
            "member_id": member_id,
            "basket_total_inr": 100,
            "items": [
                {
                    "sku_id": "SKU-001",
                    "qty": 1,
                    "unit_price": 100
                }
            ],
            "other_coupons": ["T05-COUPON-002"]
        }
    )

    result = response.get_json()

    assert response.status_code == 422
    assert result["valid"] is False
    assert result["reason"] == "stacking not allowed"
