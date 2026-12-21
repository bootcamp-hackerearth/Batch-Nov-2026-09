import uuid
from datetime import date, timedelta
from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger

BASE_URL = "/api/v1/loyalty/expiry/run"

def test_t06_points_expire_after_365_days(app, client):
    member_id = str(uuid.uuid4())
    earn_entry_id = str(uuid.uuid4())

    try:
        with app.app_context():
            member = Member(
                member_id=member_id,
                mobile_hash=f"test_{uuid.uuid4().hex}",
                tier="Silver"
            )

            earn_entry = PointsLedger(
                entry_id=earn_entry_id,
                member_id=member_id,
                entry_type="earn",
                points=100,
                source_ref="T06_TEST_EARN",
                expires_at=date.today() - timedelta(days=1)
            )

            db.session.add_all([member, earn_entry])
            db.session.commit()

            # Run the actual expiry API
            response = client.post(BASE_URL)

            assert response.status_code == 200

            # Verify expiry entry
            expiry_entry = PointsLedger.query.filter_by(
                member_id=member_id,
                entry_type="expire",
                source_ref=earn_entry_id
            ).one()

            assert expiry_entry.points == -100

            # Verify balance is zero
            balance = db.session.query(
                db.func.sum(PointsLedger.points)
            ).filter_by(member_id=member_id).scalar()
            assert balance == 0

    finally:
        with app.app_context():
            PointsLedger.query.filter_by(member_id=member_id).delete()
            Member.query.filter_by(member_id=member_id).delete()
            db.session.commit()