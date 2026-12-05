
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def get_subtotal(cart_items):
    """Calculate the cart subtotal."""

    subtotal = Decimal("0")

    for item in cart_items:
        try:
            price = Decimal(str(item["price"]))
            quantity = item["quantity"]
        except (KeyError, TypeError, InvalidOperation, ValueError):
            raise ValueError("Invalid cart item")

        if not price.is_finite() or price < 0:
            raise ValueError("Invalid item price")

        if (
            not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            raise ValueError("Quantity must be a positive integer")

        subtotal += price * quantity

    return subtotal


def calculate_coupon_discount(coupon, cart_items):
    """
    F-04: Calculate coupon discount.

    Supported types:
    - percent_off
    - fixed_off
    - buy_x_get_y
    """

    subtotal = get_subtotal(cart_items)

    if coupon.type == "percent_off":

        try:
            percentage = Decimal(str(coupon.value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid percentage value")

        if not percentage.is_finite() or not 0 < percentage <= 50:
            raise ValueError("Percentage must be between 0 and 50")

        discount = subtotal * percentage / Decimal("100")

    elif coupon.type == "fixed_off":

        try:
            fixed_discount = Decimal(str(coupon.value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid fixed discount")

        if not fixed_discount.is_finite() or fixed_discount < 0:
            raise ValueError("Fixed discount cannot be negative")

        discount = min(fixed_discount, subtotal)

    elif coupon.type == "buy_x_get_y":

        if not isinstance(coupon.value, dict):
            raise ValueError("Buy X Get Y value must be a dictionary")

        buy = coupon.value.get("buy")
        get = coupon.value.get("get")

        if (
            not isinstance(buy, int)
            or isinstance(buy, bool)
            or not isinstance(get, int)
            or isinstance(get, bool)
            or buy <= 0
            or get <= 0
        ):
            raise ValueError("Buy and get must be positive integers")

        prices = []

        for item in cart_items:
            price = Decimal(str(item["price"]))
            quantity = item["quantity"]

            prices.extend([price] * quantity)

        free_items = (len(prices) // (buy + get)) * get

        prices.sort()

        discount = sum(
            prices[:free_items],
            Decimal("0")
        )

    else:
        raise ValueError("Unsupported coupon type")

    return discount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def validate_stacking(coupons, points_redemptions=0):
    """
    R-05:
    - At most one non-stackable coupon.
    - At most one points redemption.
    - At most one percent_off or fixed_off coupon.
    """

    if (
        not isinstance(points_redemptions, int)
        or isinstance(points_redemptions, bool)
        or points_redemptions < 0
    ):
        raise ValueError("Invalid points redemption count")

    if points_redemptions > 1:
        raise ValueError("Only one points redemption is allowed")

    discount_coupons = [
        coupon for coupon in coupons
        if coupon.type in ("percent_off", "fixed_off")
    ]

    if len(discount_coupons) > 1:
        raise ValueError(
            "Only one percent_off or fixed_off coupon is allowed"
        )

    non_stackable = [
        coupon for coupon in coupons
        if not coupon.stackable
    ]

    if len(non_stackable) > 1:
        raise ValueError(
            "Two non-stackable coupons cannot be used together"
        )

    return True


def validate_coupon_date(coupon, today=None):
    """
    R-06: valid_from and valid_to are inclusive.
    """

    today = today or date.today()

    if isinstance(today, datetime):
        today = today.date()

    valid_from = coupon.valid_from
    valid_to = coupon.valid_to

    if isinstance(valid_from, datetime):
        valid_from = valid_from.date()

    if isinstance(valid_to, datetime):
        valid_to = valid_to.date()

    if valid_from and today < valid_from:
        raise ValueError("Coupon is not yet valid")

    if valid_to and today > valid_to:
        raise ValueError("Coupon has expired")

    return True


def validate_coupon(
    code,
    coupons,
    redemptions,
    member_id,
    cart_items,
    now=None,
    applied_coupons=None,
    minimum_basket=0,
    points_redemptions=0
):
    """
    Validate coupon before applying it.

    Returns the calculated discount amount.
    """

    if not isinstance(code, str) or not code.strip():
        raise ValueError("Invalid coupon code")

    if member_id is None or not str(member_id).strip():
        raise ValueError("Invalid member ID")

    coupon = next(
        (
            item for item in coupons
            if item.code == code.strip()
        ),
        None
    )

    if coupon is None:
        raise ValueError("Coupon not found")

    now = now or datetime.now()

    if isinstance(now, datetime):
        today = now.date()
    else:
        today = now

    validate_coupon_date(coupon, today)

    coupon_redemptions = [
        redemption for redemption in redemptions
        if redemption.code == coupon.code
    ]

    if coupon.max_total_uses is not None:
        if len(coupon_redemptions) >= coupon.max_total_uses:
            raise ValueError("Coupon usage limit reached")

    customer_redemptions = [
        redemption for redemption in coupon_redemptions
        if str(redemption.member_id) == str(member_id)
    ]

    if len(customer_redemptions) >= coupon.per_customer_limit:
        raise ValueError("Customer coupon usage limit reached")

    subtotal = get_subtotal(cart_items)

    try:
        minimum_basket = Decimal(str(minimum_basket))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid minimum basket amount")

    if not minimum_basket.is_finite() or minimum_basket < 0:
        raise ValueError("Minimum basket cannot be negative")

    if subtotal < minimum_basket:
        raise ValueError("Minimum basket amount not reached")

    applied_coupons = applied_coupons or []

    all_coupons = applied_coupons + [coupon]

    validate_stacking(
        all_coupons,
        points_redemptions
    )

    return calculate_coupon_discount(coupon, cart_items)
