import uuid
from datetime import date, datetime, time, timedelta
from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.domain.expiry import expire_points as domain_expire_points
from loyalty.api import expiry_routes

BASE_URL = "/api/v1/loyalty/expiry/run"

def test_t06_points_expire_after_365_days(app, client, monkeypatch):
    member_id = str(uuid.uuid4())
    earn_entry_id = str(uuid.uuid4())

    day_0 = date(2026, 1, 1)
    day_366 = day_0 + timedelta(days=366)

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
                expires_at=day_0 + timedelta(days=365),
                created_at=datetime.combine(day_0, time(10, 0))
            )

            db.session.add_all([member, earn_entry])
            db.session.commit()

            # Simulate running the expiry API on day 366.
            monkeypatch.setattr(
                expiry_routes,
                "expire_points",
                lambda: domain_expire_points(today=day_366)
            )

            response = client.post(BASE_URL)

            assert response.status_code == 200

            data = response.get_json()
            assert data["total_points_expired"] == 100
            assert data["expired_points_by_member"][member_id] == 100

            # Verify expiry ledger entry.
            expiry_entry = PointsLedger.query.filter_by(
                member_id=member_id,
                entry_type="expire",
                source_ref=earn_entry_id
            ).one()

            assert expiry_entry.points == -100

            # Verify no points remain.
            balance = db.session.query(
                db.func.sum(PointsLedger.points)
            ).filter_by(member_id=member_id).scalar()

            assert balance == 0

            expiry_count = PointsLedger.query.filter_by(
                member_id=member_id,
                entry_type="expire",
                source_ref=earn_entry_id
            ).count()

            assert expiry_count == 1

    finally:
        with app.app_context():
            PointsLedger.query.filter_by(member_id=member_id).delete()
            Member.query.filter_by(member_id=member_id).delete()
            db.session.commit()