
from loyalty.domain.coupons import validate_coupon_stacking


def test_main_coupon_with_stackable_coupon_allowed():
    coupons = [
        {"type": "percent_off", "stackable": False},
        {"type": "buy_x_get_y", "stackable": True}
    ]

    result = validate_coupon_stacking(coupons)

    assert result["valid"] is True


def test_multiple_stackable_coupons_allowed():
    coupons = [
        {"type": "buy_x_get_y", "stackable": True},
        {"type": "buy_x_get_y", "stackable": True}
    ]

    result = validate_coupon_stacking(coupons)

    assert result["valid"] is True


def test_two_main_coupons_not_allowed():
    coupons = [
        {"type": "percent_off", "stackable": False},
        {"type": "fixed_off", "stackable": False}
    ]

    result = validate_coupon_stacking(coupons)

    assert result["valid"] is False
    assert result["reason"] == (
        "Only one percent_off or fixed_off coupon is allowed"
    )


def test_non_stackable_additional_coupon_not_allowed():
    coupons = [
        {"type": "percent_off", "stackable": False},
        {"type": "buy_x_get_y", "stackable": False}
    ]

    result = validate_coupon_stacking(coupons)

    assert result["valid"] is False
    assert result["reason"] == "Additional coupons must be stackable"


def test_only_one_points_redemption_allowed():
    coupons = [
        {"type": "percent_off", "stackable": False}
    ]

    result = validate_coupon_stacking(
        coupons,
        points_redemption_count=2
    )

    assert result["valid"] is False
    assert result["reason"] == "Only one points redemption is allowed"


def test_one_points_redemption_allowed():
    coupons = [
        {"type": "percent_off", "stackable": False}
    ]

    result = validate_coupon_stacking(
        coupons,
        points_redemption_count=1
    )

    assert result["valid"] is True
