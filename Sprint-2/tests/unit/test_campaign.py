
from datetime import date, timedelta
from uuid import uuid4

from extensions import db
from loyalty.models.member import Member
from loyalty.models.campaign import Campaign
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import PointsRedemptionAllocation
from loyalty.models.coupon import Coupon
from loyalty.models.coupon_redemption import CouponRedemption


def test_campaign_liability_at_alert_threshold(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-CAMPAIGN-80",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=3200,
            source_ref="TEST-CAMPAIGN-EARN-001",
            campaign_id="TEST-CAMPAIGN-80",
            expires_at=date.today() + timedelta(days=365)
        )

        db.session.add_all([member, campaign, earning])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-CAMPAIGN-80/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 800.0
    assert result["budget_inr"] == 1000.0
    assert result["percent_used"] == 80.0
    assert result["alert"] is True


def test_unknown_campaign_returns_404(client):
    response = client.get(
        "/api/v1/campaigns/UNKNOWN-TEST-CAMPAIGN/liability"
    )

    assert response.status_code == 404
    assert response.get_json() == {
        "error": "Campaign not found"
    }


# Tests that expired points are excluded from campaign liability.
def test_expired_points_not_included_in_liability(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-EXPIRED-CAMPAIGN",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=4000,
            source_ref="TEST-EXPIRED-EARN-001",
            campaign_id="TEST-EXPIRED-CAMPAIGN",
            expires_at=date.today() - timedelta(days=1)
        )

        db.session.add_all([member, campaign, earning])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-EXPIRED-CAMPAIGN/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 0.0
    assert result["percent_used"] == 0.0
    assert result["alert"] is False


# Tests that redeemed points are deducted from campaign liability.
def test_redeemed_points_are_excluded_from_liability(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-REDEEMED-CAMPAIGN",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=4000,
            source_ref="TEST-REDEEMED-EARN-001",
            campaign_id="TEST-REDEEMED-CAMPAIGN",
            expires_at=date.today() + timedelta(days=365)
        )

        redemption = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="redeem",
            points=-2000,
            source_ref="TEST-REDEEMED-REDEEM-001"
        )

        allocation = PointsRedemptionAllocation(
            allocation_id=str(uuid4()),
            redeem_entry_id=redemption.entry_id,
            earn_entry_id=earning.entry_id,
            points_allocated=2000,
            points_reversed=0
        )

        db.session.add_all([
            member,
            campaign,
            earning,
            redemption,
            allocation
        ])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-REDEEMED-CAMPAIGN/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 500.0
    assert result["budget_inr"] == 1000.0
    assert result["percent_used"] == 50.0
    assert result["alert"] is False


# Tests that unused campaign coupons are included in liability.
def test_unused_coupon_is_included_in_liability(client, app):
    with app.app_context():
        campaign = Campaign(
            campaign_id="TEST-COUPON-CAMPAIGN",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        coupon = Coupon(
            code="TEST-COUPON-250",
            type="fixed_off",
            value=250.00,
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=30),
            max_total_uses=100,
            campaign_id="TEST-COUPON-CAMPAIGN"
        )

        db.session.add_all([campaign, coupon])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-COUPON-CAMPAIGN/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 250.0
    assert result["budget_inr"] == 1000.0
    assert result["percent_used"] == 25.0
    assert result["alert"] is False


# Tests that the alert remains false below the campaign threshold.
def test_campaign_alert_below_threshold(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-CAMPAIGN-75",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=3000,
            source_ref="TEST-CAMPAIGN-75-EARN",
            campaign_id="TEST-CAMPAIGN-75",
            expires_at=date.today() + timedelta(days=365)
        )

        db.session.add_all([member, campaign, earning])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-CAMPAIGN-75/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 750.0
    assert result["percent_used"] == 75.0
    assert result["alert"] is False


# Tests that reversed redemptions restore points to campaign liability.
def test_reversed_redemption_restores_points(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-REVERSED-CAMPAIGN",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        earning = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=4000,
            source_ref="TEST-REVERSED-EARN",
            campaign_id="TEST-REVERSED-CAMPAIGN",
            expires_at=date.today() + timedelta(days=365)
        )

        redemption = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="redeem",
            points=-2000,
            source_ref="TEST-REVERSED-REDEEM"
        )

        allocation = PointsRedemptionAllocation(
            allocation_id=str(uuid4()),
            redeem_entry_id=redemption.entry_id,
            earn_entry_id=earning.entry_id,
            points_allocated=2000,
            points_reversed=1000
        )

        db.session.add_all([
            member,
            campaign,
            earning,
            redemption,
            allocation
        ])
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-REVERSED-CAMPAIGN/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 750.0
    assert result["percent_used"] == 75.0
    assert result["alert"] is False


# Tests that redeemed campaign coupons are excluded from liability.
def test_redeemed_coupon_is_excluded_from_liability(client, app):
    with app.app_context():
        member_id = str(uuid4())

        member = Member(
            member_id=member_id,
            mobile_hash=uuid4().hex
        )

        campaign = Campaign(
            campaign_id="TEST-REDEEMED-COUPON-CAMPAIGN",
            budget_inr=1000.00,
            alert_threshold_pct=80,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30)
        )

        coupon = Coupon(
            code="TEST-REDEEMED-COUPON",
            type="fixed_off",
            value=250.00,
            valid_from=date.today(),
            valid_to=date.today() + timedelta(days=30),
            max_total_uses=100,
            campaign_id="TEST-REDEEMED-COUPON-CAMPAIGN"
        )

        # Insert the member and coupon before creating the redemption.
        db.session.add_all([member, campaign, coupon])
        db.session.flush()

        redemption = CouponRedemption(
            id=str(uuid4()),
            code="TEST-REDEEMED-COUPON",
            member_id=member_id,
            txn_id=str(uuid4()),
            value_applied=250.00
        )

        db.session.add(redemption)
        db.session.commit()

    response = client.get(
        "/api/v1/campaigns/TEST-REDEEMED-COUPON-CAMPAIGN/liability"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["liability_inr"] == 0.0
    assert result["percent_used"] == 0.0
    assert result["alert"] is False
