from datetime import date

from loyalty.models.coupon import Coupon
from loyalty.domain.coupons import validate_coupon


today = date(2026, 12, 4)


def create_coupon(coupon_type, value):
    return Coupon(
        "OFFER",
        coupon_type,
        value,
        date(2026, 12, 1),
        date(2026, 12, 31),
        100,
        "C001"
    )


def test_percentage_discount():
    coupon = create_coupon("percent_off", 20)
    result = validate_coupon(coupon, 1000, today)

    assert result["valid"] is True
    assert result["discount_inr"] == 200


def test_minimum_percentage():
    coupon = create_coupon("percent_off", 1)
    result = validate_coupon(coupon, 1000, today)

    assert result["discount_inr"] == 10


def test_maximum_percentage():
    coupon = create_coupon("percent_off", 50)
    result = validate_coupon(coupon, 1000, today)

    assert result["discount_inr"] == 500


def test_invalid_percentage():
    coupon = create_coupon("percent_off", 60)
    result = validate_coupon(coupon, 1000, today)

    assert result["valid"] is False


def test_zero_percentage():
    coupon = create_coupon("percent_off", 0)
    result = validate_coupon(coupon, 1000, today)

    assert result["valid"] is False


def test_fixed_discount():
    coupon = create_coupon("fixed_off", 150)
    result = validate_coupon(coupon, 1000, today)

    assert result["discount_inr"] == 150


def test_fixed_discount_limit():
    coupon = create_coupon("fixed_off", 600)
    result = validate_coupon(coupon, 500, today)

    assert result["discount_inr"] == 500


def test_buy_x_get_y():
    coupon = create_coupon("buy_x_get_y", 1)

    result = validate_coupon(
        coupon,
        900,
        today,
        cheapest_unit_price=300,
        free_units=1
    )

    assert result["valid"] is True
    assert result["discount_inr"] == 300