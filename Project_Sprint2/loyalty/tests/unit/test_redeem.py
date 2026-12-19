from datetime import date, timedelta
from uuid import uuid4
import hashlib
from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger

def test_t02_redeem_points(client, app):
    """Verify that a member can redeem loyalty points and that the redeemed value, 
    updated balance, and redemption ledger entry are correct.
    Input: Balance 500; redeem 200 
    Expected result: inr_value = 50.00; balance = 300"""
    member_id = str(uuid4())
    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()

    with app.app_context():
        # Arrange: create member
        member = Member(member_id=member_id, mobile_hash=mobile_hash,email_hash=None,tier="Silver")
        db.session.add(member)

        # Add 500 earned points
        earn_entry = PointsLedger(
            member_id=member_id,
            entry_type="earn",
            points=500,
            source_ref="T02_ORDER_001",
            expires_at=date.today() + timedelta(
                days=app.config["EXPIRY_DAYS"]
            )
        )

        db.session.add(earn_entry)
        db.session.commit()

    try:
        # Act: redeem 200 points
        response = client.post("/api/v1/loyalty/redeem",
            json={
                "member_id": member_id,
                "points": 200,
                "source_ref": "T02_REDEEM_001"
            }
        )

        # Assert: response
        print("Redeem API response:", response.get_json()) #del later
        assert response.status_code == 201

        data = response.get_json()

        assert float(data["inr_value"]) == 50.00
        assert int(data["balance"]) == 300

        # Verify the redemption ledger entry
        with app.app_context():
            redemption = PointsLedger.query.filter_by(
                member_id=member_id,
                source_ref="T02_REDEEM_001",
                entry_type="redeem"
            ).one()

            assert redemption.points == -200

    finally:
        # Clean up test data
        with app.app_context():
            db.session.query(PointsLedger).filter_by(member_id=member_id).delete()
            db.session.query(Member).filter_by(member_id=member_id).delete()
            db.session.commit()
