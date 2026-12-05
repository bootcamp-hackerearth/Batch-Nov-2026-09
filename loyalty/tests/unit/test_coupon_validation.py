
from datetime import date
from decimal import Decimal

from domain.coupons import validate_coupon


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


def test_percent_off_coupon():
    result = validate_coupon(
        coupon=sample_coupon(),
        today=date(2026, 12, 10),
        total_uses=10,
        member_uses=0,
        basket_total=Decimal("1000")
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("200.00")


def test_fixed_off_coupon():
    coupon = sample_coupon()
    coupon["type"] = "fixed_off"
    coupon["value"] = Decimal("150")

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("150")


def test_fixed_discount_does_not_exceed_basket_total():
    coupon = sample_coupon()
    coupon["type"] = "fixed_off"
    coupon["value"] = Decimal("500")

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        10,
        0,
        Decimal("300")
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("300")


def test_buy_x_get_y_coupon():
    coupon = sample_coupon()
    coupon["type"] = "buy_x_get_y"

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        10,
        0,
        Decimal("1000"),
        cheapest_unit_price=Decimal("50"),
        free_units=2
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("100")


def test_expired_coupon():
    result = validate_coupon(
        sample_coupon(),
        date(2027, 1, 1),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "expired"


def test_coupon_not_yet_valid():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 11, 30),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "expired"


def test_coupon_total_usage_exhausted():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 12, 10),
        100,
        0,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "exhausted"


def test_coupon_member_usage_limit_reached():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 12, 10),
        10,
        1,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "limit reached"


def test_stacking_not_allowed():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 12, 10),
        10,
        0,
        Decimal("1000"),
        stacking_violation=True
    )

    assert result["valid"] is False
    assert result["reason"] == "stacking not allowed"


def test_coupon_valid_on_start_date():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 12, 1),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is True


def test_coupon_valid_on_end_date():
    result = validate_coupon(
        sample_coupon(),
        date(2026, 12, 31),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is True


def test_invalid_coupon_type():
    coupon = sample_coupon()
    coupon["type"] = "invalid_type"

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        10,
        0,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "invalid coupon type"


def test_percent_off_rejects_value_below_one():
    coupon = sample_coupon()
    coupon["value"] = Decimal("0")

    result = validate_coupon(
        coupon, date(2026, 12, 10), 0, 0, Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "percentage value must be between 1 and 50"

def test_percent_off_rejects_value_above_fifty():
    coupon = sample_coupon()
    coupon["value"] = Decimal("51")

    result = validate_coupon(
        coupon, date(2026, 12, 10), 0, 0, Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "percentage value must be between 1 and 50"

def test_percent_off_accepts_value_of_fifty():
    coupon = sample_coupon()
    coupon["value"] = Decimal("50")

    result = validate_coupon(
        coupon, date(2026, 12, 10), 0, 0, Decimal("1000")
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("500.00")

def test_buy_x_get_y_calculates_free_units():
    coupon = sample_coupon()
    coupon["type"] = "buy_x_get_y"
    coupon["buy_x"] = 3
    coupon["get_y"] = 1

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        0,
        0,
        Decimal("1000"),
        cheapest_unit_price=Decimal("50"),
        quantity=6
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("100")

def test_buy_x_get_y_with_insufficient_quantity():
    coupon = sample_coupon()
    coupon["type"] = "buy_x_get_y"
    coupon["buy_x"] = 3
    coupon["get_y"] = 1

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        0,
        0,
        Decimal("1000"),
        cheapest_unit_price=Decimal("50"),
        quantity=2
    )

    assert result["valid"] is True
    assert result["discount"] == Decimal("0")

def test_buy_x_get_y_rejects_invalid_quantities():
    coupon = sample_coupon()
    coupon["type"] = "buy_x_get_y"
    coupon["buy_x"] = 0
    coupon["get_y"] = 1

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        0,
        0,
        Decimal("1000"),
        cheapest_unit_price=Decimal("50"),
        quantity=6
    )

    assert result["valid"] is False
    assert result["reason"] == "buy_x and get_y must be positive integers"