from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from threading import Barrier
from uuid import uuid4

import pytest

from sqlalchemy import delete, select, func

from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.coupon import Coupon
from loyalty.models.campaign import Campaign
from loyalty.models.coupon_redemption import CouponRedemption


VALIDATE_URL = "/api/v1/coupons/validate"

REDEEM_URL = "/api/v1/coupons/redeem"

CRUD_URL = "/api/v1/coupons"


# Test fixture: prepare independent test data
@pytest.fixture
def coupon_case(app):

    prefix = uuid4().hex[:12]

    campaign_id = f"TEST-{prefix}"

    member_ids = [
        str(uuid4()),
        str(uuid4())
    ]

    today = date.today()

    codes = {

        "percent": f"{prefix}-PERCENT",

        "percent2": f"{prefix}-PERCENT2",

        "fixed": f"{prefix}-FIXED",

        "bogo": f"{prefix}-BOGO",

        "expired": f"{prefix}-EXPIRED",

        "future": f"{prefix}-FUTURE",

        "limited": f"{prefix}-LIMITED",

        "crud": f"{prefix}-CRUD"
    }

    with app.app_context():

        # Safety check: never insert test data into main DB
        assert app.config["TESTING"]

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

        # Create campaign
        campaign = Campaign(

            campaign_id=campaign_id,

            budget_inr=Decimal("100000.00"),

            alert_threshold_pct=80,

            start_date=today - timedelta(days=60),

            end_date=today + timedelta(days=60)
        )

        db.session.add(campaign)

        # Create test members
        for member_id in member_ids:

            member = Member(

                member_id=member_id,

                mobile_hash=sha256(
                    f"mobile-{member_id}".encode()
                ).hexdigest(),

                email_hash=sha256(
                    f"email-{member_id}".encode()
                ).hexdigest(),

                tier="Silver"
            )

            db.session.add(member)

        db.session.flush()

        # Helper to create coupons
        def make_coupon(name, **changes):

            fields = {

                "code": codes[name],

                "type": "percent_off",

                "value": Decimal("10.00"),

                "valid_from": today - timedelta(days=5),

                "valid_to": today + timedelta(days=5),

                "max_total_uses": 100,

                "per_customer_limit": 1,

                "stackable": False,

                "campaign_id": campaign_id,

                "min_basket_inr": Decimal("500.00"),

                "buy_qty": None,

                "get_qty": None
            }

            fields.update(changes)

            return Coupon(**fields)

        coupons = [

            make_coupon("percent"),

            make_coupon(
                "percent2",
                value=Decimal("20.00")
            ),

            make_coupon(
                "fixed",
                type="fixed_off",
                value=Decimal("150.00")
            ),

            make_coupon(
                "bogo",
                type="buy_x_get_y",
                value=Decimal("0.00"),
                stackable=True,
                min_basket_inr=Decimal("0.00"),
                buy_qty=2,
                get_qty=1
            ),

            make_coupon(
                "expired",
                valid_from=today - timedelta(days=10),
                valid_to=today - timedelta(days=1)
            ),

            make_coupon(
                "future",
                valid_from=today + timedelta(days=1),
                valid_to=today + timedelta(days=10)
            ),

            make_coupon(
                "limited",
                max_total_uses=1
            )
        ]

        db.session.add_all(coupons)

        db.session.commit()

    # Provide test data to every test
    try:

        yield {

            "client": app.test_client(),

            "members": member_ids,

            "codes": codes,

            "campaign_id": campaign_id,

            "today": today
        }

    finally:

        # Remove only records created by this fixture
        with app.app_context():

            db.session.execute(

                delete(CouponRedemption)
                .where(
                    CouponRedemption.code.in_(
                        list(codes.values())
                    )
                )
            )

            db.session.execute(

                delete(Coupon)
                .where(
                    Coupon.code.in_(
                        list(codes.values())
                    )
                )
            )

            db.session.execute(

                delete(Campaign)
                .where(
                    Campaign.campaign_id == campaign_id
                )
            )

            db.session.execute(

                delete(Member)
                .where(
                    Member.member_id.in_(member_ids)
                )
            )

            db.session.commit()


# Reusable validation request
def validation_payload(case, coupon_name="percent"):

    return {

        "code": case["codes"][coupon_name],

        "member_id": case["members"][0],

        "basket_total_inr": 1000,

        "items": [

            {
                "sku_id": "SKU001",
                "qty": 2,
                "unit_price": 500
            }
        ],

        "other_coupons": []
    }


