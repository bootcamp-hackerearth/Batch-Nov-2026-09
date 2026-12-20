from datetime import date, timedelta
from decimal import Decimal
import uuid
from loyalty.extensions import db
from loyalty.models import Campaign, Member, PointsLedger, Coupon, CouponRedemption

BASE_URL = "/api/v1/campaigns"
# Helper functions
def create_campaign(campaign_id="CAMP001", budget_inr=1000, alert_threshold_pct=8):
    campaign = Campaign(
        campaign_id=campaign_id,
        budget_inr=Decimal(str(budget_inr)),
        alert_threshold_pct=alert_threshold_pct,
        start_date=date.today() - timedelta(days=10),
        end_date=date.today() + timedelta(days=30)
    )
    db.session.add(campaign)
    db.session.commit()
    return campaign

def create_member(member_id="11111111-1111-1111-1111-111111111111"):
    member = Member(member_id=member_id, mobile_hash="a" * 64,
        email_hash=None,tier="Silver")
    db.session.add(member)
    db.session.commit()
    return member

def add_ledger_entry(member_id,entry_type,points,source_ref,campaign_id=None,expires_at=None):
    entry = PointsLedger(member_id=member_id,
        entry_type=entry_type,
        points=points,
        source_ref=source_ref,
        campaign_id=campaign_id,
        expires_at=expires_at
    )
    db.session.add(entry)
    db.session.commit()
    return entry

def create_fixed_coupon(code,campaign_id,value=100,max_total_uses=10):
    coupon = Coupon(code=code,type="fixed_off",value=Decimal(str(value)),
        valid_from=date.today() - timedelta(days=10),
        valid_to=date.today() + timedelta(days=30),
        max_total_uses=max_total_uses,
        per_customer_limit=1,
        stackable=False,
        campaign_id=campaign_id
    )
    db.session.add(coupon)
    db.session.commit()
    return coupon

def add_coupon_redemptions(coupon, member, count):
    for i in range(count):
        redemption = CouponRedemption(id=str(uuid.uuid4()), code=coupon.code,
            member_id=member.member_id,
            txn_id=f"TXN-{coupon.code}-{i}",
            value_applied=Decimal(str(coupon.value))
        )
        db.session.add(redemption)
    db.session.commit()

#campaign not present
def test_campaign_not_found(client):
    response = client.get(f"{BASE_URL}/UNKNOWN/liability")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Campaign not found"

#No outstanding liability
def test_no_outstanding_liability(client, app):
    with app.app_context():
        create_campaign()

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["liability_inr"] == 0
    assert data["percent_used"] == 0
    assert data["alert"] is False

#Outstanding points liability
def test_outstanding_points_liability(client, app):
    with app.app_context():
        create_campaign()
        member = create_member()
        add_ledger_entry(
            member.member_id,
            "earn",
            1000,
            "TXN001",
            campaign_id="CAMP001",
            expires_at=date.today() + timedelta(days=365)
        )

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    # 1000 points * ₹0.25 = ₹250
    assert data["liability_inr"] == 250

#Redeemed points excluded
def test_redeemed_points_excluded_from_liability(client, app):
    with app.app_context():
        create_campaign()
        member = create_member()

        add_ledger_entry(
            member.member_id,
            "earn",
            1000,
            "TXN002",
            campaign_id="CAMP001",
            expires_at=date.today() + timedelta(days=365)
        )

        add_ledger_entry(member.member_id,"redeem",-300,"TXN003")

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["liability_inr"] == 175 # 700 remaining points * ₹0.25 = ₹175

# CL-05: Expired points excluded
def test_expired_points_excluded_from_liability(client, app):
    with app.app_context():
        create_campaign()
        member = create_member()

        add_ledger_entry(
            member.member_id,
            "earn",
            1000,
            "TXN004",
            campaign_id="CAMP001",
            expires_at=date.today() - timedelta(days=1)
        )

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["liability_inr"] == 0

#Fixed coupon liability
def test_fixed_coupon_liability(client, app):
    with app.app_context():
        create_campaign()
        member = create_member()

        coupon = create_fixed_coupon(code="FIXED100",campaign_id="CAMP001",
            value=100,max_total_uses=10)

        add_coupon_redemptions(coupon, member, 4)

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    # 10 maximum uses - 4 redemptions = 6 remaining
    # 6 * ₹100 = ₹600
    assert data["liability_inr"] == 600

#Combined points and coupon liability
def test_combined_points_and_coupon_liability(client, app):
    with app.app_context():
        create_campaign()
        member = create_member()

        add_ledger_entry(member.member_id,"earn",1000,"TXN005",
            campaign_id="CAMP001",expires_at=date.today() + timedelta(days=365))

        coupon = create_fixed_coupon(code="FIXED50",campaign_id="CAMP001",value=100,max_total_uses=5)

    response = client.get(f"{BASE_URL}/CAMP001/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["liability_inr"] == 750 # Points: ₹250, oupons: 5 * ₹100 = ₹500, Total: ₹750

# Alert at exact threshold
def test_alert_triggers_at_exact_threshold(client, app):
    with app.app_context():
        create_campaign(campaign_id="CAMP008", budget_inr=1000,alert_threshold_pct=80)
        create_fixed_coupon(code="FIXED80",campaign_id="CAMP008",value=80,max_total_uses=10)

    response = client.get(f"{BASE_URL}/CAMP008/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["percent_used"] == 80 # Liability = ₹800; budget = ₹1000; usage = 80%
    assert data["alert"] is True

#Campaign-specific thresholds
def test_campaign_specific_alert_thresholds(client, app):
    with app.app_context():
        # Deliberately different from both campaign thresholds
        app.config["ALERT_THRESHOLD_PCT"] = 50

        create_campaign(
            campaign_id="CAMP_A",
            budget_inr=100,
            alert_threshold_pct=80
        )

        create_campaign(
            campaign_id="CAMP_B",
            budget_inr=100,
            alert_threshold_pct=90
        )

        create_fixed_coupon(
            code="COUPON_A",
            campaign_id="CAMP_A",
            value=75,
            max_total_uses=1
        )

        create_fixed_coupon(
            code="COUPON_B",
            campaign_id="CAMP_B",
            value=85,
            max_total_uses=1
        )

    response_a = client.get(f"{BASE_URL}/CAMP_A/liability")
    response_b = client.get(f"{BASE_URL}/CAMP_B/liability")
    assert response_a.status_code == 200
    assert response_b.status_code == 200

    data_a = response_a.get_json()
    data_b = response_b.get_json()
    assert data_a["percent_used"] == 75
    assert data_a["alert"] is False

    assert data_b["percent_used"] == 85
    assert data_b["alert"] is False

# Zero budget
def test_zero_budget_does_not_cause_division_by_zero(client, app):
    with app.app_context():
        create_campaign(
            campaign_id="CAMP010",
            budget_inr=0,
            alert_threshold_pct=80
        )

        create_fixed_coupon(
            code="ZERO_BUDGET",
            campaign_id="CAMP010",
            value=100,
            max_total_uses=1
        )

    response = client.get(f"{BASE_URL}/CAMP010/liability")
    assert response.status_code == 200

    data = response.get_json()
    assert data["liability_inr"] == 100
    assert data["budget_inr"] == 0
    assert data["percent_used"] == 0
    assert data["alert"] is False