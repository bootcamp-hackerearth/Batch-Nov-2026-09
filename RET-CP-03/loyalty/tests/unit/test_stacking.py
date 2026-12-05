from datetime import date
from loyalty.models import Coupon
from loyalty.domain.coupons import validate_stacking

def test_stacking():
    coupon1 = Coupon(code="SAVE10",type="percent_off",value=10,
                    valid_from=date(2026, 1, 1),valid_to=date(2026, 12, 31),
                    max_total_uses=100,stackable=False)
    coupon2 = Coupon(code="SAVE20",type="percent_off",value=20,
                    valid_from=date(2026, 1, 1),valid_to=date(2026, 12, 31),
                    max_total_uses=100,stackable=False)

    result = validate_stacking(applied_coupons=[coupon1],new_coupon=coupon2)

    assert result["valid"] is False
    assert result["reason"] == (
        "Only one non-stackable percent_off or fixed_off coupon is allowed"
    )