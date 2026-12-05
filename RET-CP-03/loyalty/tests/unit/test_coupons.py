from datetime import date,datetime
from loyalty.models import Coupon, Coupon_redemption
from loyalty.domain.coupons import validate_coupon

def test_coupon_reuse():
    coupon = Coupon(code="SAVE10", type="percent_off",
        value=10, valid_from=date(2026, 1, 1),
        valid_to=date(2027, 1, 1),max_total_uses=100,
        per_customer_limit=1,stackable=True)

    coupon_redemptions = [Coupon_redemption("CR001","SAVE10","M001","T001",
                                            200,datetime.now())]

    result = validate_coupon(coupon,"M001",coupon_redemptions,2000)
    assert result["valid"] is False
    assert result["reason"] == "Member usage limit reached"
