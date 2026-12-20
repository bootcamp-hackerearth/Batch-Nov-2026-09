from datetime import date, timedelta, datetime
import uuid
from loyalty.models import Member, PointsLedger
from loyalty.extensions import db

BASE_URL = "/api/v1/loyalty/expiry/run"
# Helper functions
def create_earn_entry(member_id, points, expires_at, created_at=None):
    entry = PointsLedger(
        entry_id=str(uuid.uuid4()),
        member_id=member_id,
        entry_type="earn",
        points=points,
        source_ref=str(uuid.uuid4()),
        campaign_id=None,
        expires_at=expires_at,
        created_at=created_at or datetime.now()
    )

    db.session.add(entry)
    db.session.commit()
    return entry


def create_ledger_entry(member_id, entry_type, points, source_ref, created_at=None):
    entry = PointsLedger(entry_id=str(uuid.uuid4()), member_id=member_id,
        entry_type=entry_type, points=points,
        source_ref=source_ref, campaign_id=None,
        expires_at=None,created_at=created_at or datetime.now()
    )

    db.session.add(entry)
    db.session.commit()
    return entry


# Success: No points to expire
def test_expiry_no_points_to_expire(client):
    response = client.post(BASE_URL)

    assert response.status_code == 200
    data = response.get_json()
    assert data["message"] == "No points expired"
    assert PointsLedger.query.filter_by(entry_type="expire").count() == 0


# Success: Points expired
def test_expiry_points_to_expire(client, member):
    create_earn_entry(member.member_id,500,date.today() - timedelta(days=1))

    response = client.post(BASE_URL)
    assert response.status_code == 200
    data = response.get_json()

    assert data["message"] == "Expiry job completed successfully"
    assert data["total_points_expired"] == 500
    assert data["expired_points_by_member"][member.member_id] == 500

    expiry_entry = PointsLedger.query.filter_by(
        member_id=member.member_id,
        entry_type="expire"
    ).first()

    assert expiry_entry is not None
    assert expiry_entry.points == -500


# No duplicate expiry when the job is run again
def test_expiry_job_is_idempotent(client, member):
    create_earn_entry(
        member.member_id,
        300,
        date.today() - timedelta(days=1)
    )

    first_response = client.post(BASE_URL)
    second_response = client.post(BASE_URL)

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    second_data = second_response.get_json()

    assert second_data["message"] == "No points expired"

    assert PointsLedger.query.filter_by(
        member_id=member.member_id,
        entry_type="expire"
    ).count() == 1


# Fully redeemed expired earn lot should not create expiry entry
def test_expiry_fully_redeemed_points(client, member):
    today = date.today()

    create_earn_entry(member.member_id,500,
        today - timedelta(days=1),
        datetime.now() - timedelta(days=367)
    )

    create_ledger_entry(member.member_id, "redeem",
        -500,
        "REDEEM-001",
        datetime.now() - timedelta(days=2)
    )

    response = client.post(BASE_URL)
    assert response.status_code == 200

    data = response.get_json()
    assert data["message"] == "No points expired"

    assert PointsLedger.query.filter_by(
        member_id=member.member_id,
        entry_type="expire"
    ).count() == 0
