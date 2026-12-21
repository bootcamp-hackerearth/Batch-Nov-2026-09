"""Task 7 tests for GET /api/v1/campaigns/{id}/liability (F-08, R-07, T-07) and Campaign CRUD."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4


def _create_campaign(client, campaign_id: str = "CAMP-T07", budget: float = 100000.0) -> None:
    today = date.today()
    res = client.post(
        "/api/v1/campaigns",
        json={
            "campaign_id": campaign_id,
            "budget_inr": budget,
            "alert_threshold_pct": 80,
            "start_date": (today - timedelta(days=1)).isoformat(),
            "end_date": (today + timedelta(days=30)).isoformat(),
        },
    )
    assert res.status_code == 201


def test_t07_campaign_liability_threshold_and_alert(client):
    _create_campaign(client, "CAMP-T07", budget=100000.0)
    today = date.today()

    # Issued unredeemed fixed_off coupons: 80 * 500 = 40,000 INR (40%, alert=False)
    c_res = client.post(
        "/api/v1/coupons",
        json={
            "code": "CAMP500",
            "type": "fixed_off",
            "value": 500,
            "valid_from": today.isoformat(),
            "valid_to": (today + timedelta(days=15)).isoformat(),
            "max_total_uses": 80,
            "per_customer_limit": 1,
            "stackable": False,
            "campaign_id": "CAMP-T07",
        },
    )
    assert c_res.status_code == 201

    liab1 = client.get("/api/v1/campaigns/CAMP-T07/liability")
    assert liab1.status_code == 200
    assert liab1.get_json() == {
        "liability_inr": 40000.0,
        "budget_inr": 100000.0,
        "percent_used": 40.0,
        "alert": False,
    }

    # Add campaign-attributed unredeemed points: 160,000 pts * 0.25 = 40,000 INR
    # Combined liability = 80,000 INR on 100,000 budget -> 80.0%, alert=True (T-07)
    member_id = client.post(
        "/api/v1/loyalty/members", json={"mobile": "+919711111111"}
    ).get_json()["member_id"]
    earn_res = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "TXN-CAMP-80K",
            "net_amount_inr": 16000000,  # 160,000 pts
            "campaign_id": "CAMP-T07",
        },
    )
    assert earn_res.status_code == 201

    liab2 = client.get("/api/v1/campaigns/CAMP-T07/liability")
    assert liab2.status_code == 200
    assert liab2.get_json() == {
        "liability_inr": 80000.0,
        "budget_inr": 100000.0,
        "percent_used": 80.0,
        "alert": True,
    }

    # Redeeming 1 coupon (500 INR) + 2,000 points (500 INR) reduces unredeemed liability by 1,000 INR
    red_c = client.post(
        "/api/v1/coupons/redeem",
        json={
            "code": "CAMP500",
            "member_id": member_id,
            "txn_id": str(uuid4()),
            "discount_inr": 500,
        },
    )
    assert red_c.status_code == 201

    red_p = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 2000, "source_ref": "RED-CAMP-2K"},
    )
    assert red_p.status_code == 201

    liab3 = client.get("/api/v1/campaigns/CAMP-T07/liability").get_json()
    assert liab3 == {
        "liability_inr": 79000.0,
        "budget_inr": 100000.0,
        "percent_used": 79.0,
        "alert": False,
    }


def test_campaign_liability_unknown_returns_404(client):
    res = client.get("/api/v1/campaigns/NO-SUCH-CAMP/liability")
    assert res.status_code == 404
    assert res.get_json()["error"] == "not_found"


def test_campaign_crud_endpoints(client):
    _create_campaign(client, "CAMP-CRUD", budget=50000.0)

    list_res = client.get("/api/v1/campaigns")
    assert list_res.status_code == 200
    assert any(c["campaign_id"] == "CAMP-CRUD" for c in list_res.get_json()["items"])

    get_res = client.get("/api/v1/campaigns/CAMP-CRUD")
    assert get_res.status_code == 200
    assert get_res.get_json()["budget_inr"] == 50000.0

    put_res = client.put(
        "/api/v1/campaigns/CAMP-CRUD",
        json={"budget_inr": 75000.0, "alert_threshold_pct": 85},
    )
    assert put_res.status_code == 200
    assert put_res.get_json()["budget_inr"] == 75000.0
    assert put_res.get_json()["alert_threshold_pct"] == 85

    del_res = client.delete("/api/v1/campaigns/CAMP-CRUD")
    assert del_res.status_code == 200
    assert client.get("/api/v1/campaigns/CAMP-CRUD").status_code == 404
