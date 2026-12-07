
from datetime import date
from decimal import Decimal

from loyalty.domain.coupons import (
    BaseCoupon,
    PercentOffCoupon,
    FixedOffCoupon,
    BuyXGetYCoupon,
    validate_coupon
)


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


def test_percent_off_discount():
    coupon = PercentOffCoupon(sample_coupon())

    discount, error = coupon.calculate_discount(
        Decimal("1000"), Decimal("0")
    )

    assert error is None
    assert discount == Decimal("200.00")


def test_fixed_off_discount():
    data = sample_coupon()
    data["type"] = "fixed_off"
    data["value"] = Decimal("500")

    coupon = FixedOffCoupon(data)

    discount, error = coupon.calculate_discount(
        Decimal("300"), Decimal("0")
    )

    assert error is None
    assert discount == Decimal("300")


def test_buy_x_get_y_discount():
    data = sample_coupon()
    data["type"] = "buy_x_get_y"
    data["buy_x"] = 3
    data["get_y"] = 1

    coupon = BuyXGetYCoupon(data)

    discount, error = coupon.calculate_discount(
        Decimal("1000"),
        Decimal("50"),
        quantity=6
    )

    assert error is None
    assert discount == Decimal("100")


def test_buy_x_get_y_with_insufficient_quantity():
    data = sample_coupon()
    data["type"] = "buy_x_get_y"
    data["buy_x"] = 3
    data["get_y"] = 1

    coupon = BuyXGetYCoupon(data)

    discount, error = coupon.calculate_discount(
        Decimal("1000"),
        Decimal("50"),
        quantity=2
    )

    assert error is None
    assert discount == Decimal("0")


def test_invalid_percentage_rejected():
    coupon = sample_coupon()
    coupon["value"] = Decimal("51")

    result = validate_coupon(
        coupon,
        date(2026, 12, 10),
        0,
        0,
        Decimal("1000")
    )

    assert result["valid"] is False
    assert result["reason"] == "percentage value must be between 1 and 50"


def test_coupon_classes_inherit_from_base_coupon():
    assert issubclass(PercentOffCoupon, BaseCoupon)
    assert issubclass(FixedOffCoupon, BaseCoupon)
    assert issubclass(BuyXGetYCoupon, BaseCoupon)
