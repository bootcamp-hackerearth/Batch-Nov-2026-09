
from datetime import date
from decimal import Decimal

from loyalty.domain.coupons import validate_coupon


def sample_coupon():
    return {
        "code": "SAVE20",
        "type": "percent_off",
        "value": Decimal("20"),
        "valid_from": date(2026, 12, 1),
        "valid_to": date(2026, 12, 31),
        "max_total_uses": 100,
        "per_customer_limit": 1,
        "stackable": False,
        "campaign_id": "CAMP001"
    }


def test_coupon_code_is_valid():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 10, 0,
        Decimal("100"), entered_code="SAVE20"
    )

    assert result["valid"] is True


def test_invalid_coupon_code():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 10, 0,
        Decimal("100"), entered_code="WRONG"
    )

    assert result["valid"] is False
    assert result["reason"] == "invalid coupon code"


def test_coupon_expired():
    result = validate_coupon(
        sample_coupon(), date(2027, 1, 1), 10, 0,
        Decimal("100")
    )

    assert result["valid"] is False
    assert result["reason"] == "expired"


def test_coupon_not_yet_valid():
    result = validate_coupon(
        sample_coupon(), date(2026, 11, 30), 10, 0,
        Decimal("100")
    )

    assert result["valid"] is False
    assert result["reason"] == "expired"


def test_coupon_usage_limit_exhausted():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 100, 0,
        Decimal("100")
    )

    assert result["valid"] is False
    assert result["reason"] == "exhausted"


def test_member_usage_limit_reached():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 10, 1,
        Decimal("100")
    )

    assert result["valid"] is False
    assert result["reason"] == "limit reached"


def test_stacking_violation():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 10, 0,
        Decimal("100"), stacking_violation=True
    )

    assert result["valid"] is False
    assert result["reason"] == "stacking not allowed"


def test_unknown_member_rejected():
    result = validate_coupon(
        sample_coupon(), date(2026, 12, 5), 10, 0,
        Decimal("100"), member_id="M999",
        members=["M001", "M002"]
    )

    assert result["valid"] is False
    assert result["reason"] == "unknown member"


def test_minimum_basket_amount_not_reached():
    coupon = sample_coupon()
    coupon["min_basket"] = Decimal("500")

    result = validate_coupon(
        coupon, date(2026, 12, 5), 10, 0,
        Decimal("300")
    )

    assert result["valid"] is False
    assert result["reason"] == "minimum basket amount not reached"


def test_invalid_coupon_type():
    coupon = sample_coupon()
    coupon["type"] = "unknown"

    result = validate_coupon(
        coupon, date(2026, 12, 5), 10, 0,
        Decimal("100")
    )

    assert result["valid"] is False
    assert result["reason"] == "invalid coupon type"
