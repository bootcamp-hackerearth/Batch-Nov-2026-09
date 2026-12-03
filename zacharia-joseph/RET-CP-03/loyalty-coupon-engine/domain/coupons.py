from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from domain.models import Coupon, CouponRedemption


def validate_coupon(
    coupon: Coupon,
    member_id: UUID,
    basket_total_inr: Decimal,
    items: List[Dict],
    other_coupons: List[Coupon],
    existing_redemptions: List[CouponRedemption],
    today: Optional[date] = None,
) -> Tuple[bool, Decimal, Optional[str]]:
    """
    Pure function implementing TDD Section 15: Coupon validation (F-06).
    Returns: (valid, discount_inr, reason)
    """
    current_date = today or date.today()

    # 1. Date validity (inclusive of valid_from and valid_to)
    if current_date < coupon.valid_from or current_date > coupon.valid_to:
        return False, Decimal("0.00"), "expired"

    # 2. Total usage limit
    coupon_redemptions = [r for r in existing_redemptions if r.code == coupon.code]
    if len(coupon_redemptions) >= coupon.max_total_uses:
        return False, Decimal("0.00"), "exhausted"

    # 3. Per-customer usage limit
    member_uses = sum(1 for r in coupon_redemptions if r.member_id == member_id)
    if member_uses >= coupon.per_customer_limit:
        return False, Decimal("0.00"), "limit reached"

    # 4. Stacking rule (R-05): at most one non-stackable coupon per transaction
    if not coupon.stackable and any(not c.stackable for c in other_coupons):
        return False, Decimal("0.00"), "stacking not allowed"

    # 5. Calculate discount based on coupon type
    if coupon.type == "percent_off":
        discount = (basket_total_inr * coupon.value / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    elif coupon.type == "fixed_off":
        discount = min(coupon.value, basket_total_inr).quantize(Decimal("0.01"))
    elif coupon.type == "buy_x_get_y":
        if not items:
            return False, Decimal("0.00"), "empty basket"
        cheapest_unit_price = min(Decimal(str(item["unit_price"])) for item in items)
        free_units = int(coupon.value)
        discount = (cheapest_unit_price * free_units).quantize(Decimal("0.01"))
    else:
        return False, Decimal("0.00"), "invalid coupon type"

    return True, discount, None


if __name__ == "__main__":
    from uuid import uuid4

    m_id = uuid4()
    c1 = Coupon(
        code="SAVE10",
        type="percent_off",
        value=Decimal("10"),
        valid_from=date(2026, 1, 1),
        valid_to=date(2026, 12, 31),
        max_total_uses=100,
        per_customer_limit=1,
        stackable=False,
    )
    print(validate_coupon(c1, m_id, Decimal("1000.00"), [], [], []))
    # Expected: (True, Decimal('100.00'), None)