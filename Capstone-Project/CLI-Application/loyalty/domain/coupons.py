from loyalty.utils.decorators import log_execution

@log_execution
def validate_coupon(
    coupon,
    basket_total,
    today,
    total_uses=0,
    member_uses=0,
    stacking_allowed=True,
    cheapest_unit_price=0,
    free_units=0
):
    def invalid(reason):
        return {
            "valid": False,
            "discount_inr": 0,
            "reason": reason
        }

    if today < coupon.valid_from or today > coupon.valid_to:
        return invalid("expired")

    if total_uses >= coupon.max_total_uses:
        return invalid("exhausted")

    if member_uses >= coupon.per_customer_limit:
        return invalid("limit reached")

    if not stacking_allowed:
        return invalid("stacking not allowed")

    if coupon.type == "percent_off":
        if not 1 <= coupon.value <= 50:
            return invalid("invalid percentage")

        discount = round(basket_total * coupon.value / 100)
    elif coupon.type == "fixed_off":
        discount = min(coupon.value, basket_total)

    elif coupon.type == "buy_x_get_y":
        discount = cheapest_unit_price * free_units

    else:
        return invalid("invalid coupon type")

    return {
        "valid": True,
        "discount_inr": discount,
        "reason": None
    }
def check_stacking(coupons, points_redemptions=0):
    discount_count = 0
    non_stackable_count = 0

    for coupon in coupons:
        if coupon.type in ["percent_off", "fixed_off"]:
            discount_count += 1

        if not coupon.stackable:
            non_stackable_count += 1

    if discount_count > 1:
        return False

    if non_stackable_count > 1:
        return False

    if points_redemptions > 1 or points_redemptions < 0:
        return False

    return True
def validate_checkout_coupon(
    coupon,
    code,
    member_id,
    members,
    basket_total,
    today,
    minimum_basket=0,
    total_uses=0,
    member_uses=0,
    other_coupons=None,
    points_redemptions=0,
    cheapest_unit_price=0,
    free_units=0
):
    def invalid(reason):
        return {
            "valid": False,
            "discount_inr": 0,
            "reason": reason
        }

    if code != coupon.code:
        return invalid("invalid coupon code")

    if member_id not in members:
        return invalid("invalid member")

    if basket_total < 0 or basket_total < minimum_basket:
        return invalid("minimum basket amount not met")

    if other_coupons is None:
        other_coupons = []

    all_coupons = [coupon] + other_coupons

    stacking_allowed = check_stacking(
        all_coupons, points_redemptions
    )

    return validate_coupon(
        coupon,
        basket_total,
        today,
        total_uses=total_uses,
        member_uses=member_uses,
        stacking_allowed=stacking_allowed,
        cheapest_unit_price=cheapest_unit_price,
        free_units=free_units
    )