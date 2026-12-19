import hashlib
from datetime import date, timedelta
from uuid import uuid4
from sqlalchemy import select
from loyalty.extensions import db
from loyalty.models import Member,  PointsLedger

EARN_URL = "/api/v1/loyalty/earn"
def test_t01_earn_points(client, app):
    """T-01: Test the loyalty points earning API for a member
     Input: net_amount_inr = 1,250 Expected result: points_earned = 12"""
    # Create a temporary member
    member_id = str(uuid4())
    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()

    with app.app_context():
        member = Member(member_id=member_id, mobile_hash=mobile_hash,tier="Silver")
        db.session.add(member)
        db.session.commit()
    try:
        # Call the earn API
        response = client.post(
            EARN_URL,
            json={
                "member_id": member_id,
                "source_ref": "T01-TXN001",
                "net_amount_inr": 1250
            }
        )

        # Verify API response
        assert response.status_code == 201
        assert response.get_json() == {"points_earned": 12,"balance": 12}

        # Verify actual database entry
        with app.app_context():

            entry = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id,
                    PointsLedger.source_ref == "T01-TXN001",
                    PointsLedger.entry_type == "earn"
                )
            ).scalar_one()

            assert entry.points == 12
            assert entry.entry_type == "earn"

            expected_expiry = (
                date.today()
                + timedelta(days=app.config["EXPIRY_DAYS"])
            )

            assert entry.expires_at == expected_expiry

    finally:
        # Clean up test data
        with app.app_context():
            db.session.query(PointsLedger).filter_by(member_id=member_id).delete()
            db.session.query(Member).filter_by(member_id=member_id).delete()
            db.session.commit()
