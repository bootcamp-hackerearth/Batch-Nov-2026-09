
from datetime import date

from loyalty.models import (
    Campaign,
    CouponRedemption,
    CouponRedemptionStore
)


campaign = Campaign(
    campaign_id="C001",
    budget_inr=100000.0,
    start_date=date(2026, 12, 1),
    end_date=date(2026, 12, 31)
)

print("===== CAMPAIGN DETAILS =====")

print(f"Campaign ID: {campaign.campaign_id}")
print(f"Budget: INR {campaign.budget_inr:.2f}")
print(f"Alert Threshold: {campaign.alert_threshold_pct}%")
print(f"Start Date: {campaign.start_date}")
print(f"End Date: {campaign.end_date}")


store = CouponRedemptionStore()

redemption1 = CouponRedemption(
    id="R001",
    code="SAVE20",
    member_id="M001",
    txn_id="TXN001",
    value_applied=50.0
)

redemption2 = CouponRedemption(
    id="R002",
    code="SAVE20",
    member_id="M002",
    txn_id="TXN002",
    value_applied=100.0
)

store.add(redemption1)
store.add(redemption2)

print("\n===== COUPON REDEMPTIONS =====")

for record in store.get_all():
    print(f"Redemption ID: {record.id}")
    print(f"Coupon Code: {record.code}")
    print(f"Member ID: {record.member_id}")
    print(f"Transaction ID: {record.txn_id}")
    print(f"Discount: INR {record.value_applied:.2f}")
    print(f"Redeemed At: {record.redeemed_at}")
    print("-" * 35)


print("\n===== DUPLICATE CHECK =====")

duplicate = CouponRedemption(
    id="R003",
    code="SAVE20",
    member_id="M001",
    txn_id="TXN001",
    value_applied=50.0
)

try:
    store.add(duplicate)

except ValueError as error:
    print(f"Duplicate rejected: {error}")

print(f"Total Stored Redemptions: {len(store.get_all())}")
