from decimal import Decimal, ROUND_HALF_UP


MONEY_COUPON_TYPES = (
    "percent_off",
    "fixed_off"
)


# Calculate the discount amount
def calculate_discount(coupon, basket_total, items):

    basket_total = Decimal(str(basket_total))

    value = Decimal(str(coupon.value))

    discount = Decimal("0.00")

    # Percentage discount
    if coupon.type == "percent_off":

        discount = basket_total * value / Decimal("100")

    # Fixed discount
    elif coupon.type == "fixed_off":

        discount = value

    # Buy X Get Y
    elif coupon.type == "buy_x_get_y":

        total_quantity = sum(
            item["qty"] for item in items
        )

        group_size = coupon.buy_qty + coupon.get_qty

        number_of_groups = total_quantity // group_size

        free_quantity = (
            number_of_groups * coupon.get_qty
        )

        # Sort products from cheapest to costliest
        sorted_items = sorted(
            items,
            key=lambda item: Decimal(
                str(item["unit_price"])
            )
        )

        # Give the cheapest eligible units for free
        for item in sorted_items:

            if free_quantity == 0:
                break

            free_units = min(
                item["qty"],
                free_quantity
            )

            unit_price = Decimal(
                str(item["unit_price"])
            )

            discount += free_units * unit_price

            free_quantity -= free_units

    else:

        raise ValueError("Unsupported coupon type")

    # Discount cannot exceed the basket amount
    discount = min(discount, basket_total)

    return discount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# Check coupon stacking rules
def is_stacking_allowed(coupons):

    codes = [
        coupon.code.casefold()
        for coupon in coupons
    ]

    # Same coupon cannot be stacked twice
    if len(codes) != len(set(codes)):
        return False

    monetary_coupons = sum(

        coupon.type in MONEY_COUPON_TYPES

        for coupon in coupons
    )

    non_stackable_coupons = sum(

        not coupon.stackable

        for coupon in coupons
    )

    # Maximum one percentage or fixed coupon
    if monetary_coupons > 1:
        return False

    # Maximum one non-stackable coupon
    if non_stackable_coupons > 1:
        return False

    return True


# Check individual coupon eligibility
def get_rejection_reason(
    coupon,
    today,
    basket_total,
    total_uses,
    member_uses,
    items
):

    if today < coupon.valid_from:

        return "coupon not yet active"

    if today > coupon.valid_to:

        return "coupon expired"

    if total_uses >= coupon.max_total_uses:

        return "limit reached"

    if member_uses >= coupon.per_customer_limit:

        return "limit reached"

    if basket_total < coupon.min_basket_inr:

        return "minimum basket not met"

    if coupon.type == "buy_x_get_y":

        total_quantity = sum(
            item["qty"] for item in items
        )

        required_quantity = (
            coupon.buy_qty + coupon.get_qty
        )

        if total_quantity < required_quantity:

            return "insufficient item quantity"

    return None