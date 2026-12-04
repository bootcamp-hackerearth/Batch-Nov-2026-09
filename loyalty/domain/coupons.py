from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime


def validate_coupon(
    coupon,
    redemptions,
    member_id,
    now=None,
    applied_coupons=None
):
    """
    Validate whether a member can use a coupon.

    Args:
        coupon: Coupon object.
        redemptions: List of CouponRedemption objects.
        member_id: Customer using the coupon.
        now: Current datetime.
        applied_coupons: Other Coupon objects already applied.

    Returns:
        True if coupon is valid.

    Raises:
        ValueError if coupon validation fails.
    """

    now = now or datetime.now()
    applied_coupons = applied_coupons or []

    # Step 1: Check whether coupon exists
    if coupon is None:
        raise ValueError("Coupon does not exist")

    # Step 2: Check coupon start date
    if coupon.valid_from is not None and now < coupon.valid_from:
        raise ValueError("Coupon is not yet valid")

    # Step 3: Check coupon expiry date
    if coupon.valid_to is not None and now > coupon.valid_to:
        raise ValueError("Coupon has expired")

    # Step 4: Get all redemptions for this coupon
    coupon_redemptions = [
        redemption for redemption in redemptions
        if redemption.code == coupon.code
    ]

    # Step 5: Check total usage limit
    if coupon.max_total_uses is not None:
        if len(coupon_redemptions) >= coupon.max_total_uses:
            raise ValueError("Coupon usage limit reached")

    # Step 6: Check per-customer usage limit
    customer_redemptions = [
        redemption for redemption in coupon_redemptions
        if redemption.member_id == member_id
    ]

    if coupon.per_customer_limit is not None:
        if len(customer_redemptions) >= coupon.per_customer_limit:
            raise ValueError("Customer coupon usage limit reached")

    # Step 7: Check coupon stackability
    if applied_coupons:
        if not coupon.stackable:
            raise ValueError("Coupon cannot be combined with other coupons")

        for applied in applied_coupons:
            if not applied.stackable:
                raise ValueError("An already applied coupon cannot be combined")

    # Step 8: Coupon is valid
    return True




#coupon discount calculation





def calculate_coupon_discount(coupon, cart_items):
    """
    Calculate discount based on coupon type.

    Supported types:
        1. percent_off
        2. fixed_off
        3. buy_x_get_y

    Args:
        coupon: Coupon object.
        cart_items: List of product dictionaries.

    Returns:
        Discount amount as Decimal (INR).

    Raises:
        ValueError: If coupon or cart data is invalid.
    """

    # Step 1: Validate coupon
    if coupon is None:
        raise ValueError("Coupon does not exist")

    # Step 2: Calculate cart subtotal
    subtotal = Decimal("0")
    items = []

    for item in cart_items:

        try:
            price = Decimal(str(item["price"]))
            quantity = item["quantity"]
        except (KeyError, InvalidOperation, ValueError, TypeError):
            raise ValueError("Invalid cart item")

        if (
            not price.is_finite()
            or price < 0
            or not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            raise ValueError("Invalid item price or quantity")

        subtotal += price * quantity
        items.append((price, quantity))

    # Step 3: Identify coupon type
    coupon_type = coupon.type

    # Step 4: Calculate percentage discount
    if coupon_type == "percent_off":

        try:
            percentage = Decimal(str(coupon.value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid percentage value")

        if not percentage.is_finite() or not Decimal("1") <= percentage <= Decimal("50"):
            raise ValueError("Percentage must be between 1 and 50")

        discount = subtotal * percentage / Decimal("100")

    # Step 5: Calculate fixed discount
    elif coupon_type == "fixed_off":

        try:
            fixed_amount = Decimal(str(coupon.value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid fixed discount value")

        if not fixed_amount.is_finite() or fixed_amount < 0:
            raise ValueError("Fixed discount cannot be negative")

        # Discount cannot exceed subtotal
        discount = min(fixed_amount, subtotal)

    # Step 6: Calculate Buy X Get Y discount
    elif coupon_type == "buy_x_get_y":

        value = coupon.value

        if not isinstance(value, dict):
            raise ValueError(
                "Buy X Get Y value must contain buy and get quantities"
            )

        buy = value.get("buy")
        get = value.get("get")

        if (
            not isinstance(buy, int)
            or isinstance(buy, bool)
            or not isinstance(get, int)
            or isinstance(get, bool)
            or buy <= 0
            or get <= 0
        ):
            raise ValueError("Buy and get quantities must be positive integers")

        # Expand cart into individual product units
        unit_prices = []

        for price, quantity in items:
            unit_prices.extend([price] * quantity)

        # Calculate complete Buy X + Get Y groups
        group_size = buy + get
        free_units = (len(unit_prices) // group_size) * get

        # Cheapest units are free
        unit_prices.sort()

        discount = sum(
            unit_prices[:free_units],
            Decimal("0")
        )

    else:
        raise ValueError("Unsupported coupon type")

    # Step 7: Round discount to two decimal places
    discount = discount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    # Step 8: Return discount
    return discount