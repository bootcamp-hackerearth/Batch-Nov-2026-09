
from decimal import Decimal


def validate_coupon(
    coupon,
    today,
    total_uses,
    member_uses,
    basket_total,
    stacking_violation=False,
    cheapest_unit_price=Decimal("0"),
    free_units=None,
    quantity=0
):
    """
    Validate a coupon and calculate its discount.
    The function does not modify the coupon or usage data.
    """

    basket_total = Decimal(str(basket_total))
    coupon_value = Decimal(str(coupon["value"]))
    cheapest_unit_price = Decimal(str(cheapest_unit_price))

    # Check coupon validity dates
    if today < coupon["valid_from"] or today > coupon["valid_to"]:
        return {"valid": False, "reason": "expired"}

    # Check total usage limit
    if total_uses >= coupon["max_total_uses"]:
        return {"valid": False, "reason": "exhausted"}

    # Check member usage limit
    if member_uses >= coupon["per_customer_limit"]:
        return {"valid": False, "reason": "limit reached"}

    # Check stacking rule
    if stacking_violation:
        return {"valid": False, "reason": "stacking not allowed"}

    # Calculate discount
    if coupon["type"] == "percent_off":

        if not Decimal("1") <= coupon_value <= Decimal("50"):
            return {
                "valid": False,
                "reason": "percentage value must be between 1 and 50"
            }

        discount = (
            basket_total * coupon_value / Decimal("100")
        ).quantize(Decimal("0.01"))

    elif coupon["type"] == "fixed_off":

        if coupon_value <= 0:
            return {
                "valid": False,
                "reason": "fixed discount must be greater than zero"
            }

        discount = min(coupon_value, basket_total)

    elif coupon["type"] == "buy_x_get_y":

        buy_x = coupon.get("buy_x")
        get_y = coupon.get("get_y")

        # Support the earlier free_units input for existing tests
        if buy_x is None or get_y is None:
            if free_units is None or free_units < 0:
                return {
                    "valid": False,
                    "reason": "buy_x and get_y are required"
                }

            calculated_free_units = free_units

        else:
            if (
                not isinstance(buy_x, int)
                or isinstance(buy_x, bool)
                or not isinstance(get_y, int)
                or isinstance(get_y, bool)
                or buy_x <= 0
                or get_y <= 0
            ):
                return {
                    "valid": False,
                    "reason": "buy_x and get_y must be positive integers"
                }

            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 0:
                return {
                    "valid": False,
                    "reason": "quantity must be a non-negative integer"
                }

            calculated_free_units = (quantity // buy_x) * get_y

        discount = cheapest_unit_price * calculated_free_units
        discount = min(discount, basket_total)

    else:
        return {"valid": False, "reason": "invalid coupon type"}

    return {
        "valid": True,
        "discount": discount
    }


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
