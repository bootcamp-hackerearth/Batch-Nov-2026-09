"""Acceptance tests T-01, T-02, and T-04 (TDD Section 17 / BRD Section 18)."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4


def test_acceptance_t01_earn_points(client):
    """T-01: net_amount_inr = 1,250 -> points_earned = 12."""
    member_id = client.post(
        "/api/v1/loyalty/members",
        json={"mobile": "+919600000001"},
    ).get_json()["member_id"]

    res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "ACC-T01", "net_amount_inr": 1250},
    )
    assert res.status_code == 201
    assert res.get_json()["points_earned"] == 12
    assert res.get_json()["balance"] == 12


def test_acceptance_t02_redeem_points(client):
    """T-02: Balance 500; redeem 200 -> inr_value = 50.00; balance = 300."""
    member_id = client.post(
        "/api/v1/loyalty/members",
        json={"mobile": "+919600000002"},
    ).get_json()["member_id"]

    earn_res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "ACC-T02-EARN", "net_amount_inr": 50000},
    )
    assert earn_res.status_code == 201
    assert earn_res.get_json()["balance"] == 500

    redeem_res = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 200, "source_ref": "ACC-T02-REDEEM"},
    )
    assert redeem_res.status_code == 201
    assert redeem_res.get_json() == {"inr_value": 50.0, "balance": 300}


def test_acceptance_t04_coupon_reuse_rejected(client):
    """T-04: Same coupon, same member, second txn (per_customer_limit 1) -> valid false, limit reached."""
    today = date.today()
    client.post(
        "/api/v1/campaigns",
        json={
            "campaign_id": "CAMP-T04",
            "budget_inr": 100000,
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    client.post(
        "/api/v1/coupons",
        json={
            "code": "T04LIMIT1",
            "type": "fixed_off",
            "value": 100,
            "valid_from": today.isoformat(),
            "valid_to": (today + timedelta(days=10)).isoformat(),
            "max_total_uses": 100,
            "per_customer_limit": 1,
            "stackable": False,
            "campaign_id": "CAMP-T04",
        },
    )
    member_id = client.post(
        "/api/v1/loyalty/members",
        json={"mobile": "+919600000004"},
    ).get_json()["member_id"]

    # First transaction: valid and redeemed
    val1 = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "T04LIMIT1",
            "member_id": member_id,
            "basket_total_inr": 1000,
            "items": [],
            "other_coupons": [],
        },
    )
    assert val1.status_code == 200
    assert val1.get_json()["valid"] is True

    red1 = client.post(
        "/api/v1/coupons/redeem",
        json={
            "code": "T04LIMIT1",
            "member_id": member_id,
            "txn_id": str(uuid4()),
            "discount_inr": 100,
        },
    )
    assert red1.status_code == 201

    # Second transaction: validation returns valid=false, reason='limit reached'
    val2 = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "T04LIMIT1",
            "member_id": member_id,
            "basket_total_inr": 1000,
            "items": [],
            "other_coupons": [],
        },
    )
    assert val2.status_code == 200
    assert val2.get_json() == {
        "valid": False,
        "discount_inr": 0.0,
        "reason": "limit reached",
    }
