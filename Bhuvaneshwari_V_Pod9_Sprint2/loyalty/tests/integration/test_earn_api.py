import hashlib

from datetime import date, timedelta
from uuid import uuid4

import pytest

from sqlalchemy import select, delete

from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger


EARN_URL = "/api/v1/loyalty/earn"


# Create the Flask test client
@pytest.fixture
def client(app):

    with app.app_context():

        assert (
            db.engine.url.database
            == "loyalty_sprint2_test"
        )

    return app.test_client()


# Create temporary members for testing
@pytest.fixture
def member_factory(app):

    created_members = []

    def create_member():

        member_id = str(uuid4())

        mobile_hash = hashlib.sha256(
            member_id.encode()
        ).hexdigest()

        with app.app_context():

            assert (
                db.engine.url.database
                == "loyalty_sprint2_test"
            )

            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash,
                tier="Silver"
            )

            db.session.add(member)

            db.session.commit()

            created_members.append(member_id)

        return member_id

    yield create_member

    # Remove only temporary test records
    with app.app_context():

        for member_id in created_members:

            db.session.execute(
                delete(PointsLedger).where(
                    PointsLedger.member_id == member_id
                )
            )

            db.session.execute(
                delete(Member).where(
                    Member.member_id == member_id
                )
            )

        db.session.commit()


@pytest.fixture
def member_id(member_factory):

    return member_factory()


# Official acceptance test T-01
def test_t01_earn_points(client, app, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN001",
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 201

    assert response.get_json() == {
        "points_earned": 12,
        "balance": 12
    }

    # Verify the actual MySQL ledger entry
    with app.app_context():

        entry = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "TXN001"
            )
        ).scalar_one()

        assert entry.points == 12

        assert entry.entry_type == "earn"

        assert entry.expires_at == (
            date.today() + timedelta(days=365)
        )


# Duplicate transaction prevention
def test_duplicate_transaction(client, app, member_id):

    payload = {
        "member_id": member_id,
        "source_ref": "TXN002",
        "net_amount_inr": 1250
    }

    first = client.post(EARN_URL, json=payload)

    second = client.post(EARN_URL, json=payload)

    assert first.status_code == 201

    assert second.status_code == 200

    assert second.get_json()["balance"] == 12

    # Verify that only one record exists
    with app.app_context():

        entries = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "TXN002"
            )
        ).scalars().all()

        assert len(entries) == 1


# Multiple valid earning transactions
def test_multiple_transactions(client, member_id):

    first = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN003",
            "net_amount_inr": 10000
        }
    )

    second = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN004",
            "net_amount_inr": 20000
        }
    )

    assert first.status_code == 201

    assert second.status_code == 201

    assert second.get_json()["balance"] == 300


# Purchase below minimum earning amount
def test_zero_points(client, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN005",
            "net_amount_inr": 99
        }
    )

    assert response.status_code == 201

    assert response.get_json()["points_earned"] == 0

    assert response.get_json()["balance"] == 0


# Negative amount validation
def test_negative_amount(client, app, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN006",
            "net_amount_inr": -500
        }
    )

    assert response.status_code == 422

    assert "error" in response.get_json()

    # Ensure invalid transactions are not stored
    with app.app_context():

        entry = db.session.execute(
            select(PointsLedger).where(
                PointsLedger.member_id == member_id,
                PointsLedger.source_ref == "TXN006"
            )
        ).scalar_one_or_none()

        assert entry is None


# Unknown member
def test_unknown_member(client):

    response = client.post(
        EARN_URL,
        json={
            "member_id": str(uuid4()),
            "source_ref": "TXN007",
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 404


# Invalid JSON structure
def test_invalid_json(client):

    response = client.post(
        EARN_URL,
        json=[]
    )

    assert response.status_code == 400


# Missing transaction reference
def test_missing_source_ref(client, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 400


# Invalid UUID
def test_invalid_member_id(client):

    response = client.post(
        EARN_URL,
        json={
            "member_id": "invalid-id",
            "source_ref": "TXN008",
            "net_amount_inr": 1250
        }
    )

    assert response.status_code == 400


# Missing purchase amount
def test_missing_amount(client, member_id):

    response = client.post(
        EARN_URL,
        json={
            "member_id": member_id,
            "source_ref": "TXN009"
        }
    )

    assert response.status_code == 400


# Same reference, different members
def test_same_reference_different_members(
    client,
    member_factory
):

    first_member = member_factory()

    second_member = member_factory()

    for current_member in (
        first_member,
        second_member
    ):

        response = client.post(
            EARN_URL,
            json={
                "member_id": current_member,
                "source_ref": "SHARED-TXN001",
                "net_amount_inr": 1250
            }
        )

        assert response.status_code == 201

        assert response.get_json()["balance"] == 12