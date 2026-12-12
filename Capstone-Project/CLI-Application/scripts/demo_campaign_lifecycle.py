from datetime import date

from loyalty.models.campaign import Campaign


campaign = Campaign.create(
    campaign_id="C001",
    budget_inr=100000,
    start_date=date(2026, 12, 1),
    end_date=date(2026, 12, 31)
)


print("===== CAMPAIGN LIFECYCLE =====")

print("\nInitial Campaign:")
print(campaign)


print("\n===== START CAMPAIGN =====")

campaign.update_status(date(2026, 12, 1))

print("Status:", campaign.status)


print("\n===== LIABILITY REPORT =====")

report = campaign.liability_report(
    unredeemed_points=200000,
    unredeemed_coupon_value=30000
)

print("Budget: Rs.", report["budget_inr"])
print("Points Value: Rs.", report["points_value"])
print("Coupon Value: Rs.", report["coupon_value"])
print("Liability: Rs.", report["liability_inr"])
print("Budget Used:", report["percent_used"], "%")
print("Alert:", report["alert"])


print("\n===== CLOSE CAMPAIGN =====")

campaign.update_status(
    date(2026, 12, 31),
    unredeemed_points=200000,
    unredeemed_coupon_value=30000
)

print("Status:", campaign.status)


print("\n===== VERIFY FROZEN LIABILITY =====")

report = campaign.liability_report(
    unredeemed_points=300000,
    unredeemed_coupon_value=50000
)

print("Frozen Liability: Rs.", report["liability_inr"])
print("Alert:", report["alert"])


print("\n===== TRY TO REOPEN CAMPAIGN =====")

campaign.update_status(date(2026, 12, 15))

print("Status:", campaign.status)