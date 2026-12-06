"""
F-08 / R-07 Liability and budget.

    liability = unredeemed points value (x 0.25 INR) attributed to the campaign
              + issued-but-unredeemed coupon values

Decisions where the specification is silent (TDD "design decisions"):
  * Liability is recognised AT ISSUE and released at redemption or expiry.
  * A coupon definition represents `max_total_uses` issued coupons
    (1 if unlimited).  Every use consumes ONE issued coupon, whatever value
    was applied - so a coupon is not still owed after its only use.
  * Expired coupons (valid_to passed) are no longer owed.
  * Only fixed_off has a face value.  percent_off and buy_x_get_y need a
    basket to be valued, so they count 0 unless the caller supplies a
    per-use estimate in `estimated_values={"CODE": 120}`.
"""
from datetime import datetime
from decimal import Decimal

from config import ALERT_THRESHOLD_PCT, POINT_VALUE_INR
from domain.errors import InvalidInputError
from domain.ledger import allocate_ledger, as_of, is_expired
from domain.utils import to_date, to_decimal


def calculate_unredeemed_points(campaign_id, ledger, now=None):
    """Unexpired, unredeemed points whose earn entry belongs to the campaign."""
    now = now or datetime.now()
    buckets = allocate_ledger(as_of(ledger, now))
    return sum(
        b["remaining"] for b in buckets.values()
        if b["entry"].campaign_id == campaign_id
        and not is_expired(b["expires_at"], now)
    )


def calculate_points_liability(campaign_id, ledger, now=None):
    return Decimal(calculate_unredeemed_points(campaign_id, ledger, now)) * POINT_VALUE_INR


def _campaign_coupons(campaign_id, issued_coupons):
    return [c for c in issued_coupons if c.campaign_id == campaign_id]


def unvalued_coupon_codes(campaign_id, issued_coupons, estimated_values=None):
    """Codes counted as 0 because they have no fixed face value."""
    estimates = estimated_values or {}
    return [
        c.code for c in _campaign_coupons(campaign_id, issued_coupons)
        if c.type != "fixed_off" and c.code not in estimates
    ]


def calculate_coupon_liability(
    campaign_id, issued_coupons, redemptions, now=None, estimated_values=None
):
    """Value of issued but unredeemed (and not expired) coupons of the campaign."""
    today = to_date(now or datetime.now())
    estimates = estimated_values or {}
    total = Decimal("0")

    for coupon in _campaign_coupons(campaign_id, issued_coupons):
        valid_to = to_date(coupon.valid_to)
        if valid_to is not None and today > valid_to:
            continue

        issued_units = 1 if coupon.max_total_uses is None else coupon.max_total_uses
        used = sum(1 for r in redemptions if r.code == coupon.code)
        outstanding = max(0, issued_units - used)
        if outstanding == 0:
            continue

        if coupon.type == "fixed_off":
            unit_value = to_decimal(coupon.value, "coupon value")
        elif coupon.code in estimates:
            unit_value = to_decimal(estimates[coupon.code], "estimated value")
        else:
            unit_value = Decimal("0")
        if unit_value < 0:
            raise InvalidInputError("coupon value cannot be negative")

        total += unit_value * outstanding

    return total


def calculate_campaign_liability(
    campaign_id, ledger, issued_coupons, redemptions, now=None, estimated_values=None
):
    return calculate_points_liability(campaign_id, ledger, now) + calculate_coupon_liability(
        campaign_id, issued_coupons, redemptions, now, estimated_values
    )


def calculate_budget_usage(liability, campaign):
    """R-07: alert when liability >= alert_threshold_pct of budget_inr (default 80)."""
    liability = to_decimal(liability, "liability")
    budget = to_decimal(campaign.budget_inr, "budget")
    threshold_raw = getattr(campaign, "alert_threshold_pct", None)
    threshold = to_decimal(ALERT_THRESHOLD_PCT if threshold_raw is None else threshold_raw, "threshold")

    if budget <= 0:
        raise InvalidInputError("budget must be greater than zero")
    if liability < 0:
        raise InvalidInputError("liability cannot be negative")
    if not 0 <= threshold <= 100:
        raise InvalidInputError("alert threshold must be between 0 and 100")

    usage = liability / budget * 100
    alert = liability * 100 >= budget * threshold   # exact, no rounding at the boundary

    return {
        "liability_inr": liability,
        "budget_inr": budget,
        "percent_used": usage,
        "alert": alert,
        # names used by the earlier version
        "liability": liability,
        "budget": budget,
        "usage_percentage": usage,
    }