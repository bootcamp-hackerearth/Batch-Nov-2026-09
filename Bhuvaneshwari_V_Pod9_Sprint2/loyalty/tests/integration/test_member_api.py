import hashlib
import secrets
from uuid import uuid4

import pytest
from sqlalchemy import select
from loyalty.extensions import db
from loyalty.models.member import Member


BASE_URL = "/api/v1/loyalty/members"


# Create a Flask test client
@pytest.fixture
def client(app):
    return app.test_client()


# Generate temporary member data
@pytest.fixture
def member_payload(app):

    with app.app_context():

        # Ensure we are using the testing database
        assert db.engine.url.database == "loyalty_sprint2_test"

        while True:

            mobile = "9" + f"{secrets.randbelow(10**9):09d}"

            mobile_hash = hashlib.sha256(
                mobile.encode()
            ).hexdigest()

            existing = db.session.execute(
                select(Member).where(
                    Member.mobile_hash == mobile_hash
                )
            ).scalar_one_or_none()

            if existing is None:
                break

    payload = {
        "mobile": mobile,
        "email": f"test{mobile}@example.com"
    }

    try:

        yield payload

    finally:

        # Remove temporary records after testing
        with app.app_context():

            member = db.session.execute(
                select(Member).where(
                    Member.mobile_hash == mobile_hash
                )
            ).scalar_one_or_none()

            if member is not None:

                db.session.delete(member)
                db.session.commit()


# Test 1: Register a member successfully
def test_register_member(client, app, member_payload):

    response = client.post(
        BASE_URL,
        json=member_payload
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["member"]["tier"] == "Silver"

    member_id = data["member"]["member_id"]

    # Verify that the member is stored in MySQL
    with app.app_context():

        member = db.session.get(Member, member_id)

        assert member is not None

        expected_hash = hashlib.sha256(
            member_payload["mobile"].encode()
        ).hexdigest()

        assert member.mobile_hash == expected_hash

        assert member.mobile_hash != member_payload["mobile"]


# Test 2: Retrieve an existing member
def test_get_member(client, member_payload):

    registration = client.post(
        BASE_URL,
        json=member_payload
    )

    assert registration.status_code == 201

    member_id = registration.get_json()["member"]["member_id"]

    response = client.get(
        f"{BASE_URL}/{member_id}"
    )

    assert response.status_code == 200

    assert response.get_json()["member"]["member_id"] == member_id


# Test 3: Prevent duplicate registration
def test_duplicate_member(client, member_payload):

    first_response = client.post(
        BASE_URL,
        json=member_payload
    )

    second_response = client.post(
        BASE_URL,
        json=member_payload
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert "error" in second_response.get_json()


# Test 4: Prevent duplicate mobile with country code
def test_mobile_normalization(client, member_payload):

    first_response = client.post(
        BASE_URL,
        json=member_payload
    )

    updated_payload = member_payload.copy()

    updated_payload["mobile"] = "+91" + member_payload["mobile"]

    second_response = client.post(
        BASE_URL,
        json=updated_payload
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


# Tests 5-9: Reject invalid input
@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"mobile": 9876543210},
        {"mobile": "12345"},
        {
            "mobile": "9876543210",
            "email": "invalid-email"
        }
    ]
)
def test_invalid_member_input(client, payload):

    response = client.post(
        BASE_URL,
        json=payload
    )

    assert response.status_code == 400

    assert "error" in response.get_json()


# Test 10: Unknown member
def test_member_not_found(client):

    unknown_id = str(uuid4())

    response = client.get(
        f"{BASE_URL}/{unknown_id}"
    )

    assert response.status_code == 404

    assert "error" in response.get_json()


# Test 11: Invalid member ID format
def test_invalid_member_id(client):

    response = client.get(
        f"{BASE_URL}/invalid-id"
    )

    assert response.status_code == 404

    assert response.is_json


# Test 12: Allow configured frontend origin
def test_cors_allowed_origin(client):

    response = client.options(
        BASE_URL,
        headers={
            "Origin": "http://localhost:5001",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.headers.get(
        "Access-Control-Allow-Origin"
    ) == "http://localhost:5001"


# Test 13: Reject an unapproved frontend origin
def test_cors_unapproved_origin(client):

    response = client.options(
        BASE_URL,
        headers={
            "Origin": "https://unknown-website.example",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert "Access-Control-Allow-Origin" not in response.headers


# Test 14: Register without optional email
def test_register_without_email(client, app, member_payload):

    response = client.post(
        BASE_URL,
        json={
            "mobile": member_payload["mobile"]
        }
    )

    assert response.status_code == 201

    member_id = response.get_json()["member"]["member_id"]

    with app.app_context():

        member = db.session.get(Member, member_id)

        assert member is not None
        assert member.email_hash is None