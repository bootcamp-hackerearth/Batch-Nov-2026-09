from datetime import date
import pytest

from loyalty.domain.earn import earn_points
from loyalty.domain.coupons import validate_coupon
from loyalty.models.coupon import Coupon

today = date(2026, 12, 4)

coupon = Coupon(
    "SAVE20",
    "percent_off",
    20,
    date(2026, 12, 1),
    date(2026, 12, 31),
    100,
    "C001"
)


def test_earn_points():
    assert earn_points(1350, 100) == 12


def test_zero_points():
    assert earn_points(99, 0) == 0


def test_invalid_amount():
    with pytest.raises(ValueError):
        earn_points(100, 200)


def test_valid_coupon():
    result = validate_coupon(coupon, 1000, today)
    assert result["valid"] is True
    assert result["discount_inr"] == 200


def test_expired_coupon():
    result = validate_coupon(
        coupon, 1000, date(2027, 1, 1)
    )
    assert result["reason"] == "expired"


def test_exhausted_coupon():
    result = validate_coupon(
        coupon, 1000, today, total_uses=100
    )
    assert result["reason"] == "exhausted"


def test_member_limit():
    result = validate_coupon(
        coupon, 1000, today, member_uses=1
    )
    assert result["reason"] == "limit reached"


def test_stacking():
    result = validate_coupon(
        coupon, 1000, today, stacking_allowed=False
    )
    assert result["reason"] == "stacking not allowed"
    