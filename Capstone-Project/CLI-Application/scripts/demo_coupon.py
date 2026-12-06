
from datetime import date

from loyalty.models import Coupon


coupon = Coupon(
    code="SAVE20",
    coupon_type="percent_off",
    value=20.0,
    valid_from=date(2026, 12, 1),
    valid_to=date(2026, 12, 31),
    max_total_uses=100,
    campaign_id="C001"
)

print("===== COUPON DETAILS =====")

print(f"Coupon Code: {coupon.code}")
print(f"Coupon Type: {coupon.type}")
print(f"Discount Value: {coupon.value}")
print(f"Valid From: {coupon.valid_from}")
print(f"Valid To: {coupon.valid_to}")
print(f"Maximum Total Uses: {coupon.max_total_uses}")
print(f"Per Customer Limit: {coupon.per_customer_limit}")
print(f"Stackable: {coupon.stackable}")
print(f"Campaign ID: {coupon.campaign_id}")
