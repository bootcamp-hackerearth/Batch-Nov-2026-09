import uuid
from datetime import date, timedelta
from decimal import Decimal
import pytest
from loyalty.extensions import db
from loyalty.models import CouponRedemption

BASE_URL = "/api/v1/coupons/validate"
#heper fn.
def valid_payload(member_id, code="TEST10"):
    return {"code": code, "member_id": member_id,
        "basket_total_inr": 1000,
        "items": [
            {
                "sku_id": "SKU001",
                "qty": 2,
                "unit_price": 500
            }
        ],
        "other_coupons": []
    }


#Valid percentage coupon
def test_validate_percent_coupon(client, member, coupon_factory):
    coupon_factory(code="PERCENT10", coupon_type="percent_off",value=10)

    payload = valid_payload(member.member_id, "PERCENT10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is True
    assert data["discount_inr"] == 100
    assert data["reason"] == "valid"


#Valid fixed discount coupon
def test_validate_fixed_coupon(client, member, coupon_factory):
    coupon_factory(code="FIXED200", coupon_type="fixed_off",value=200)

    payload = valid_payload(member.member_id, "FIXED200")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is True
    assert data["discount_inr"] == 200


#Fixed discount must not exceed basket total
def test_fixed_discount_capped_at_basket_total(
    client, member, coupon_factory
):
    coupon_factory(code="FIXED1200", coupon_type="fixed_off",value=1200)

    payload = valid_payload(member.member_id, "FIXED1200")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is True
    assert data["discount_inr"] == 1000


#Valid buy X get Y coupon
def test_validate_buy_x_get_y_coupon(
    client, member, coupon_factory
):
    coupon_factory(code="BUY2GET1", coupon_type="buy_x_get_y",value=2)

    payload = valid_payload(member.member_id, "BUY2GET1")

    payload["items"] = [
        {
            "sku_id": "SKU001",
            "qty": 1,
            "unit_price": 100
        },
        {
            "sku_id": "SKU002",
            "qty": 2,
            "unit_price": 50
        }
    ]

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is True
    assert data["discount_inr"] == 50


#Insufficient quantity for buy X get Y
def test_buy_x_get_y_insufficient_quantity(
    client, member, coupon_factory
):
    coupon_factory(
        code="BUY2GET1",
        coupon_type="buy_x_get_y",
        value=2
    )

    payload = valid_payload(member.member_id, "BUY2GET1")

    payload["items"] = [
        {
            "sku_id": "SKU001",
            "qty": 2,
            "unit_price": 100
        }
    ]

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is False
    assert data["discount_inr"] == 0


#Expired coupon
def test_validate_expired_coupon(client, member, coupon_factory):
    coupon_factory(code="EXPIRED10",
        coupon_type="percent_off",
        value=10,
        valid_from=date.today() - timedelta(days=20),
        valid_to=date.today() - timedelta(days=1)
    )

    payload = valid_payload(member.member_id, "EXPIRED10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is False
    assert data["discount_inr"] == 0


#Coupon usage limit reached for the member
def test_validate_coupon_usage_limit_reached(
    client, member, coupon_factory
):
    coupon_factory(
        code="LIMIT10",
        coupon_type="percent_off",
        value=10,
        max_total_uses=10,
        per_customer_limit=1
    )

    redemption = CouponRedemption(
        id=str(uuid.uuid4()),
        code="LIMIT10",
        member_id=member.member_id,
        txn_id=str(uuid.uuid4()),
        value_applied=Decimal("100")
    )

    db.session.add(redemption)
    db.session.commit()

    payload = valid_payload(member.member_id, "LIMIT10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is False
    assert data["discount_inr"] == 0


#Basket value below minimum requirement
def test_validate_coupon_below_minimum_basket(client, member, coupon_factory):
    coupon_factory(code="MIN100",coupon_type="percent_off",value=10)

    payload = valid_payload(member.member_id, "MIN100")
    payload["basket_total_inr"] = 99

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 200

    data = response.get_json()
    assert data["valid"] is False
    assert data["discount_inr"] == 0


# Invalid request data
@pytest.mark.parametrize("invalid_change",
    [
        "missing_items",
        "negative_basket",
        "zero_quantity"
    ]
)
def test_validate_coupon_invalid_request(client, member, coupon_factory, invalid_change):
    coupon_factory(
        code="VALID10",
        coupon_type="percent_off",
        value=10
    )

    payload = valid_payload(member.member_id, "VALID10")

    if invalid_change == "missing_items":
        del payload["items"]

    elif invalid_change == "negative_basket":
        payload["basket_total_inr"] = -100

    elif invalid_change == "zero_quantity":
        payload["items"][0]["qty"] = 0

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 422


# Stacking not allowed
def test_validate_coupon_stacking_not_allowed(client, member, coupon_factory):
    coupon_factory(
        code="NOSTACK",
        coupon_type="percent_off",
        value=10,
        stackable=False
    )

    coupon_factory(
        code="OTHER",
        coupon_type="fixed_off",
        value=50,
        stackable=False
    )

    payload = valid_payload(member.member_id, "NOSTACK")
    payload["other_coupons"] = ["OTHER"]

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 422
    data = response.get_json()
    assert data["error"] == "stacking not allowed"