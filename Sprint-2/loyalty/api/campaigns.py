
from datetime import date
from decimal import Decimal

from flask import Blueprint

from extensions import db
from loyalty.models.campaign import Campaign
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import PointsRedemptionAllocation
from loyalty.models.coupon import Coupon
from loyalty.models.coupon_redemption import CouponRedemption


campaign_bp = Blueprint("campaigns", __name__)

POINT_VALUE_INR = Decimal("0.25")


@campaign_bp.route(
    "/api/v1/campaigns/<string:campaign_id>/liability",
    methods=["GET"]
)
def get_campaign_liability(campaign_id):

    # Find the requested campaign.
    campaign = Campaign.query.filter_by(
        campaign_id=campaign_id
    ).first()

    if campaign is None:
        return {"error": "Campaign not found"}, 404

    today = date.today()

    # Calculate the net points consumed from each earning entry.
    allocation_totals = db.session.query(
        PointsRedemptionAllocation.earn_entry_id.label("earn_entry_id"),
        db.func.sum(
            PointsRedemptionAllocation.points_allocated
            - PointsRedemptionAllocation.points_reversed
        ).label("used_points")
    ).group_by(
        PointsRedemptionAllocation.earn_entry_id
    ).subquery()

    # Calculate the remaining unexpired points for this campaign.
    remaining_points = db.session.query(
        db.func.coalesce(
            db.func.sum(
                PointsLedger.points
                - db.func.coalesce(allocation_totals.c.used_points, 0)
            ),
            0
        )
    ).outerjoin(
        allocation_totals,
        PointsLedger.entry_id == allocation_totals.c.earn_entry_id
    ).filter(
        PointsLedger.campaign_id == campaign_id,
        PointsLedger.entry_type == "earn",
        db.or_(
            PointsLedger.expires_at.is_(None),
            PointsLedger.expires_at >= today
        )
    ).scalar()

    remaining_points = int(remaining_points or 0)

    # Convert the remaining points into their INR value.
    points_liability = (
        Decimal(remaining_points) * POINT_VALUE_INR
    )

    # Find coupon codes that have already been redeemed.
    redeemed_codes = {
        row[0]
        for row in db.session.query(
            CouponRedemption.code
        ).join(
            Coupon,
            CouponRedemption.code == Coupon.code
        ).filter(
            Coupon.campaign_id == campaign_id
        ).distinct().all()
    }

    # Add the values of campaign coupons that have not been redeemed.
    coupon_liability = sum(
        (
            Decimal(str(coupon.value))
            for coupon in Coupon.query.filter_by(
                campaign_id=campaign_id
            ).all()
            if coupon.code not in redeemed_codes
        ),
        Decimal("0.00")
    )

    # Calculate the total campaign liability.
    total_liability = points_liability + coupon_liability

    # Calculate budget utilisation.
    budget = Decimal(str(campaign.budget_inr))

    if budget > 0:
        percent_used = (
            total_liability / budget * Decimal("100")
        ).quantize(Decimal("0.01"))
    else:
        percent_used = Decimal("0.00")

    # Check the campaign's configured alert threshold.
    alert = percent_used >= Decimal(
        str(campaign.alert_threshold_pct or 80)
    )

    return {
        "liability_inr": float(total_liability),
        "budget_inr": float(budget),
        "percent_used": float(percent_used),
        "alert": alert
    }, 200