# Reusable redemption request
def redemption_payload(case, coupon_name="percent"):

    return {

        "code": case["codes"][coupon_name],

        "member_id": case["members"][0],

        "txn_id": str(uuid4()),

        "discount_inr": 100
    }


# TEST 1-3: All three discount types
@pytest.mark.parametrize(

    "coupon_name, expected_discount",

    [
        ("percent", 100.0),

        ("fixed", 150.0),

        ("bogo", 100.0)
    ]
)
def test_discount_types(
    coupon_case,
    coupon_name,
    expected_discount
):

    client = coupon_case["client"]

    payload = validation_payload(
        coupon_case,
        coupon_name
    )

    if coupon_name == "bogo":

        payload["basket_total_inr"] = 450

        payload["items"] = [

            {
                "sku_id": "SKU001",
                "qty": 1,
                "unit_price": 200
            },

            {
                "sku_id": "SKU002",
                "qty": 1,
                "unit_price": 150
            },

            {
                "sku_id": "SKU003",
                "qty": 1,
                "unit_price": 100
            }
        ]

    response = client.post(
        VALIDATE_URL,
        json=payload
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["valid"] is True

    assert (
        data["discount_inr"]
        == expected_discount
    )


# TEST 4: Official T-04 - Coupon reuse
def test_t04_coupon_reuse(coupon_case):

    client = coupon_case["client"]

    payload = validation_payload(coupon_case)

    # First validation succeeds
    response = client.post(
        VALIDATE_URL,
        json=payload
    )

    assert response.status_code == 200

    assert response.get_json()["valid"] is True

    # Redeem coupon
    redemption = client.post(

        REDEEM_URL,

        json=redemption_payload(coupon_case)
    )

    assert redemption.status_code == 201

    assert "redemption_id" in redemption.get_json()

    # Validate again
    response = client.post(
        VALIDATE_URL,
        json=payload
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["valid"] is False

    assert data["reason"] == "limit reached"


# TEST 5: Official T-05 - Invalid stacking
def test_t05_invalid_stacking(coupon_case):

    payload = validation_payload(coupon_case)

    payload["other_coupons"] = [

        coupon_case["codes"]["percent2"]
    ]

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 422

    data = response.get_json()

    assert data["valid"] is False

    assert data["reason"] == "stacking not allowed"


# TEST 6: Valid stacking
def test_valid_stacking(coupon_case):

    payload = validation_payload(coupon_case)

    payload["basket_total_inr"] = 1500

    payload["items"][0]["qty"] = 3

    payload["other_coupons"] = [

        coupon_case["codes"]["bogo"]
    ]

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 200

    assert response.get_json()["valid"] is True


# TEST 7: Duplicate transaction
def test_duplicate_redemption(coupon_case):

    client = coupon_case["client"]

    payload = redemption_payload(coupon_case)

    first = client.post(
        REDEEM_URL,
        json=payload
    )

    second = client.post(
        REDEEM_URL,
        json=payload
    )

    assert first.status_code == 201

    assert second.status_code == 409

    assert second.get_json()["error"]["code"] == (
        "COUPON_ALREADY_REDEEMED"
    )


# TEST 8: Minimum basket
def test_minimum_basket(coupon_case):

    payload = validation_payload(coupon_case)

    payload["basket_total_inr"] = 300

    payload["items"][0]["qty"] = 1

    payload["items"][0]["unit_price"] = 300

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["valid"] is False

    assert data["reason"] == "minimum basket not met"


# TEST 9-10: Coupon validity dates
@pytest.mark.parametrize(

    "coupon_name, expected_reason",

    [
        ("expired", "coupon expired"),

        ("future", "coupon not yet active")
    ]
)
def test_coupon_dates(
    coupon_case,
    coupon_name,
    expected_reason
):

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=validation_payload(
            coupon_case,
            coupon_name
        )
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["valid"] is False

    assert data["reason"] == expected_reason


# TEST 11: Unknown coupon
def test_unknown_coupon(coupon_case):

    payload = validation_payload(coupon_case)

    payload["code"] = f"UNKNOWN-{uuid4().hex[:10]}"

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 200

    assert response.get_json()["valid"] is False

    assert response.get_json()["reason"] == (
        "coupon not found"
    )


# TEST 12: Unknown member
def test_unknown_member(coupon_case):

    payload = validation_payload(coupon_case)

    payload["member_id"] = str(uuid4())

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 200

    assert response.get_json()["reason"] == (
        "member not found"
    )


# TEST 13-16: Invalid input fields
@pytest.mark.parametrize(

    "field, invalid_value",

    [

        ("basket_total_inr", -100),

        ("member_id", "invalid-uuid"),

        ("items", "invalid-items"),

        ("other_coupons", "invalid-coupons")
    ]
)
def test_invalid_input(
    coupon_case,
    field,
    invalid_value
):

    payload = validation_payload(coupon_case)

    payload[field] = invalid_value

    response = coupon_case["client"].post(

        VALIDATE_URL,

        json=payload
    )

    assert response.status_code == 422

    assert "error" in response.get_json()


# TEST 17: Discount cannot exceed basket
def test_discount_cap(coupon_case):

    # Update fixed coupon minimum basket for this test
    payload = {

        "type": "fixed_off",

        "value": 150,

        "valid_from": (

            coupon_case["today"] - timedelta(days=1)

        ).isoformat(),

        "valid_to": (

            coupon_case["today"] + timedelta(days=1)

        ).isoformat(),

        "max_total_uses": 100,

        "campaign_id": coupon_case["campaign_id"],

        "min_basket_inr": 0
    }

    client = coupon_case["client"]

    code = coupon_case["codes"]["fixed"]

    updated = client.put(

        f"{CRUD_URL}/{code}",

        json=payload
    )

    assert updated.status_code == 200

    request_data = validation_payload(

        coupon_case,

        "fixed"
    )

    request_data["basket_total_inr"] = 100

    request_data["items"][0]["qty"] = 1

    request_data["items"][0]["unit_price"] = 100

    response = client.post(

        VALIDATE_URL,

        json=request_data
    )

    assert response.status_code == 200

    assert response.get_json()["discount_inr"] == 100.0


# TEST 18: Concurrent redemption
def test_concurrent_coupon_limit(app, coupon_case):

    barrier = Barrier(2)

    code = coupon_case["codes"]["limited"]

    def redeem(member_id):

        with app.test_client() as client:

            barrier.wait(timeout=10)

            response = client.post(

                REDEEM_URL,

                json={

                    "code": code,

                    "member_id": member_id,

                    "txn_id": str(uuid4()),

                    "discount_inr": 100
                }
            )

            return response.status_code

    with ThreadPoolExecutor(max_workers=2) as executor:

        results = list(

            executor.map(
                redeem,
                coupon_case["members"]
            )
        )

    assert sorted(results) == [201, 409]

    # Verify only one redemption was recorded
    with app.app_context():

        count = db.session.execute(

            select(
                func.count(CouponRedemption.id)
            )

            .where(
                CouponRedemption.code == code
            )

        ).scalar_one()

        assert count == 1


# TEST 19: Stacking enforced at redemption
def test_redemption_stacking(coupon_case):

    client = coupon_case["client"]

    payload = redemption_payload(coupon_case)

    first = client.post(

        REDEEM_URL,

        json=payload
    )

    assert first.status_code == 201

    payload["code"] = coupon_case["codes"]["percent2"]

    second = client.post(

        REDEEM_URL,

        json=payload
    )

    assert second.status_code == 422

    assert second.get_json()["error"]["code"] == (
        "STACKING_NOT_ALLOWED"
    )


# TEST 20: Complete coupon CRUD
def test_coupon_crud(coupon_case):

    client = coupon_case["client"]

    code = coupon_case["codes"]["crud"]

    payload = {

        "code": code,

        "type": "percent_off",

        "value": 10,

        "valid_from": coupon_case["today"].isoformat(),

        "valid_to": (

            coupon_case["today"] + timedelta(days=5)

        ).isoformat(),

        "max_total_uses": 10,

        "per_customer_limit": 1,

        "stackable": False,

        "campaign_id": coupon_case["campaign_id"],

        "min_basket_inr": 500
    }

    # Create
    response = client.post(

        CRUD_URL,

        json=payload
    )

    assert response.status_code == 201

    # Read
    response = client.get(
        f"{CRUD_URL}/{code}"
    )

    assert response.status_code == 200

    # Update
    payload["value"] = 15

    response = client.put(

        f"{CRUD_URL}/{code}",

        json=payload
    )

    assert response.status_code == 200

    assert Decimal(
        response.get_json()["value"]
    ) == Decimal("15.00")

    # Delete
    response = client.delete(
        f"{CRUD_URL}/{code}"
    )

    assert response.status_code == 200

    # Verify deletion
    response = client.get(
        f"{CRUD_URL}/{code}"
    )

    assert response.status_code == 404