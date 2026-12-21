"""Task 5 tests for POST /api/v1/loyalty/redeem and GET /api/v1/loyalty/members/{id}/balance."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.extensions import db
from app.models import PointsLedger


def _create_member(client, mobile: str = "+919876543210") -> str:
    res = client.post("/api/v1/loyalty/members", json={"mobile": mobile})
    assert res.status_code == 201
    return res.get_json()["member_id"]


def test_t02_redeem_points_and_get_balance(client):
    member_id = _create_member(client, "+919811111111")

    # Seed balance = 500 via /earn (50,000 INR -> 500 points)
    earn_res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-500", "net_amount_inr": 50000},
    )
    assert earn_res.status_code == 201
    assert earn_res.get_json()["balance"] == 500

    # T-02: Balance 500; redeem 200 -> inr_value = 50.00; balance = 300
    redeem_res = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 200, "source_ref": "RED-T02"},
    )
    assert redeem_res.status_code == 201
    assert redeem_res.get_json() == {"inr_value": 50.0, "balance": 300}

    bal_res = client.get(f"/api/v1/loyalty/members/{member_id}/balance")
    assert bal_res.status_code == 200
    assert bal_res.get_json() == {"balance": 300, "tier": "Silver", "expiring_30d": 0}


def test_redeem_validation_errors_return_422(client):
    member_id = _create_member(client, "+919822222222")

    # Below minimum 200
    res_min = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 150, "source_ref": "RED-MIN"},
    )
    assert res_min.status_code == 422
    assert "points" in res_min.get_json()["details"]

    # Not a multiple of 50
    res_step = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 225, "source_ref": "RED-STEP"},
    )
    assert res_step.status_code == 422
    assert "points" in res_step.get_json()["details"]


def test_redeem_insufficient_balance_returns_409_and_rolls_back(client):
    member_id = _create_member(client, "+919833333333")
    client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-150", "net_amount_inr": 15000},
    )

    res = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 200, "source_ref": "RED-409"},
    )
    assert res.status_code == 409
    assert res.get_json()["error"] == "insufficient_balance"

    # Balance must remain untouched (150) after rollback
    bal = client.get(f"/api/v1/loyalty/members/{member_id}/balance").get_json()
    assert bal["balance"] == 150


def test_redeem_and_balance_unknown_member_return_404(client):
    unknown_id = str(uuid4())

    bal_res = client.get(f"/api/v1/loyalty/members/{unknown_id}/balance")
    assert bal_res.status_code == 404
    assert bal_res.get_json()["error"] == "not_found"

    red_res = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": unknown_id, "points": 200, "source_ref": "RED-404"},
    )
    assert red_res.status_code == 404
    assert red_res.get_json()["error"] == "not_found"


def test_fifo_redemption_consumes_oldest_unexpired_lot_first(app, client):
    member_id = _create_member(client, "+919844444444")
    today = date.today()
    now = datetime.now(timezone.utc)

    with app.app_context():
        # Lot 1 (older, expires in 10 days): 200 pts
        # Lot 2 (newer, expires in 200 days): 300 pts
        db.session.add_all(
            [
                PointsLedger(
                    member_id=member_id,
                    entry_type="earn",
                    points=200,
                    source_ref="LOT-OLD",
                    created_at=now - timedelta(days=355),
                    expires_at=today + timedelta(days=10),
                ),
                PointsLedger(
                    member_id=member_id,
                    entry_type="earn",
                    points=300,
                    source_ref="LOT-NEW",
                    created_at=now - timedelta(days=165),
                    expires_at=today + timedelta(days=200),
                ),
            ]
        )
        db.session.commit()

    # Before redemption: 200 points are expiring within 30 days
    before = client.get(f"/api/v1/loyalty/members/{member_id}/balance").get_json()
    assert before == {"balance": 500, "tier": "Silver", "expiring_30d": 200}

    # Redeem 200 -> FIFO consumes Lot 1 completely
    red_res = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": member_id, "points": 200, "source_ref": "RED-FIFO"},
    )
    assert red_res.status_code == 201
    assert red_res.get_json() == {"inr_value": 50.0, "balance": 300}

    # After redemption: expiring_30d is now 0 because Lot 1 was consumed first
    after = client.get(f"/api/v1/loyalty/members/{member_id}/balance").get_json()
    assert after == {"balance": 300, "tier": "Silver", "expiring_30d": 0}

    # History endpoint (FR-04) shows 3 chronological entries
    hist_res = client.get(f"/api/v1/loyalty/members/{member_id}/history")
    assert hist_res.status_code == 200
    assert len(hist_res.get_json()["entries"]) == 3
