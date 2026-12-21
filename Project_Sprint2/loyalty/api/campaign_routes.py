from datetime import date
from decimal import Decimal
from collections import defaultdict
from flask import Blueprint, jsonify, current_app
from sqlalchemy import func
from loyalty.extensions import db
from loyalty.models import Campaign, PointsLedger, Coupon, CouponRedemption
from loyalty.domain.balance import reconstruct_points_lots

campaigns_bp = Blueprint("campaigns", __name__)

@campaigns_bp.route("/api/v1/campaigns/<campaign_id>/liability",methods=["GET"])
def get_campaign_liability(campaign_id):

    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404

    today = date.today()

    # 1. Calculate outstanding points liability

    # Retrieve ledger entries
    all_entries = PointsLedger.query.order_by(PointsLedger.created_at).all()

    # Group ledger entries by member
    member_entries = defaultdict(list)

    for entry in all_entries:
        member_entries[entry.member_id].append(entry)

    outstanding_campaign_points = 0

    # Reconstruct each member's remaining points lots
    for entries in member_entries.values():
        lots = reconstruct_points_lots(entries, calculation_date=today)

        for lot in lots:
            if (
                lot["campaign_id"] == campaign_id
                and lot["expires_at"] >= today
            ):
                outstanding_campaign_points += lot["remaining"]

    point_value = Decimal(str(current_app.config["POINT_VALUE_INR"]))

    points_liability = (Decimal(outstanding_campaign_points) * point_value)

    # 2. Calculate outstanding coupon liability
    coupons = [coupon for coupon in campaign.coupons if coupon.type == "fixed_off"]

    # Count redemptions for campaign coupons
    redemption_counts = dict(
        db.session.query(
            CouponRedemption.code,
            func.count(CouponRedemption.id)
        ).join(
            CouponRedemption.coupon
        ).filter(
            Coupon.campaign_id == campaign_id
        ).group_by(
            CouponRedemption.code
        ).all()
    )

    coupon_liability = Decimal("0")

    for coupon in coupons:
        redeemed_count = redemption_counts.get(coupon.code, 0)
        unredeemed_count = max(0,coupon.max_total_uses - redeemed_count)
        coupon_liability += (Decimal(str(coupon.value)) * unredeemed_count)

    # 3. Calculate total liability
    total_liability = points_liability + coupon_liability
    budget = Decimal(str(campaign.budget_inr))
    if budget > 0:
        percent_used = (total_liability / budget * Decimal("100"))
    else:
        percent_used = Decimal("0")

    # 4. Check campaign budget alert
    alert_threshold = Decimal(str(campaign.alert_threshold_pct))
    alert = percent_used >= alert_threshold
    return jsonify({"liability_inr": float(round(total_liability, 2)),"budget_inr": float(budget),
                    "percent_used": float(round(percent_used, 2)),"alert": alert}), 200

@campaigns_bp.route("/api/v1/campaigns/<campaign_id>", methods=["GET"])
def get_campaign(campaign_id):
    campaign = Campaign.query.filter_by(campaign_id=campaign_id).first()

    if not campaign:
        return jsonify({"error": "Campaign not found"}), 404

    return jsonify({
        "campaign_id": campaign.campaign_id,
        "budget_inr": float(campaign.budget_inr),
        "alert_threshold_pct": campaign.alert_threshold_pct,
        "start_date": campaign.start_date.isoformat(),
        "end_date": campaign.end_date.isoformat()
    }), 200