import uuid
from datetime import date, timedelta
from decimal import Decimal
import pytest
from loyalty.extensions import db
from loyalty.models import Member, Coupon, CouponRedemption

BASE_URL = "/api/v1/coupons/redeem"
#helper fns. 
def valid_payload(member_id, code="TEST10", txn_id=None):
    return {
        "code": code,
        "member_id": member_id,
        "txn_id": txn_id or str(uuid.uuid4()),
        "discount_inr": 100
    }

def create_redemption(code,member_id, txn_id=None,value_applied=100):
    redemption = CouponRedemption(
        id=str(uuid.uuid4()),
        code=code,
        member_id=member_id,
        txn_id=txn_id or str(uuid.uuid4()),
        value_applied=Decimal(str(value_applied))
    )

    db.session.add(redemption)
    db.session.commit()
    return redemption


#Successfully redeem a valid coupon
def test_redeem_valid_coupon(client, member, coupon_factory):
    coupon_factory(code="VALID10",coupon_type="percent_off",value=10)

    payload = valid_payload(member.member_id, "VALID10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 201

    data = response.get_json()
    assert "redemption_id" in data

    redemption = db.session.get(
        CouponRedemption,
        data["redemption_id"]
    )

    assert redemption is not None
    assert redemption.code == "VALID10"
    assert redemption.member_id == member.member_id
    assert redemption.txn_id == payload["txn_id"]


# Member does not exist
def test_redeem_coupon_member_not_found(client, coupon_factory):
    coupon_factory(
        code="VALID10",
        coupon_type="percent_off",
        value=10
    )

    payload = valid_payload(
        str(uuid.uuid4()),
        "VALID10"
    )

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 404, "Unknown member should return HTTP 404"

    data = response.get_json()
    assert data["error"] == "Member not found"
    assert CouponRedemption.query.count() == 0


# Coupon does not exist
def test_redeem_coupon_not_found(client, member):
    payload = valid_payload(
        member.member_id,
        "UNKNOWN"
    )

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 404, "Unknown coupon should return HTTP 404"

    data = response.get_json()
    assert data["error"] == "Coupon not found"
    assert CouponRedemption.query.count() == 0, "Unknown coupon must not create a redemption"


# Coupon has expired
def test_redeem_expired_coupon(client, member, coupon_factory):
    coupon_factory(
        code="EXPIRED10",
        coupon_type="percent_off",
        value=10,
        valid_from=date.today() - timedelta(days=20),
        valid_to=date.today() - timedelta(days=1)
    )

    payload = valid_payload(member.member_id,"EXPIRED10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 409
    data = response.get_json()
    assert data["error"] == "Coupon expired"
    assert CouponRedemption.query.count() == 0, "Expired coupon must not be redeemed"


# Coupon is not yet valid
def test_redeem_coupon_not_yet_valid(client, member, coupon_factory):
    coupon_factory(
        code="FUTURE10",
        coupon_type="percent_off",
        value=10,
        valid_from=date.today() + timedelta(days=1),
        valid_to=date.today() + timedelta(days=20)
    )

    payload = valid_payload(member.member_id,"FUTURE10")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 409

    data = response.get_json()
    assert data["error"] == "Coupon not yet valid"
    assert CouponRedemption.query.count() == 0, "Future coupon must not be redeemed"


# Duplicate redemption for same code and transaction
def test_redeem_duplicate_transaction(client, member, coupon_factory):
    coupon_factory(
        code="DUPLICATE10",
        coupon_type="percent_off",
        value=10
    )

    txn_id = str(uuid.uuid4())

    create_redemption(
        code="DUPLICATE10",
        member_id=member.member_id,
        txn_id=txn_id
    )

    payload = valid_payload(
        member.member_id,
        "DUPLICATE10",
        txn_id
    )

    response = client.post(BASE_URL, json=payload)

    assert response.status_code == 409

    data = response.get_json()
    assert data["error"] == "Coupon already used on this transaction"

    assert CouponRedemption.query.filter_by(
        code="DUPLICATE10",
        txn_id=txn_id
    ).count() == 1, "Duplicate request must not create another redemption"


# Coupon total usage limit reached
def test_redeem_coupon_total_usage_limit(client, member, coupon_factory):
    coupon_factory(
        code="MAXUSE10",
        coupon_type="percent_off",
        value=10,
        max_total_uses=1,
        per_customer_limit=5
    )

    another_member = Member(
        member_id=str(uuid.uuid4()),
        mobile_hash=uuid.uuid4().hex.ljust(64, "0"),
        email_hash=None,
        tier="Silver"
    )

    db.session.add(another_member)
    db.session.commit()

    create_redemption(
        code="MAXUSE10",
        member_id=another_member.member_id
    )

    payload = valid_payload(
        member.member_id,
        "MAXUSE10"
    )

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 409

    data = response.get_json()
    assert data["error"] == "coupon exhausted"
    assert CouponRedemption.query.filter_by(code="MAXUSE10").count() == 1

# Member-specific usage limit reached
def test_redeem_coupon_per_customer_limit(client, member, coupon_factory):
    coupon_factory(code="CUSTOMERLIMIT",
        coupon_type="percent_off",value=10,
        max_total_uses=10,per_customer_limit=1
    )

    create_redemption(code="CUSTOMERLIMIT",member_id=member.member_id)

    payload = valid_payload(member.member_id,"CUSTOMERLIMIT")

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 409
    data = response.get_json()
    assert data["error"] == "limit reached"
    assert CouponRedemption.query.filter_by(
        code="CUSTOMERLIMIT",
        member_id=member.member_id
    ).count() == 1, "Rejected redemption must not create another member redemption"


# Stacking conflict with another coupon
def test_redeem_coupon_stacking_conflict(client, member, coupon_factory):
    coupon_factory(code="NOSTACK",
        coupon_type="percent_off",
        value=10,
        stackable=False
    )

    coupon_factory(code="OTHER",
        coupon_type="fixed_off",
        value=50,
        stackable=False
    )

    txn_id = str(uuid.uuid4())

    create_redemption(
        code="OTHER",
        member_id=member.member_id,
        txn_id=txn_id
    )

    payload = valid_payload(
        member.member_id,
        "NOSTACK",
        txn_id
    )

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 409

    data = response.get_json()
    assert data["error"] == "Stacking not allowed"
    assert CouponRedemption.query.filter_by(
        code="NOSTACK",
        txn_id=txn_id
    ).count() == 0, "Stacking conflict must not create a redemption record"


#  10: Invalid request data
@pytest.mark.parametrize(
    "invalid_change,expected_message",
    [
        ("missing_code", "Missing required fields"),
        ("missing_member_id", "Missing required fields"),
        ("missing_txn_id", "Missing required fields"),
        ("missing_discount", "Missing required fields"),
        ("empty_code", "Invalid request fields"),
        ("negative_discount", "Invalid discount amount")
    ]
)
def test_redeem_coupon_invalid_request(client, member, coupon_factory, invalid_change, expected_message):
    coupon_factory(
        code="VALID10",
        coupon_type="percent_off",
        value=10
    )

    payload = valid_payload(member.member_id,"VALID10")

    if invalid_change == "missing_code":
        del payload["code"]

    elif invalid_change == "missing_member_id":
        del payload["member_id"]

    elif invalid_change == "missing_txn_id":
        del payload["txn_id"]

    elif invalid_change == "missing_discount":
        del payload["discount_inr"]

    elif invalid_change == "empty_code":
        payload["code"] = ""

    elif invalid_change == "negative_discount":
        payload["discount_inr"] = -100

    response = client.post(BASE_URL, json=payload)
    assert response.status_code == 422, f"Invalid request '{invalid_change}' should return HTTP 422"

    data = response.get_json()
    assert data["error"] == expected_message, f"Invalid request '{invalid_change}' returned an unexpected error message"

    assert CouponRedemption.query.count() == 0, "Invalid request must not create a redemption"
