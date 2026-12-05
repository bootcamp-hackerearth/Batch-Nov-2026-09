from datetime import date
from loyalty.config import MIN_BASKET

def validate_coupon(coupon,member_id,coupon_redemptions,basket_total,
    applied_coupons=None,cheapest_unit_price=0):
    """Validates a given coupon 
    Arguments:
        coupon: Coupon
        member_id:str
        coupon_redemptions: list[Coupon_redemption]
        basket_total: float
        applied_coupons: list[Coupon] | None
        cheapest_unit_price: float: Cheapest eligible unit price in INR,
                                    used for buy_x_get_y coupons.

    Returns:
        dict: A dictionary containing:
            - valid (bool): Whether the coupon is valid.
            - discount (int | float): Discount amount in INR.
            - reason (str): Reason for invalidity, if applicable.
    """

    if applied_coupons is None:
        applied_coupons = []

    # Check whether coupon exists
    if coupon is None or coupon.code is None:
        return {"valid": False, "discount": 0,
            "reason": "Invalid coupon"}

    #Check if member is None
    if member_id is None:
        return { "valid": False, "discount": 0,
            "reason": "Invalid member"}

    # Check coupon validity dates (both dates are inclusive)
    today = date.today()
    if today < coupon.valid_from or today > coupon.valid_to:
        return {"valid": False, "discount": 0,
            "reason": "Coupon expired or not yet valid"}
        
    # Check minimum basket amount
    if basket_total < MIN_BASKET:
        return {"valid": False, "discount": 0,
            "reason": "Minimum basket amount not met"}

    # Calculate total coupon usage
    total_uses = sum(1 for redemption in coupon_redemptions
        if redemption.code == coupon.code)

    # Calculate coupon usage by this member
    member_uses = sum(1 for redemption in coupon_redemptions
        if redemption.code == coupon.code and redemption.member_id == member_id)

    # Check total usage limit
    if total_uses >= coupon.max_total_uses:
        return {"valid": False, "discount": 0,
            "reason": "Coupon usage limit exhausted"}

    # Check per-member usage limit
    if member_uses >= coupon.per_customer_limit:
        return {"valid": False, "discount": 0,
            "reason": "Member usage limit reached"}

    # Check stacking rule
    non_stackable_count = 0
    for applied_coupon in applied_coupons:
        if ( applied_coupon.type in ("percent_off", "fixed_off")
            and not applied_coupon.stackable):
            non_stackable_count += 1

    if (coupon.type in ("percent_off", "fixed_off") and not coupon.stackable):
        non_stackable_count += 1

    if non_stackable_count > 1:
        return {"valid": False, "discount": 0,
            "reason": "Only one non-stackable percent_off or fixed_off coupon is allowed"}

    # Calculate discount
    match coupon.type:
        case "percent_off":
            discount = round(basket_total * coupon.value / 100)
        case "fixed_off":
            discount = min(coupon.value, basket_total)
        case "buy_x_get_y":
            discount = cheapest_unit_price * coupon.value["y"]
        case _:
            return {"valid": False, "discount": 0,
                "reason": "Invalid coupon type"}

    return {"valid": True, "discount": discount}

def validate_stacking(applied_coupons, new_coupon=None,
    points_already_redeemed=False, redeeming_points=False):
    """
    Arguments:
        applied_coupons: list[Coupon]
        new_coupon: Coupon | None
        points_already_redeemed: bool
        redeeming_points: bool
    Returns:
        dict: A dictionary containing:
            - valid (bool): Whether the stacking request is valid.
            - reason (str): Validation result or failure reason.
    """
    # Check that points are not redeemed more than once r-5
    if redeeming_points and points_already_redeemed:
        return {"valid": False,
            "reason": "Points redemption already applied"}

    # Count non-stackable percent_off and fixed_off coupons
    non_stackable_count = 0
    for coupon in applied_coupons:
        if (coupon.type in ("percent_off", "fixed_off") and not coupon.stackable):
            non_stackable_count += 1

    # Include the new coupon in the count
    if new_coupon is not None:
        if (new_coupon.type in ("percent_off", "fixed_off")
            and not new_coupon.stackable):
            non_stackable_count += 1

    # Only one non-stackable coupon is allowed
    if non_stackable_count > 1:
        return {
            "valid": False,
            "reason": "Only one non-stackable percent_off or fixed_off coupon is allowed"
        }

    return {
        "valid": True,
        "reason": "Stacking allowed"
    }
