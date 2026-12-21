"""Task 4 tests for POST /api/v1/loyalty/earn (F-01, R-01, T-01) and Member CRUD."""

from __future__ import annotations

from uuid import uuid4


def _create_member(client, mobile: str = "+919876543210") -> str:
    res = client.post("/api/v1/loyalty/members", json={"mobile": mobile})
    assert res.status_code == 201
    return res.get_json()["member_id"]


def test_t01_earn_points_and_idempotency(client):
    member_id = _create_member(client)

    # T-01: net_amount_inr = 1,250 -> points_earned = 12 (floor(1250 / 100))
    res1 = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-T01", "net_amount_inr": 1250},
    )
    assert res1.status_code == 201
    assert res1.get_json() == {"points_earned": 12, "balance": 12}

    # Replay with same (member_id, source_ref) -> 200 idempotent, balance unchanged
    res2 = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-T01", "net_amount_inr": 1250},
    )
    assert res2.status_code == 200
    assert res2.get_json() == {"points_earned": 12, "balance": 12}

    # Second transaction accumulates balance
    res3 = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-T01-B", "net_amount_inr": 899.99},
    )
    assert res3.status_code == 201
    assert res3.get_json() == {"points_earned": 8, "balance": 20}


def test_earn_sub_100_amount_returns_zero_points(client):
    member_id = _create_member(client, "+919876543211")
    res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-SMALL", "net_amount_inr": 99.99},
    )
    assert res.status_code == 201
    assert res.get_json() == {"points_earned": 0, "balance": 0}


def test_earn_unknown_member_returns_404(client):
    res = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": str(uuid4()),
            "source_ref": "TXN-404",
            "net_amount_inr": 500,
        },
    )
    assert res.status_code == 404
    body = res.get_json()
    assert body["error"] == "not_found"
    assert "member_id" in body["details"]


def test_earn_negative_amount_returns_422_with_field_details(client):
    member_id = _create_member(client, "+919876543212")
    res = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": member_id, "source_ref": "TXN-NEG", "net_amount_inr": -10},
    )
    assert res.status_code == 422
    body = res.get_json()
    assert body["error"] == "validation_error"
    assert "net_amount_inr" in body["details"]


def test_earn_malformed_json_returns_400(client):
    res = client.post(
        "/api/v1/loyalty/earn",
        data="{invalid-json",
        content_type="application/json",
    )
    assert res.status_code == 400
    assert res.get_json()["error"] == "bad_request"


def test_member_crud_and_cors_headers(client):
    # Create
    create_res = client.post(
        "/api/v1/loyalty/members",
        json={"mobile": "+919800000001", "email": "buyer@example.com"},
        headers={"Origin": "http://localhost:3000"},
    )
    assert create_res.status_code == 201
    assert create_res.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"
    member_id = create_res.get_json()["member_id"]

    # Disallowed origin does not receive ACAO header
    disallowed_res = client.get(
        "/api/v1/loyalty/members",
        headers={"Origin": "https://evil.example.com"},
    )
    assert disallowed_res.status_code == 200
    assert disallowed_res.headers.get("Access-Control-Allow-Origin") is None

    # Read
    get_res = client.get(f"/api/v1/loyalty/members/{member_id}")
    assert get_res.status_code == 200
    assert get_res.get_json()["tier"] == "Silver"

    # Update
    put_res = client.put(
        f"/api/v1/loyalty/members/{member_id}",
        json={"tier": "Gold"},
    )
    assert put_res.status_code == 200
    assert put_res.get_json()["tier"] == "Gold"

    # Delete (no ledger history yet -> succeeds)
    del_res = client.delete(f"/api/v1/loyalty/members/{member_id}")
    assert del_res.status_code == 200
    assert del_res.get_json()["deleted"] is True

    # Confirm 404 after delete
    assert client.get(f"/api/v1/loyalty/members/{member_id}").status_code == 404
