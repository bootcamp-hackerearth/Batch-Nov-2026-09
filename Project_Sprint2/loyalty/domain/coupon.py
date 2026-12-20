from sqlalchemy import func
from loyalty.extensions import db
from loyalty.models import Coupon, CouponRedemption

def coupon_validity_reason(coupon, today):
    """Return a reason if the coupon is outside its validity dates."""
    if today < coupon.valid_from:
        return "Coupon not yet valid"

    if today > coupon.valid_to:
        return "Coupon expired"

    return None


def coupon_usage_reason(coupon, member_id):
    """Check total and per-member redemption limits."""
    total_uses = db.session.query(
        func.count(CouponRedemption.id)
    ).filter(
        CouponRedemption.code == coupon.code
    ).scalar()

    if total_uses >= coupon.max_total_uses:
        return "coupon exhausted"

    member_uses = db.session.query(
        func.count(CouponRedemption.id)
    ).filter(
        CouponRedemption.code == coupon.code,
        CouponRedemption.member_id == member_id
    ).scalar()

    if member_uses >= coupon.per_customer_limit:
        return "limit reached"
    return None

def has_non_stackable_conflict(coupons):
    """Return True if more than one coupon is non-stackable."""
    non_stackable_count = sum(1 for coupon in coupons if not coupon.stackable)
    return non_stackable_count > 1