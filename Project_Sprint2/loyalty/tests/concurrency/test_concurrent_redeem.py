import hashlib
from datetime import date, timedelta
from uuid import uuid4
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor
from loyalty.extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.domain.balance import calculate_member_balance

def test_t03_concurrent_redemption(app):
    def test_t03_concurrent_redemption(app): 
        """Verify that concurrent redemption requests prevent overspending and allow only 
        one successful redemption.
        Input: Balance 300; two requests of 200 at the same moment
        Expected Result: One succeeds with balance 100; the other returns 409"""
    member_id = str(uuid4())
    mobile_hash = hashlib.sha256(member_id.encode()).hexdigest()

    # Arrange: create member with 300 points
    with app.app_context():
        member = Member(member_id=member_id, mobile_hash=mobile_hash,email_hash=None, tier="Silver")
        db.session.add(member)

        earn_entry = PointsLedger(
            member_id=member_id,
            entry_type="earn",
            points=300,
            source_ref="T03_ORDER_001",
            expires_at=date.today() + timedelta(
                days=app.config["EXPIRY_DAYS"]
            )
        )

        db.session.add(earn_entry)
        db.session.commit()

    barrier = Barrier(2)

    def redeem_request(source_ref):
        with app.test_client() as test_client:
            barrier.wait(timeout=15)

            return test_client.post(
                "/api/v1/loyalty/redeem",
                json={"member_id": member_id, "points": 200, "source_ref": source_ref}
            )

    try:
        # Act: send two requests concurrently
        with ThreadPoolExecutor(max_workers=2) as executor:

            future1 = executor.submit(redeem_request,"T03_REDEEM_001")
            future2 = executor.submit(redeem_request,"T03_REDEEM_002")

            response1 = future1.result(timeout=30)
            response2 = future2.result(timeout=30)

        # Assert: exactly one succeeds and one fails
        statuses = sorted([response1.status_code, response2.status_code])

        assert statuses == [201, 409]

        successful_response = (
            response1 if response1.status_code == 201
            else response2
        )

        data = successful_response.get_json()

        assert float(data["inr_value"]) == 50.00
        assert int(data["balance"]) == 100

        # Verify final database balance
        with app.app_context():
            entries = PointsLedger.query.filter_by(
                member_id=member_id).all()

            final_balance = calculate_member_balance(entries)
            assert final_balance == 100

            redemption_count = PointsLedger.query.filter_by(
                member_id=member_id,
                entry_type="redeem"
            ).count()

            assert redemption_count == 1

    finally:
        # Clean up test data
        with app.app_context():

            db.session.query(PointsLedger).filter_by(
                member_id=member_id
            ).delete()

            db.session.query(Member).filter_by(
                member_id=member_id
            ).delete()

            db.session.commit()
