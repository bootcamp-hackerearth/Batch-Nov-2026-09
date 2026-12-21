"""Task 6 tests for /api/v1/coupons/validate, /api/v1/coupons/redeem, and coupon CRUD."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from app.extensions import db
from app.models import Campaign, Coupon


def _seed_campaign_and_member(client, campaign_id: str = "CAMP-COUPON") -> tuple[str, str]:
    today = date.today()
    db.session.add(
        Campaign(
            campaign_id=campaign_id,
            budget_inr=Decimal("100000.00"),
            start_date=today - timedelta(days=5),
            end_date=today + timedelta(days=30),
        )
    )
    db.session.commit()

    res = client.post("/api/v1/loyalty/members", json={"mobile": f"+9197{uuid4().int % 10**8:08d}"})
    assert res.status_code == 201
    return campaign_id, res.get_json()["member_id"]


def test_validate_and_redeem_all_coupon_types(app, client):
    with app.app_context():
        campaign_id, member_id = _seed_campaign_and_member(client)
        today = date.today()
        db.session.add_all(
            [
                Coupon(
                    code="PCT20",
                    type="percent_off",
                    value=Decimal("20.00"),
                    valid_from=today,
                    valid_to=today,  # Inclusive boundary test (R-06)
                    max_total_uses=10,
                    per_customer_limit=2,
                    stackable=False,
                    campaign_id=campaign_id,
                ),
                Coupon(
                    code="FLAT150",
                    type="fixed_off",
                    value=Decimal("150.00"),
                    valid_from=today,
                    valid_to=today + timedelta(days=5),
                    max_total_uses=10,
                    per_customer_limit=1,
                    stackable=True,
                    campaign_id=campaign_id,
                ),
                Coupon(
                    code="B1G1",
                    type="buy_x_get_y",
                    value=Decimal("1.00"),
                    valid_from=today,
                    valid_to=today + timedelta(days=5),
                    max_total_uses=10,
                    per_customer_limit=1,
                    stackable=True,
                    campaign_id=campaign_id,
                ),
            ]
        )
        db.session.commit()

    items = [
        {"sku_id": "SKU-A", "qty": 1, "unit_price": 400},
        {"sku_id": "SKU-B", "qty": 2, "unit_price": 150},
    ]

    # percent_off: 20% of 700 = 140.00
    r_pct = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "PCT20",
            "member_id": member_id,
            "basket_total_inr": 700,
            "items": items,
            "other_coupons": [],
        },
    )
    assert r_pct.status_code == 200
    assert r_pct.get_json() == {"valid": True, "discount_inr": 140.0, "reason": None}

    # fixed_off stacked alongside PCT20 (FLAT150 is stackable=True -> allowed)
    r_flat = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "FLAT150",
            "member_id": member_id,
            "basket_total_inr": 700,
            "items": items,
            "other_coupons": ["PCT20"],
        },
    )
    assert r_flat.status_code == 200
    assert r_flat.get_json() == {"valid": True, "discount_inr": 150.0, "reason": None}

    # buy_x_get_y: cheapest item is 150 * 1 free unit = 150.00
    r_bxgy = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "B1G1",
            "member_id": member_id,
            "basket_total_inr": 700,
            "items": items,
            "other_coupons": [],
        },
    )
    assert r_bxgy.status_code == 200
    assert r_bxgy.get_json() == {"valid": True, "discount_inr": 150.0, "reason": None}


def test_t04_coupon_reuse_limit_and_409_on_redeem(app, client):
    with app.app_context():
        campaign_id, member_id = _seed_campaign_and_member(client)
        today = date.today()
        db.session.add(
            Coupon(
                code="ONCE10",
                type="percent_off",
                value=Decimal("10.00"),
                valid_from=today - timedelta(days=1),
                valid_to=today + timedelta(days=5),
                max_total_uses=100,
                per_customer_limit=1,
                stackable=False,
                campaign_id=campaign_id,
            )
        )
        db.session.commit()

    txn1 = str(uuid4())
    red1 = client.post(
        "/api/v1/coupons/redeem",
        json={"code": "ONCE10", "member_id": member_id, "txn_id": txn1, "discount_inr": 100},
    )
    assert red1.status_code == 201
    assert "redemption_id" in red1.get_json()

    # Double use on same txn -> 409
    dup_txn = client.post(
        "/api/v1/coupons/redeem",
        json={"code": "ONCE10", "member_id": member_id, "txn_id": txn1, "discount_inr": 100},
    )
    assert dup_txn.status_code == 409

    # T-04: Second transaction validation returns valid=false, reason='limit reached'
    val2 = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "ONCE10",
            "member_id": member_id,
            "basket_total_inr": 1000,
            "items": [],
            "other_coupons": [],
        },
    )
    assert val2.status_code == 200
    assert val2.get_json() == {"valid": False, "discount_inr": 0.0, "reason": "limit reached"}

    # Second transaction redeem also blocked with 409
    txn2 = str(uuid4())
    red2 = client.post(
        "/api/v1/coupons/redeem",
        json={"code": "ONCE10", "member_id": member_id, "txn_id": txn2, "discount_inr": 100},
    )
    assert red2.status_code == 409


def test_t05_stacking_two_non_stackable_coupons_returns_422(app, client):
    with app.app_context():
        campaign_id, member_id = _seed_campaign_and_member(client)
        today = date.today()
        db.session.add_all(
            [
                Coupon(
                    code="PCT10A",
                    type="percent_off",
                    value=Decimal("10.00"),
                    valid_from=today,
                    valid_to=today + timedelta(days=5),
                    max_total_uses=50,
                    per_customer_limit=1,
                    stackable=False,
                    campaign_id=campaign_id,
                ),
                Coupon(
                    code="PCT15B",
                    type="percent_off",
                    value=Decimal("15.00"),
                    valid_from=today,
                    valid_to=today + timedelta(days=5),
                    max_total_uses=50,
                    per_customer_limit=1,
                    stackable=False,
                    campaign_id=campaign_id,
                ),
            ]
        )
        db.session.commit()

    # T-05: Two non-stackable percent coupons on one basket -> 422 stacking not allowed
    res = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "PCT15B",
            "member_id": member_id,
            "basket_total_inr": 1000,
            "items": [],
            "other_coupons": ["PCT10A"],
        },
    )
    assert res.status_code == 422
    assert "stacking not allowed" in res.get_json()["message"]


def test_validate_expired_and_invalid_body_422(app, client):
    with app.app_context():
        campaign_id, member_id = _seed_campaign_and_member(client)
        today = date.today()
        db.session.add(
            Coupon(
                code="OLD10",
                type="fixed_off",
                value=Decimal("50.00"),
                valid_from=today - timedelta(days=10),
                valid_to=today - timedelta(days=1),
                max_total_uses=5,
                campaign_id=campaign_id,
            )
        )
        db.session.commit()

    exp_res = client.post(
        "/api/v1/coupons/validate",
        json={
            "code": "OLD10",
            "member_id": member_id,
            "basket_total_inr": 500,
            "items": [],
            "other_coupons": [],
        },
    )
    assert exp_res.status_code == 200
    assert exp_res.get_json() == {"valid": False, "discount_inr": 0.0, "reason": "expired"}

    # Invalid body -> 422 with field-level details
    bad_res = client.post(
        "/api/v1/coupons/validate",
        json={"code": "", "member_id": "not-a-uuid", "basket_total_inr": -50},
    )
    assert bad_res.status_code == 422
    details = bad_res.get_json()["details"]
    assert "code" in details and "member_id" in details and "basket_total_inr" in details


def test_coupon_crud_endpoints(app, client):
    with app.app_context():
        campaign_id, _ = _seed_campaign_and_member(client)
        today = date.today()

    create_res = client.post(
        "/api/v1/coupons",
        json={
            "code": "CRUD25",
            "type": "percent_off",
            "value": 25,
            "valid_from": today.isoformat(),
            "valid_to": (today + timedelta(days=10)).isoformat(),
            "max_total_uses": 50,
            "per_customer_limit": 2,
            "stackable": False,
            "campaign_id": campaign_id,
        },
    )
    assert create_res.status_code == 201

    list_res = client.get("/api/v1/coupons")
    assert list_res.status_code == 200
    assert any(c["code"] == "CRUD25" for c in list_res.get_json()["items"])

    get_res = client.get("/api/v1/coupons/CRUD25")
    assert get_res.status_code == 200
    assert get_res.get_json()["value"] == 25.0

    put_res = client.put("/api/v1/coupons/CRUD25", json={"max_total_uses": 75, "stackable": True})
    assert put_res.status_code == 200
    assert put_res.get_json()["max_total_uses"] == 75
    assert put_res.get_json()["stackable"] is True

    del_res = client.delete("/api/v1/coupons/CRUD25")
    assert del_res.status_code == 200
    assert client.get("/api/v1/coupons/CRUD25").status_code == 404
