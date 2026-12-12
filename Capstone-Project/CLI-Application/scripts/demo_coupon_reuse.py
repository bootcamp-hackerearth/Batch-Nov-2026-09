from datetime import date, timedelta

from loyalty.models.coupon import PercentageCoupon
from loyalty.models.coupon_redemption import (
    CouponRedemptionStore
)


today = date.today()

coupon = PercentageCoupon(
    "SAVE20",
    20,
    today,
    today + timedelta(days=30),
    100,
    "C001",
    per_customer_limit=1
)

store = CouponRedemptionStore()


print("===== COUPON REUSE DEMONSTRATION =====")

print("\nCoupon Code:", coupon.code)
print("Customer Limit:", coupon.per_customer_limit)


print("\n===== FIRST TRANSACTION =====")

first = store.redeem(
    coupon,
    "M001",
    "TXN001",
    1000,
    today
)

print("Valid:", first["valid"])
print("Discount: Rs.", first["discount_inr"])
print("Reason:", first["reason"])

print(
    "Member Usage:",
    store.member_uses("SAVE20", "M001")
)


print("\n===== SECOND TRANSACTION =====")

second = store.redeem(
    coupon,
    "M001",
    "TXN002",
    1000,
    today
)

print("Valid:", second["valid"])
print("Discount: Rs.", second["discount_inr"])
print("Reason:", second["reason"])


print("\n===== ANOTHER MEMBER =====")

third = store.redeem(
    coupon,
    "M002",
    "TXN003",
    1000,
    today
)

print("Valid:", third["valid"])
print("Discount: Rs.", third["discount_inr"])


print("\n===== USAGE REPORT =====")

print("Total Coupon Uses:", store.total_uses("SAVE20"))

print(
    "M001 Usage:",
    store.member_uses("SAVE20", "M001")
)

print(
    "M002 Usage:",
    store.member_uses("SAVE20", "M002")
)


print("\n===== REDEMPTION HISTORY =====")

for record in store.get_all():
    print(record)