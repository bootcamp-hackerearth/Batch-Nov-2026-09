from datetime import date, datetime, time, timedelta
from decimal import Decimal
from itertools import groupby

from flask import Blueprint, jsonify, current_app

from sqlalchemy import select, func

from loyalty.extensions import db

from loyalty.models.campaign import Campaign

from loyalty.models.coupon import Coupon

from loyalty.models.coupon_redemption import CouponRedemption

from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.balance import LedgerConsistencyError

from loyalty.domain.liability import (

    calculate_points_liability,

    calculate_coupon_liability,

    calculate_campaign_summary
)

from loyalty.api.loyalty import error_response


# Campaign Blueprint
campaigns_bp = Blueprint(

    "campaigns_api",

    __name__,

    url_prefix="/api/v1/campaigns"
)


# GET /api/v1/campaigns/{campaign_id}/liability
@campaigns_bp.get("/<campaign_id>/liability")
def get_campaign_liability(campaign_id):

    try:

        with db.session.begin():

            # STEP 1: Retrieve campaign
            campaign = db.session.get(

                Campaign,

                campaign_id
            )

            if campaign is None:

                return error_response(

                    "CAMPAIGN_NOT_FOUND",

                    "Campaign does not exist",

                    404
                )

            today = date.today()

            # Planned campaign has no current liability
            if today < campaign.start_date:

                return jsonify(

                    calculate_campaign_summary(

                        Decimal("0.00"),

                        Decimal("0.00"),

                        campaign.budget_inr,

                        campaign.alert_threshold_pct
                    )

                ), 200

            # Use campaign end date for closed campaigns
            as_of = min(
                today,
                campaign.end_date
            )

            # End-exclusive datetime for historical records
            cutoff = datetime.combine(

                as_of + timedelta(days=1),

                time.min
            )

            # STEP 2: Find members with campaign earn entries
            campaign_members = select(

                PointsLedger.member_id

            ).where(

                PointsLedger.campaign_id == campaign.campaign_id,

                PointsLedger.entry_type == "earn",

                PointsLedger.expires_at >= as_of,

                PointsLedger.created_at < cutoff

            ).distinct()

            # STEP 3: Retrieve complete ledger history
            entries = db.session.execute(

                select(PointsLedger)

                .where(

                    PointsLedger.member_id.in_(campaign_members),

                    PointsLedger.created_at < cutoff
                )

                .order_by(

                    PointsLedger.member_id,

                    PointsLedger.created_at,

                    PointsLedger.entry_id
                )

            ).scalars().all()

            # Group ledger entries by member
            member_entries = [

                list(group)

                for _, group in groupby(

                    entries,

                    key=lambda entry: entry.member_id
                )
            ]

            # STEP 4: Calculate points liability
            points_liability = calculate_points_liability(

                member_entries,

                campaign.campaign_id,

                as_of
            )

            # STEP 5: Aggregate coupon redemption history
            usage_summary = (

                select(

                    CouponRedemption.code,

                    func.count(
                        CouponRedemption.id
                    ).label("total_uses"),

                    func.avg(

                        CouponRedemption.value_applied

                    ).label("average_discount")
                )

                .join(

                    Coupon,

                    CouponRedemption.code == Coupon.code
                )

                .where(

                    Coupon.campaign_id == campaign.campaign_id,

                    CouponRedemption.redeemed_at < cutoff
                )

                .group_by(
                    CouponRedemption.code
                )

                .subquery()
            )

            # STEP 6: Retrieve all valid campaign coupons
            coupon_rows = db.session.execute(

                select(

                    Coupon,

                    func.coalesce(

                        usage_summary.c.total_uses,

                        0

                    ).label("total_uses"),

                    usage_summary.c.average_discount
                )

                .outerjoin(

                    usage_summary,

                    Coupon.code == usage_summary.c.code
                )

                .where(

                    Coupon.campaign_id == campaign.campaign_id,

                    Coupon.valid_from <= as_of,

                    Coupon.valid_to >= as_of
                )

            ).all()

            # STEP 7: Calculate outstanding coupon liability
            coupon_liability = Decimal("0.00")

            for coupon, total_uses, average_discount in coupon_rows:

                coupon_liability += calculate_coupon_liability(

                    coupon,

                    total_uses,

                    average_discount
                )

            # STEP 8: Calculate total liability and alert
            result = calculate_campaign_summary(

                points_liability,

                coupon_liability,

                campaign.budget_inr,

                campaign.alert_threshold_pct
            )

        return jsonify(result), 200

    except LedgerConsistencyError:

        current_app.logger.exception(
            "Unable to calculate campaign points liability"
        )

        return error_response(

            "LEDGER_ERROR",

            "Unable to calculate campaign liability",

            500
        )