"""F-08: Campaign liability and budget alerts (R-07, TDD Section 16)."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal, Mapping, Optional, Sequence
from uuid import UUID

from config import POINT_VALUE_INR
from domain.models import Campaign, Coupon, CouponRedemption, PointsLedger
from domain.redeem import _available_unexpired_buckets

CampaignStatus = Literal["planned", "live", "closed"]


@dataclass(frozen=True)
class CampaignLiabilityResult:
    """Campaign liability and budget alert status (TDD Section 14/16)."""

    campaign_id: str
    status: CampaignStatus
    points_liability_inr: Decimal
    coupon_liability_inr: Decimal
    liability_inr: Decimal
    budget_inr: Decimal
    percent_used: Decimal
    alert: bool


def get_campaign_status(
    campaign: Campaign,
    today: Optional[date] = None,
) -> CampaignStatus:
    """TDD Section 16 state machine: planned -> live on start_date -> closed on end_date."""
    check_date = today or datetime.now(timezone.utc).date()
    if check_date < campaign.start_date:
        return "planned"
    if check_date >= campaign.end_date:
        return "closed"
    return "live"


def calculate_campaign_liability(
    campaign: Campaign,
    entries: Sequence[PointsLedger] = (),
    coupons: Sequence[Coupon] = (),
    redemptions: Sequence[CouponRedemption] = (),
    as_of_date: Optional[date] = None,
    point_value_inr: float = POINT_VALUE_INR,
    coupon_estimated_values: Optional[Mapping[str, Decimal]] = None,
    alert_threshold_pct: Optional[int] = None,
) -> CampaignLiabilityResult:
    """F-08 / R-07: Calculate campaign liability and budget alert status."""
    check_date = as_of_date or datetime.now(timezone.utc).date()
    status = get_campaign_status(campaign, today=check_date)
    eval_date = min(check_date, campaign.end_date) if status == "closed" else check_date

    # Unredeemed points attributed to this campaign
    member_ids: list[UUID] = list(
        dict.fromkeys(e.member_id for e in entries if e.campaign_id == campaign.campaign_id)
    )
    unredeemed_points = 0
    for member_id in member_ids:
        for bucket in _available_unexpired_buckets(member_id, entries, eval_date):
            if bucket.entry.campaign_id == campaign.campaign_id:
                unredeemed_points += bucket.remaining

    points_liability = (Decimal(unredeemed_points) * Decimal(str(point_value_inr))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    # Issued but unredeemed coupon values attributed to this campaign
    coupon_liability = Decimal("0.00")
    estimated_map = coupon_estimated_values or {}
    for coupon in coupons:
        if coupon.campaign_id != campaign.campaign_id:
            continue
        redeemed_count = sum(1 for r in redemptions if r.code == coupon.code)
        unredeemed_uses = max(0, coupon.max_total_uses - redeemed_count)
        unit_value = Decimal(str(estimated_map.get(coupon.code, coupon.value)))
        coupon_liability += unit_value * unredeemed_uses
    coupon_liability = coupon_liability.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    liability_inr = (points_liability + coupon_liability).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    percent_used = (liability_inr * Decimal("100") / campaign.budget_inr).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    threshold = alert_threshold_pct if alert_threshold_pct is not None else campaign.alert_threshold_pct
    alert = liability_inr * Decimal("100") >= campaign.budget_inr * Decimal(threshold)

    return CampaignLiabilityResult(
        campaign_id=campaign.campaign_id,
        status=status,
        points_liability_inr=points_liability,
        coupon_liability_inr=coupon_liability,
        liability_inr=liability_inr,
        budget_inr=campaign.budget_inr.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        percent_used=percent_used,
        alert=alert,
    )
