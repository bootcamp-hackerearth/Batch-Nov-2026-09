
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
