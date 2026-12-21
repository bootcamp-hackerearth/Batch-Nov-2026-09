
from datetime import date, timedelta

from extensions import db
from loyalty.models import PointsLedger
from loyalty.jobs.expiry import run_expiry_job


def test_t06_points_expiry_acceptance(app, client):
    # Register a member.
    member_response = client.post(
        "/api/v1/members",
        json={"mobile": "9300000006"}
    )

    assert member_response.status_code == 201
    member_id = member_response.get_json()["member_id"]

    # Earn 100 points.
    earn_response = client.post(
        "/api/v1/loyalty/earn",
        json={
            "member_id": member_id,
            "source_ref": "T06-EXPIRY-EARN-001",
            "net_amount_inr": 10000
        }
    )

    assert earn_response.status_code == 201
    assert earn_response.get_json()["points_earned"] == 100

    # Simulate the expiry date passing.
    with app.app_context():
        earn_entry = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref="T06-EXPIRY-EARN-001",
            entry_type="earn"
        ).first()

        assert earn_entry is not None

        earn_entry_id = earn_entry.entry_id
        earn_entry.expires_at = date.today() - timedelta(days=1)
        db.session.commit()

    # Run the expiry job.
    with app.app_context():
        result = run_expiry_job()

    assert result["expired_entries"] == 1
    assert result["expired_points"] == 100

    # Verify the official balance endpoint.
    balance_response = client.get(
        f"/api/v1/loyalty/members/{member_id}/balance"
    )

    assert balance_response.status_code == 200
    assert balance_response.get_json()["balance"] == 0

    # Verify the negative expiry ledger entry.
    with app.app_context():
        expiry_source_ref = f"expiry:{earn_entry_id}"

        expiry_entries = PointsLedger.query.filter_by(
            member_id=member_id,
            entry_type="expire",
            source_ref=expiry_source_ref
        ).all()

        assert len(expiry_entries) == 1
        assert expiry_entries[0].points == -100

        # Running the job again must not create another expiry entry.
        second_result = run_expiry_job()

        assert second_result["expired_entries"] == 0
        assert second_result["expired_points"] == 0

        expiry_count = PointsLedger.query.filter_by(
            member_id=member_id,
            entry_type="expire",
            source_ref=expiry_source_ref
        ).count()

        assert expiry_count == 1
