
import uuid

from extensions import db
from loyalty.models.points_ledger import PointsLedger


# Tests successful member registration.
def test_register_member_success(client):
    response = client.post(
        "/api/v1/members",
        json={
            "mobile": "9876543210",
            "email": "member1@example.com"
        }
    )

    assert response.status_code == 201
    assert response.get_json()["message"] == "Member registered successfully"
    assert response.get_json()["tier"] == "Silver"


# Tests retrieval of an existing member.
def test_get_member_success(client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543211"}
    )

    member_id = register_response.get_json()["member_id"]

    response = client.get(f"/api/v1/members/{member_id}")

    assert response.status_code == 200
    assert response.get_json()["member_id"] == member_id
    assert response.get_json()["tier"] == "Silver"


# Tests that duplicate mobile registration is rejected.
def test_register_duplicate_mobile(client):
    member_data = {"mobile": "9876543212"}

    client.post("/api/v1/members", json=member_data)

    response = client.post("/api/v1/members", json=member_data)

    assert response.status_code == 409


# Tests registration with an empty mobile number.
def test_register_member_with_empty_mobile(client):
    response = client.post(
        "/api/v1/members",
        json={"mobile": ""}
    )

    assert response.status_code == 400


# Tests retrieval using a member ID that does not exist.
def test_get_unknown_member(client):
    unknown_id = str(uuid.uuid4())

    response = client.get(f"/api/v1/members/{unknown_id}")

    assert response.status_code == 404


# Tests retrieval of total points earned by a member.
def test_get_member_earned_points(app, client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543213"}
    )

    member_id = register_response.get_json()["member_id"]

    # Add two original earning transactions.
    with app.app_context():
        db.session.add_all([
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=500,
                source_ref="TXN-EARN-001"
            ),
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=300,
                source_ref="TXN-EARN-002"
            )
        ])
        db.session.commit()

    response = client.get(
        f"/api/v1/loyalty/members/{member_id}/earned"
    )

    assert response.status_code == 200
    assert response.get_json()["total_points_earned"] == 800


# Tests that a member without earning transactions has zero earned points.
def test_get_member_earned_points_without_transactions(client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543214"}
    )

    member_id = register_response.get_json()["member_id"]

    response = client.get(
        f"/api/v1/loyalty/members/{member_id}/earned"
    )

    assert response.status_code == 200
    assert response.get_json()["total_points_earned"] == 0


# Tests that earning reversals are subtracted from total earned points.
def test_get_member_earned_points_after_reversal(app, client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543215"}
    )

    member_id = register_response.get_json()["member_id"]

    # Add an earning transaction and its negative reversal.
    with app.app_context():
        db.session.add_all([
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=500,
                source_ref="TXN-EARN-003"
            ),
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="reverse",
                points=-200,
                source_ref="TXN-EARN-003"
            ),
            # Restored redemption points are not new earned points.
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="reverse",
                points=100,
                source_ref="TXN-REDEEM-001"
            )
        ])
        db.session.commit()

    response = client.get(
        f"/api/v1/loyalty/members/{member_id}/earned"
    )

    assert response.status_code == 200
    assert response.get_json()["total_points_earned"] == 300


# Tests retrieval of a member's complete points ledger.
def test_get_member_ledger(app, client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543216"}
    )

    member_id = register_response.get_json()["member_id"]

    # Add different types of points transactions.
    with app.app_context():
        db.session.add_all([
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=500,
                source_ref="TXN-LEDGER-001"
            ),
            PointsLedger(
                entry_id=str(uuid.uuid4()),
                member_id=member_id,
                entry_type="redeem",
                points=-200,
                source_ref="TXN-LEDGER-002"
            )
        ])
        db.session.commit()

    response = client.get(
        f"/api/v1/loyalty/members/{member_id}/ledger"
    )

    data = response.get_json()

    assert response.status_code == 200
    assert data["member_id"] == member_id
    assert data["total_transactions"] == 2
    assert len(data["transactions"]) == 2


# Tests retrieval of an empty points ledger.
def test_get_member_empty_ledger(client):
    register_response = client.post(
        "/api/v1/members",
        json={"mobile": "9876543217"}
    )

    member_id = register_response.get_json()["member_id"]

    response = client.get(
        f"/api/v1/loyalty/members/{member_id}/ledger"
    )

    data = response.get_json()

    assert response.status_code == 200
    assert data["total_transactions"] == 0
    assert data["transactions"] == []


# Tests ledger retrieval for an unknown member.
def test_get_unknown_member_ledger(client):
    unknown_id = str(uuid.uuid4())

    response = client.get(
        f"/api/v1/loyalty/members/{unknown_id}/ledger"
    )

    assert response.status_code == 404
