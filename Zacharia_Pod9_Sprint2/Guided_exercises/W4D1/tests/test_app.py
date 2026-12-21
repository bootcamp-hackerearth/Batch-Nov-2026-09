"""Automated tests for W4D1 Flask Basics endpoints and status codes."""

import pytest
from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_hello_routes(client):
    for path in ("/", "/hello"):
        resp = client.get(path)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"
        assert "Hello" in data["message"]


def test_get_member_balance_valid(client):
    resp = client.get("/api/v1/loyalty/members/M001/balance")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["member_id"] == "M001"
    assert data["balance"] == 250


def test_get_member_balance_not_found(client):
    resp = client.get("/api/v1/loyalty/members/M999/balance")
    assert resp.status_code == 404
    assert resp.get_json()["status"] == "error"


def test_get_member_balance_invalid_id(client):
    resp = client.get("/api/v1/loyalty/members/%20%20%20/balance")
    assert resp.status_code == 400
    assert "member_id" in resp.get_json()["errors"]


def test_earn_points_valid(client):
    resp = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": "M001", "points": 50, "reason": "bonus"},
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["balance"] == 300
    assert data["points_added"] == 50


def test_earn_points_invalid_input(client):
    resp = client.post(
        "/api/v1/loyalty/earn",
        json={"member_id": "", "points": -10},
    )
    assert resp.status_code == 400
    errors = resp.get_json()["errors"]
    assert "member_id" in errors
    assert "points" in errors


def test_earn_points_wrong_content_type(client):
    resp = client.post("/api/v1/loyalty/earn", data="not json")
    assert resp.status_code == 415


def test_redeem_points_valid(client):
    resp = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": "M002", "points": 40},
    )
    assert resp.status_code == 200
    assert resp.get_json()["balance"] == 60


def test_redeem_points_insufficient_balance(client):
    resp = client.post(
        "/api/v1/loyalty/redeem",
        json={"member_id": "M002", "points": 500},
    )
    assert resp.status_code == 422
    assert "points" in resp.get_json()["errors"]


def test_validate_coupon_valid(client):
    resp = client.post(
        "/api/v1/coupons/validate",
        json={"code": "save20", "order_total": 100},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["valid"] is True
    assert data["discount_amount"] == 20.0
    assert data["final_total"] == 80.0


def test_validate_coupon_not_found(client):
    resp = client.post(
        "/api/v1/coupons/validate",
        json={"code": "UNKNOWN", "order_total": 100},
    )
    assert resp.status_code == 404


def test_validate_coupon_expired_or_low_total(client):
    resp_expired = client.post(
        "/api/v1/coupons/validate",
        json={"code": "EXPIRED10", "order_total": 50},
    )
    assert resp_expired.status_code == 422

    resp_low = client.post(
        "/api/v1/coupons/validate",
        json={"code": "SAVE20", "order_total": 20},
    )
    assert resp_low.status_code == 422


def test_method_not_allowed_returns_json(client):
    resp = client.get("/api/v1/loyalty/earn")
    assert resp.status_code == 405
    assert resp.get_json()["status"] == "error"
