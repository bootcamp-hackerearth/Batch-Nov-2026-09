
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

POINT_VALUE = Decimal("0.25")
EXPIRY_DAYS = 365


def calculate_unredeemed_points(campaign_id, ledger, now=None):
    """
    Calculate unredeemed points attributed to a campaign.

    Redemptions are allocated FIFO across all campaign earn entries
    for the member, so a redemption is not counted independently
    against multiple campaigns.
    """

    now = now or datetime.now()

    available = {}

    # Collect all positive earn entries.
    for entry in ledger:

        if entry.entry_type != "earn" or entry.points <= 0:
            continue

        expiry_date = (
            entry.expires_at
            or entry.created_at + timedelta(days=EXPIRY_DAYS)
        )

        available[entry.entry_id] = {
            "entry": entry,
            "remaining": entry.points,
            "expires_at": expiry_date
        }

    # Process redemption and expiry entries chronologically.
    movements = sorted(
        [
            entry for entry in ledger
            if entry.entry_type in ("redeem", "expire")
            and entry.points < 0
        ],
        key=lambda entry: entry.created_at
    )

    for movement in movements:

        if movement.entry_type == "expire":

            for item in available.values():

                if str(item["entry"].entry_id) == str(movement.source_ref):

                    item["remaining"] = max(
                        0,
                        item["remaining"] + movement.points
                    )

                    break

        elif movement.entry_type == "redeem":

            points_to_redeem = abs(movement.points)

            eligible = sorted(
                [
                    item for item in available.values()
                    if item["entry"].member_id == movement.member_id
                    and item["entry"].created_at <= movement.created_at
                    and item["expires_at"] > movement.created_at
                    and item["remaining"] > 0
                ],
                key=lambda item: item["entry"].created_at
            )

            for item in eligible:

                used = min(
                    item["remaining"],
                    points_to_redeem
                )

                item["remaining"] -= used
                points_to_redeem -= used

                if points_to_redeem == 0:
                    break

    # Count only points belonging to the requested campaign.
    # Exclude points that have expired even if an expiry entry
    # has not yet been created.
    remaining_points = sum(
        item["remaining"]
        for item in available.values()
        if item["entry"].campaign_id == campaign_id
        and item["expires_at"] > now
    )

    return remaining_points


def calculate_points_liability(campaign_id, ledger, now=None):
    """Calculate monetary liability from unredeemed points."""

    remaining_points = calculate_unredeemed_points(
        campaign_id,
        ledger,
        now
    )

    return Decimal(remaining_points) * POINT_VALUE


def calculate_coupon_liability(
    campaign_id,
    issued_coupons,
    redemptions
):
    """
    Calculate outstanding liability from issued coupons.

    Current Coupon model supports reliable calculation only
    for fixed_off coupons.
    """

    issued_value = Decimal("0")

    campaign_coupons = [
        coupon for coupon in issued_coupons
        if coupon.campaign_id == campaign_id
    ]

    campaign_codes = {
        coupon.code for coupon in campaign_coupons
    }

    for coupon in campaign_coupons:

        if coupon.type != "fixed_off":
            raise ValueError(
                "Only fixed_off coupon liability can be calculated "
                "from the current coupon model"
            )

        try:
            value = Decimal(str(coupon.value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid coupon value")

        if not value.is_finite() or value < 0:
            raise ValueError("Invalid coupon value")

        issued_value += value

    redeemed_value = Decimal("0")

    for redemption in redemptions:

        if redemption.code in campaign_codes:

            try:
                value = Decimal(str(redemption.value_applied))
            except (InvalidOperation, ValueError):
                raise ValueError("Invalid redemption value")

            if not value.is_finite() or value < 0:
                raise ValueError("Invalid redemption value")

            redeemed_value += value

    return max(
        Decimal("0"),
        issued_value - redeemed_value
    )


def calculate_campaign_liability(
    campaign_id,
    ledger,
    issued_coupons,
    redemptions,
    now=None
):
    """Calculate total campaign liability."""

    points_liability = calculate_points_liability(
        campaign_id,
        ledger,
        now
    )

    coupon_liability = calculate_coupon_liability(
        campaign_id,
        issued_coupons,
        redemptions
    )

    return points_liability + coupon_liability


def calculate_budget_usage(liability, campaign):
    """
    R-07: Alert when liability reaches or exceeds
    the campaign's configured budget threshold.
    """

    try:
        liability = Decimal(str(liability))
        budget = Decimal(str(campaign.budget_inr))
        threshold = Decimal(str(campaign.alert_threshold_pct))

    except (InvalidOperation, ValueError):
        raise ValueError("Invalid budget or liability value")

    if not all(
        value.is_finite()
        for value in (liability, budget, threshold)
    ):
        raise ValueError("Values must be finite")

    if budget <= 0:
        raise ValueError("Budget must be greater than zero")

    if liability < 0:
        raise ValueError("Liability cannot be negative")

    if not 0 <= threshold <= 100:
        raise ValueError("Invalid alert threshold")

    usage_percentage = (liability / budget) * 100

    return {
        "liability": liability,
        "budget": budget,
        "usage_percentage": usage_percentage,
        "alert": usage_percentage >= threshold
    }
