"""Acceptance tests T-05 (Stacking), T-06 (Expiry), T-07 (Alert threshold), and F-03 Tiers."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select

from app.extensions import db
from app.models import PointsLedger


def test_acceptance_t05_stacking_not_allowed(client):
    """T-05: Two non-stackable percent coupons on one basket -> 422 stacking not allowed."""
    today = date.today()
    client.post(
        "/api/v1/campaigns",
        json={
            "campaign_id": "CAMP-T05",
            "budget_inr": 100000,
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    for code, pct in [("ACC-PCT10", 10), ("ACC-PCT20", 20)]:
        res = client.post(
            "/api/v1/coupons",
            json={
                "code": code,
                "type": "percent_off",
                "value": pct,
                "valid_from": today.isoformat(),
                "valid_to": (today + timedelta(days=10)).isoformat(),
                "max_total_uses": 50,
                "per_customer_limit": 1,
                "stackable": False,
                "campaign_id": "CAMP-T05",
            },
        )
        assert res.status_code == 201

    member_id = client.post(
        "/api/v1/loyalty/members", json={"mobile": "+919600000005"}
    ).get_json()["member_id"]

    res = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "ACC-PCT20",
            "member_id": member_id,
            "basket_total_inr": 2000,
            "items": [],
            "other_coupons": ["ACC-PCT10"],
        },
    )
    assert res.status_code == 422
    assert "stacking not allowed" in res.get_json()["message"]


def test_acceptance_t06_expiry_day_366(app, client):
    """T-06: Earn 100 points on day 0; run expiry job on day 366 -> balance 0; expire -100 exists."""
    member_id = client.post(
        "/api/v1/loyalty/members", json={"mobile": "+919600000006"}
    ).get_json()["member_id"]

    earn_res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "T06-EARN-100", "net_amount_inr": 10000},
    )
    assert earn_res.status_code == 201
    assert earn_res.get_json() == {"points_earned": 100, "balance": 100}

    # Day 365 (expires_at): still valid, nothing expired yet
    day_365 = (date.today() + timedelta(days=365)).isoformat()
    job_365 = client.post("/api/v1/loyalty/jobs/expire", json={"as_of_date": day_365})
    assert job_365.status_code == 200
    assert job_365.get_json()["expired_entries_created"] == 0
    assert client.get(f"/api/v1/loyalty/members/{member_id}/balance").get_json()["balance"] == 100

    # Day 366: expires_at has passed -> expire entry of -100 created, balance becomes 0
    day_366 = (date.today() + timedelta(days=366)).isoformat()
    job_366 = client.post("/api/v1/loyalty/jobs/expire", json={"as_of_date": day_366})
    assert job_366.status_code == 200
    assert job_366.get_json()["expired_entries_created"] == 1
    assert job_366.get_json()["total_points_expired"] == 100

    assert client.get(f"/api/v1/loyalty/members/{member_id}/balance").get_json()["balance"] == 0

    with app.app_context():
        expire_entries = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.entry_type == "expire",
            )
        ).scalars().all()
        assert len(expire_entries) == 1
        assert expire_entries[0].points == -100

    # Re-running the expiry job on day 366 is idempotent
    job_rerun = client.post("/api/v1/loyalty/jobs/expire", json={"as_of_date": day_366})
    assert job_rerun.status_code == 200
    assert job_rerun.get_json()["expired_entries_created"] == 0


def test_acceptance_t07_alert_threshold_and_tier_recalculation(client):
    """T-07: Budget 100,000; liability 80,000 -> alert = true. Also verifies F-03 tiers."""
    today = date.today()
    client.post(
        "/api/v1/campaigns",
        json={
            "campaign_id": "CAMP-ACC-T07",
            "budget_inr": 100000,
            "alert_threshold_pct": 80,
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    # 100 issued unredeemed fixed_off coupons of 800 INR each = 80,000 INR liability
    client.post(
        "/api/v1/coupons",
        json={
            "code": "T07-800",
            "type": "fixed_off",
            "value": 800,
            "valid_from": today.isoformat(),
            "valid_to": (today + timedelta(days=15)).isoformat(),
            "max_total_uses": 100,
            "per_customer_limit": 1,
            "stackable": False,
            "campaign_id": "CAMP-ACC-T07",
        },
    )

    liab = client.get("/api/v1/campaigns/CAMP-ACC-T07/liability")
    assert liab.status_code == 200
    assert liab.get_json() == {
        "liability_inr": 80000.0,
        "budget_inr": 100000.0,
        "percent_used": 80.0,
        "alert": True,
    }

    # F-03 Tier recalculation check: Gold >= 5,000 pts, Platinum >= 20,000 pts
    gold_member = client.post(
        "/api/v1/loyalty/members", json={"mobile": "+919600000090"}
    ).get_json()["member_id"]
    plat_member = client.post(
        "/api/v1/loyalty/members", json={"mobile": "+919600000091"}
    ).get_json()["member_id"]

    client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": gold_member, "source_ref": "TIER-GOLD", "net_amount_inr": 500000},
    )
    client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": plat_member, "source_ref": "TIER-PLAT", "net_amount_inr": 2000000},
    )

    tier_res = client.post("/api/v1/loyalty/jobs/recalculate-tiers")
    assert tier_res.status_code == 200
    assert tier_res.get_json()["members_updated"] >= 2

    assert (
        client.get(f"/api/v1/loyalty/members/{gold_member}/balance").get_json()["tier"] == "Gold"
    )
    assert (
        client.get(f"/api/v1/loyalty/members/{plat_member}/balance").get_json()["tier"]
        == "Platinum"
    )
