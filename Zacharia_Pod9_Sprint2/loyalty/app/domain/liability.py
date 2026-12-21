"""Domain logic for campaign promotional liability and budget alerts (F-08, R-07, T-07)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from flask import current_app
from sqlalchemy import func, select

from app.domain.ledger import compute_balance_summary
from app.errors import ApiError
from app.extensions import db
from app.models import Campaign, Coupon, CouponRedemption, Member, PointsLedger


@dataclass(frozen=True)
class CampaignLiabilityResult:
    """Computed liability and budget alert metrics for a campaign."""

    liability_inr: float
    budget_inr: float
    percent_used: float
    alert: bool


def calculate_campaign_liability(
    campaign_id: str,
    as_of_date: date | None = None,
) -> CampaignLiabilityResult:
    """Compute campaign liability = (unredeemed campaign points * 0.25) + unredeemed coupon values."""
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        raise ApiError(
            message="Campaign not found.",
            status_code=404,
            error="not_found",
            details={"campaign_id": [f"Unknown campaign_id '{campaign_id}'."]},
        )

    today = as_of_date or date.today()
    # TDD Section 16: once campaign end_date passes (closed), freeze evaluation at end_date.
    eval_date = min(today, campaign.end_date) if today > campaign.end_date else today
    point_value_inr = Decimal(str(current_app.config.get("POINT_VALUE_INR", "0.25")))

    # 1. Unredeemed points attributed to this campaign (FIFO-adjusted per member)
    member_ids = db.session.execute(
        select(PointsLedger.member_id)
        .where(
            PointsLedger.campaign_id == campaign_id,
            PointsLedger.entry_type == "earn",
        )
        .distinct()
    ).scalars().all()

    campaign_earn_ids = set(
        db.session.execute(
            select(PointsLedger.entry_id).where(
                PointsLedger.campaign_id == campaign_id,
                PointsLedger.entry_type == "earn",
            )
        ).scalars().all()
    )

    unredeemed_campaign_points = 0
    for m_id in member_ids:
        member = db.session.get(Member, m_id)
        if member is None:
            continue
        summary = compute_balance_summary(member, as_of_date=eval_date)
        for lot in summary.lots:
            if lot.entry_id in campaign_earn_ids and lot.expires_at >= eval_date:
                unredeemed_campaign_points += lot.remaining

    points_liability = Decimal(unredeemed_campaign_points) * point_value_inr

    # 2. Issued but unredeemed fixed_off coupon values under this campaign
    coupons = db.session.execute(
        select(Coupon).where(Coupon.campaign_id == campaign_id)
    ).scalars().all()

    coupon_liability = Decimal("0.00")
    if coupons:
        codes = [c.code for c in coupons]
        counts_rows = db.session.execute(
            select(CouponRedemption.code, func.count(CouponRedemption.id))
            .where(CouponRedemption.code.in_(codes))
            .group_by(CouponRedemption.code)
        ).all()
        used_by_code = {code: int(cnt) for code, cnt in counts_rows}

        for coupon in coupons:
            # Expired coupons cannot be redeemed (breakage) -> zero outstanding liability
            if eval_date > coupon.valid_to:
                continue
            remaining_uses = max(0, coupon.max_total_uses - used_by_code.get(coupon.code, 0))
            if coupon.type == "fixed_off":
                coupon_liability += Decimal(remaining_uses) * Decimal(coupon.value)

    total_liability = (points_liability + coupon_liability).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    budget = Decimal(campaign.budget_inr).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    percent_used = ((total_liability / budget) * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    alert = percent_used >= Decimal(campaign.alert_threshold_pct)

    return CampaignLiabilityResult(
        liability_inr=float(total_liability),
        budget_inr=float(budget),
        percent_used=float(percent_used),
        alert=alert,
    )
