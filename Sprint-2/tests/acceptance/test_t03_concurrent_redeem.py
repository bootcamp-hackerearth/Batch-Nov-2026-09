
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from extensions import db
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import (
    PointsRedemptionAllocation
)


def test_t03_concurrent_redemption_acceptance(app, client):
    # Run the concurrency scenario 20 times.
    for attempt in range(20):
        mobile = f"920000{attempt:04d}"

        # Register a member.
        member_response = client.post(
            "/api/v1/members",
            json={"mobile": mobile}
        )

        assert member_response.status_code == 201
        member_id = member_response.get_json()["member_id"]

        # Give the member 300 points.
        earn_response = client.post(
            "/api/v1/loyalty/earn",
            json={
                "member_id": member_id,
                "source_ref": f"T03-EARN-{attempt}",
                "net_amount_inr": 30000
            }
        )

        assert earn_response.status_code == 201
        assert earn_response.get_json()["balance"] == 300

        # Synchronize both redemption requests.
        barrier = Barrier(2)

        def redeem_points(source_ref):
            with app.test_client() as concurrent_client:
                barrier.wait(timeout=15)

                response = concurrent_client.post(
                    "/api/v1/loyalty/redeem",
                    json={
                        "member_id": member_id,
                        "points": 200,
                        "source_ref": source_ref
                    }
                )

                return response.status_code

        # Send both redemption requests simultaneously.
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                redeem_points,
                f"T03-REDEEM-A-{attempt}"
            )
            second = executor.submit(
                redeem_points,
                f"T03-REDEEM-B-{attempt}"
            )

            statuses = [first.result(), second.result()]

        print(f"\nAttempt: {attempt + 1}")
        print("Redemption statuses:", statuses)

        assert statuses.count(201) == 1
        assert statuses.count(409) == 1

        # Inspect the saved ledger and allocation records.
        with app.app_context():
            ledger_entries = PointsLedger.query.filter_by(
                member_id=member_id
            ).all()

            allocations = (
                PointsRedemptionAllocation.query
                .join(
                    PointsLedger,
                    PointsRedemptionAllocation.redeem_entry_id
                    == PointsLedger.entry_id
                )
                .filter(PointsLedger.member_id == member_id)
                .all()
            )

            print("Ledger entries:")
            for entry in ledger_entries:
                print(entry.entry_type, entry.points, entry.source_ref)

            print("Allocation records:")
            for allocation in allocations:
                print(
                    allocation.points_allocated,
                    allocation.points_reversed
                )

        # Verify the final balance.
        balance_response = client.get(
            f"/api/v1/loyalty/members/{member_id}/balance"
        )

        assert balance_response.status_code == 200

        final_balance = balance_response.get_json()["balance"]
        print("Final balance:", final_balance)

        assert final_balance == 100
