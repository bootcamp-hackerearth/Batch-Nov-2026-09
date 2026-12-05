from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime



from datetime import datetime, date
from decimal import Decimal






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





def validate_stacking(coupons, points_redemptions=0):
    """
    Validate coupon stacking rules for one transaction.

    Args:
        coupons: List of Coupon objects applied to transaction.
        points_redemptions: Number of points redemptions in transaction.
    Returns:
        True if stacking rules are satisfied.
    Raises:
        ValueError if stacking rules are violated.
    """
    # Step 1: Validate points redemption count
    if (
        not isinstance(points_redemptions, int)
        or isinstance(points_redemptions, bool)
        or points_redemptions < 0
    ):
        raise ValueError("Invalid points redemption count")

    if points_redemptions > 1:
        raise ValueError("Only one points redemption is allowed")

    # Step 2: Check maximum one percent_off or fixed_off coupon
    discount_coupons = [
        coupon for coupon in coupons
        if coupon.type in ("percent_off", "fixed_off")
    ]
    if len(discount_coupons) > 1:
        raise ValueError(
            "Only one percent_off or fixed_off coupon is allowed"
        )
    # Step 3: Count non-stackable coupons
    non_stackable = [
        coupon for coupon in coupons
        if not coupon.stackable
    ]
    # Step 4: Reject two or more non-stackable coupons
    if len(non_stackable) > 1:
        raise ValueError(
            "Two non-stackable coupons cannot be used together"
        )
    # Step 5: Stacking is valid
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
    Validate coupon and calculate its discount.

    Args:
        code: Coupon code entered by customer.
        coupons: List of available Coupon objects.
        redemptions: List of CouponRedemption objects.
        member_id: Customer using the coupon.
        cart_items: Purchased items.
        now: Current datetime.
        applied_coupons: Other coupons already applied.
        minimum_basket: Minimum cart amount required.
        points_redemptions: Number of points redemptions in transaction.

    Returns:
        Discount amount as Decimal (INR).

    Raises:
        ValueError: If coupon validation fails.
    """

    now = now or datetime.now()
    applied_coupons = applied_coupons or []

    # Step 1: Validate coupon code
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Coupon code is required")

    # Step 2: Find coupon by code
    coupon = next(
        (
            item for item in coupons
            if item.code == code.strip()
        ),
        None
    )

    if coupon is None:
        raise ValueError("Invalid coupon code")

    # Step 3: Validate member
    if member_id is None or not str(member_id).strip():
        raise ValueError("Invalid member")

    # Step 4: Validate date range
    today = now.date() if isinstance(now, datetime) else now

    if coupon.valid_from is not None:
        valid_from = (
            coupon.valid_from.date()
            if isinstance(coupon.valid_from, datetime)
            else coupon.valid_from
        )

        if today < valid_from:
            raise ValueError("Coupon is not yet valid")

    if coupon.valid_to is not None:
        valid_to = (
            coupon.valid_to.date()
            if isinstance(coupon.valid_to, datetime)
            else coupon.valid_to
        )

        if today > valid_to:
            raise ValueError("Coupon has expired")

    # Step 5: Get all redemptions for this coupon
    coupon_redemptions = [
        redemption for redemption in redemptions
        if redemption.code == coupon.code
    ]

    # Step 6: Check total usage limit
    if coupon.max_total_uses is not None:

        if coupon.max_total_uses < 0:
            raise ValueError("Invalid coupon usage limit")

        if len(coupon_redemptions) >= coupon.max_total_uses:
            raise ValueError("Coupon total usage limit reached")

    # Step 7: Check per-customer usage limit
    customer_redemptions = [
        redemption for redemption in coupon_redemptions
        if redemption.member_id == member_id
    ]

    customer_limit = (
        1 if coupon.per_customer_limit is None
        else coupon.per_customer_limit
    )

    if (
        not isinstance(customer_limit, int)
        or isinstance(customer_limit, bool)
        or customer_limit < 0
    ):
        raise ValueError("Invalid customer usage limit")

    if len(customer_redemptions) >= customer_limit:
        raise ValueError("Customer usage limit reached")

    # Step 8: Calculate cart subtotal
    subtotal = Decimal("0")

    for item in cart_items:
        price = Decimal(str(item["price"]))
        quantity = item["quantity"]

        if (
            not price.is_finite()
            or price < 0
            or not isinstance(quantity, int)
            or isinstance(quantity, bool)
            or quantity <= 0
        ):
            raise ValueError("Invalid cart item")

        subtotal += price * quantity
    # Step 9: Validate minimum basket
    minimum_basket = Decimal(str(minimum_basket))

    if not minimum_basket.is_finite() or minimum_basket < 0:
        raise ValueError("Invalid minimum basket amount")

    if subtotal < minimum_basket:
        raise ValueError(
            f"Minimum basket amount is INR {minimum_basket}"
        )

    # Step 10: Validate stacking
    all_coupons = applied_coupons + [coupon]

    if any(item.code == coupon.code for item in applied_coupons):
        raise ValueError("Coupon already applied to this transaction")

    validate_stacking(
        all_coupons,
        points_redemptions
    )
    # Step 11: Calculate discount
    discount = calculate_coupon_discount(coupon, cart_items)
    # Step 12: Return discount amount
    return discount
