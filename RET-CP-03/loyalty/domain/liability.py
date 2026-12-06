from loyalty.config import POINT_VALUE_INR, ALERT_THRESHOLD_PCT

def calculate_campaign_liability(campaign,
    points_ledger, issued_coupons, coupon_redemptions):
    campaign_id = campaign.campaign_id
    campaign_budget=campaign.budget_inr
    # Get earn entries belonging to this campaign
    earn_entries = [entry for entry in points_ledger
        if entry.entry_type == "earn"
        and entry.campaign_id == campaign_id]

    #rack remaining points for each earn entry
    remaining_points = {entry.entry_id: entry.points
        for entry in earn_entries}

    #Process ledger entries chronologically
    ledger_entries = sorted(points_ledger,
        key=lambda entry: entry.created_at)

    for entry in ledger_entries:
        # Process point redemptions using FIFO
        if entry.entry_type == "redeem" and entry.points < 0:
            points_to_consume = abs(entry.points)

            eligible_earns = [earn for earn in earn_entries
                if earn.created_at <= entry.created_at
                and (earn.expires_at is None
                    or earn.expires_at > entry.created_at.date())
            ]

            eligible_earns.sort(key=lambda earn: earn.created_at)
            for earn in eligible_earns:
                if points_to_consume <= 0:
                    break

                available = remaining_points[earn.entry_id]
                if available > 0:
                    used = min(available, points_to_consume)
                    remaining_points[earn.entry_id] -= used
                    points_to_consume -= used

        # Process expired points
        elif entry.entry_type=="expire" and entry.points<0:
            original_entry_id = entry.source_ref
            if original_entry_id in remaining_points:
                expired_points = abs(entry.points)

                remaining_points[original_entry_id] = max(0,
                    remaining_points[original_entry_id] - expired_points)

    #Calculate outstanding points liability
    outstanding_points = sum(remaining_points.values())
    points_liability = (outstanding_points * POINT_VALUE_INR)

    #Identify redeemed coupon codes
    redeemed_coupon_codes = {redemption.code
        for redemption in coupon_redemptions}

    #Calculate liability for unredeemed fixed_off coupons
    coupon_liability = 0
    for coupon in issued_coupons:
        if coupon.campaign_id != campaign_id:
            continue
        if coupon.code in redeemed_coupon_codes:
            continue
        if coupon.type == "fixed_off":
            coupon_liability += coupon.value

    #Calculate total campaign liability
    total_liability = points_liability + coupon_liability
    #8.trigger alert if needed R-8 task 15
    alert_threshold = ALERT_THRESHOLD_PCT
    alert_amount = campaign_budget* alert_threshold / 100
    alert_triggered = total_liability >= alert_amount

    return {
        "campaign_id": campaign_id,
        "outstanding_points": outstanding_points,
        "points_liability": round(points_liability, 2),
        "coupon_liability": round(coupon_liability, 2),
        "total_liability": round(total_liability, 2),
        "alert_triggered": alert_triggered
    }


if __name__ == "__main__":
    from datetime import date, datetime
    from loyalty.models import Campaign, PointsLedger, Coupon

    campaign = Campaign(campaign_id="C001",budget_inr=10000,start_date=date(2026, 1, 1),
                        end_date=date(2026, 12, 31))

    points_ledger = [
        PointsLedger("E001", "M001", "earn", 1000, "T001",campaign_id="C001",
                    created_at=datetime(2026, 1, 1)),
        PointsLedger("R001", "M001", "redeem", -200, "E001",
                    created_at=datetime(2026, 2, 1))]

    issued_coupons = [
        Coupon(code="SAVE100", type="fixed_off", value=100,valid_from=date(2026, 1, 1),
               valid_to=date(2026, 12, 31), max_total_uses=100,per_customer_limit=1,
            stackable=True)]
    issued_coupons[0].campaign_id = "C001"
    coupon_redemptions = []

    result = calculate_campaign_liability(campaign, points_ledger,issued_coupons,
                                        coupon_redemptions)
    print("\n--- Campaign Liability Report ---")
    for key, value in result.items():
        print(f"{key}: {value}")

