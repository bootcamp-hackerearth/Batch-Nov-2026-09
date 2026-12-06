
from datetime import date

from loyalty.models import Coupon


def create_sample_coupon(**changes):
    """Create a sample coupon for testing."""

    details = {
        "code": "SAVE20",
        "coupon_type": "percent_off",
        "value": 20.0,
        "valid_from": date(2026, 12, 1),
        "valid_to": date(2026, 12, 31),
        "max_total_uses": 100,
        "campaign_id": "C001"
    }

    details.update(changes)

    return Coupon(**details)


def test_coupon_creation():
    coupon = create_sample_coupon()

    assert coupon.code == "SAVE20"
    assert coupon.type == "percent_off"
    assert coupon.value == 20.0


def test_coupon_validity_dates():
    coupon = create_sample_coupon()

    assert coupon.valid_from == date(2026, 12, 1)
    assert coupon.valid_to == date(2026, 12, 31)


def test_max_total_uses():
    coupon = create_sample_coupon()

    assert coupon.max_total_uses == 100


def test_default_per_customer_limit():
    coupon = create_sample_coupon()

    assert coupon.per_customer_limit == 1


def test_custom_per_customer_limit():
    coupon = create_sample_coupon(per_customer_limit=3)

    assert coupon.per_customer_limit == 3


def test_default_stackable():
    coupon = create_sample_coupon()

    assert coupon.stackable is False


def test_stackable_coupon():
    coupon = create_sample_coupon(stackable=True)

    assert coupon.stackable is True


def test_campaign_id():
    coupon = create_sample_coupon()

    assert coupon.campaign_id == "C001"


def test_fixed_off_coupon():
    coupon = create_sample_coupon(
        code="FLAT100",
        coupon_type="fixed_off",
        value=100.0
    )

    assert coupon.code == "FLAT100"
    assert coupon.type == "fixed_off"
    assert coupon.value == 100.0


def test_buy_x_get_y_coupon():
    coupon = create_sample_coupon(
        code="BUY2GET1",
        coupon_type="buy_x_get_y",
        value=1
    )

    assert coupon.type == "buy_x_get_y"
    assert coupon.value == 1
