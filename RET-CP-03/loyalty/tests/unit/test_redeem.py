from datetime import datetime, date
from loyalty.models import PointsLedger
from loyalty.domain.redeem import redeem_points, Rule2Exception
import pytest 
def test_redeem_points():
    earn_entries = [
        PointsLedger("E001", "M001", "earn", 300, "T001",
            created_at=datetime(2026, 1, 1),expires_at=date(2027, 1, 1)),
        PointsLedger("E002", "M001", "earn", 200, "T002",
            created_at=datetime(2026, 2, 1), expires_at=date(2027, 2, 1))
    ]
    redemption_entries = []
    result = redeem_points(earn_entries, redemption_entries,200,date(2026, 12, 3))

    assert result["success"] is True
    assert result["redeem_points"] == -200
    assert result["inr_value"] == 50


def test_concurrent_redemption():
    earn_entries = [
        PointsLedger("E001", "M001", "earn", 300, "T001",
            created_at=datetime(2026, 1, 1),expires_at=date(2027, 1, 1))
    ]
    redemption_entries = []

    # First request redeems 200 points
    first_result = redeem_points(earn_entries, redemption_entries, 200, 
                                 date(2026, 12, 3))
    assert first_result["success"] is True

    # Record the first redemption
    for allocation in first_result["allocations"]:
        redemption_entries.append(
            PointsLedger("R001", "M001", "redeem",-allocation["points_used"],
                allocation["entry_id"])
        )

    # Second request tries to redeem another 200 points
    second_result = redeem_points(earn_entries, redemption_entries, 200, 
                                  date(2026, 12, 3))
    assert second_result["success"] is False
    assert second_result["reason"] == "insufficient points"