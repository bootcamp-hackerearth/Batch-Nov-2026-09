from decimal import Decimal


POINT_VALUE_INR = Decimal("0.25")


def get_unredeemed_points(earn_entries, campaign_id, today):
    """
    Generate the available, unexpired points for one campaign.
    """

    for entry in earn_entries:
        if entry.get("entry_type") != "earn":
            continue

        if entry.get("campaign_id") != campaign_id:
            continue

        expires_at = entry.get("expires_at")

        if expires_at is not None and expires_at < today:
            continue

        available_points = (
            entry["points"] - entry.get("used_points", 0)
        )

        if available_points > 0:
            yield available_points


def get_unredeemed_coupon_values(issued_coupons, campaign_id):
    """
    Generate the values of issued coupons that are not redeemed.
    """

    for coupon in issued_coupons:
        if coupon.get("campaign_id") != campaign_id:
            continue

        if coupon.get("redeemed", False):
            continue

        yield Decimal(str(coupon["value"]))


def calculate_campaign_liability(
    campaign,
    earn_entries,
    issued_coupons,
    today
):
    """
    Calculate total liability for a campaign.

    Liability =
    Unredeemed points value + Issued but unredeemed coupon values.
    """

    # Calculate available points using the generator
    unredeemed_points = sum(
        get_unredeemed_points(
            earn_entries,
            campaign.campaign_id,
            today
        )
    )

    # Convert points into rupee value
    points_liability = (
        Decimal(unredeemed_points) * POINT_VALUE_INR
    )

    # Calculate the value of unused issued coupons
    coupon_liability = sum(
        get_unredeemed_coupon_values(
            issued_coupons,
            campaign.campaign_id
        ),
        Decimal("0.00")
    )

    # Calculate total campaign liability
    total_liability = points_liability + coupon_liability

    # Calculate budget usage percentage
    budget = Decimal(str(campaign.budget_inr))

    if budget > 0:
        liability_percentage = (
            total_liability / budget * Decimal("100")
        ).quantize(Decimal("0.01"))
    else:
        liability_percentage = Decimal("0.00")

    # Check whether the alert threshold is reached
    budget_alert = (
        liability_percentage >= campaign.alert_threshold_pct
    )

    return {
        "campaign_id": campaign.campaign_id,
        "unredeemed_points": unredeemed_points,
        "points_liability": points_liability,
        "coupon_liability": coupon_liability,
        "total_liability": total_liability,
        "budget": budget,
        "liability_percentage": liability_percentage,
        "budget_alert": budget_alert
    }