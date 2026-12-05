
from datetime import datetime, timedelta

import pytest

from domain.expiry import calculate_expiry_date, create_expiry_entries
from models.points_ledger import PointsLedger


@pytest.fixture
def dates():
    return {
        "earned": datetime(2025, 1, 1),
        "now": datetime(2026, 1, 2)
    }


def create_earn(member_id, points, created_at, expires_at=None):
    return PointsLedger(
        member_id=member_id,
        entry_type="earn",
        points=points,
        created_at=created_at,
        expires_at=expires_at
    )


def create_redeem(member_id, points, created_at):
    return PointsLedger(
        member_id=member_id,
        entry_type="redeem",
        points=-points,
        created_at=created_at
    )


# 1. Test expiry date calculation
def test_calculate_expiry_date(dates):
    expiry_date = calculate_expiry_date(dates["earned"])

    assert expiry_date == dates["earned"] + timedelta(days=365)


# 2. Points that have not expired should not be expired
def test_points_not_expired():
    earned = datetime(2026, 1, 1)
    now = datetime(2026, 6, 1)

    ledger = [create_earn("M001", 500, earned)]

    result = create_expiry_entries(ledger, now)

    assert result == []


# 3. All points should expire when none are redeemed
def test_expire_all_unredeemed_points(dates):
    earn = create_earn("M001", 500, dates["earned"])

    result = create_expiry_entries([earn], dates["now"])

    assert len(result) == 1
    assert result[0].points == -500
    assert result[0].entry_type == "expire"
    assert result[0].member_id == "M001"


# 4. Only remaining points should expire after partial redemption
def test_expire_remaining_points_after_partial_redemption(dates):
    earn = create_earn("M001", 500, dates["earned"])

    redeem = create_redeem(
        "M001",
        200,
        datetime(2025, 6, 1)
    )

    result = create_expiry_entries([earn, redeem], dates["now"])

    assert len(result) == 1
    assert result[0].points == -300


# 5. Fully redeemed points should not expire again
def test_fully_redeemed_points_should_not_expire(dates):
    earn = create_earn("M001", 500, dates["earned"])

    redeem = create_redeem(
        "M001",
        500,
        datetime(2025, 6, 1)
    )

    result = create_expiry_entries([earn, redeem], dates["now"])

    assert result == []


# 6. Expiry should not affect another member's points
def test_member_isolation(dates):
    earn1 = create_earn("M001", 500, dates["earned"])
    earn2 = create_earn("M002", 300, dates["earned"])

    redeem = create_redeem(
        "M001",
        200,
        datetime(2025, 6, 1)
    )

    result = create_expiry_entries(
        [earn1, earn2, redeem],
        dates["now"]
    )

    expiry_by_member = {
        entry.member_id: entry.points for entry in result
    }

    assert expiry_by_member["M001"] == -300
    assert expiry_by_member["M002"] == -300


# 7. Running the job twice should not create duplicate entries
def test_no_duplicate_expiry_entries(dates):
    earn = create_earn("M001", 500, dates["earned"])

    ledger = [earn]

    first_result = create_expiry_entries(ledger, dates["now"])
    ledger.extend(first_result)

    second_result = create_expiry_entries(ledger, dates["now"])

    assert len(first_result) == 1
    assert second_result == []


# 8. Balance should never become negative
def test_balance_never_goes_below_zero(dates):
    earn = create_earn("M001", 500, dates["earned"])

    # Redemption is greater than the earned points.
    redeem = create_redeem(
        "M001",
        700,
        datetime(2025, 6, 1)
    )

    result = create_expiry_entries([earn, redeem], dates["now"])

    assert result == []


# 9. Points expiring exactly on the current date should expire
def test_points_expire_on_expiry_date(dates):
    earn = create_earn(
        "M001",
        500,
        dates["earned"],
        expires_at=dates["now"]
    )

    result = create_expiry_entries([earn], dates["now"])

    assert len(result) == 1
    assert result[0].points == -500


# 10. Previously expired points should not expire twice
def test_previously_expired_points_are_not_expired_again(dates):
    earn = create_earn("M001", 500, dates["earned"])

    previous_expiry = PointsLedger(
        member_id="M001",
        entry_type="expire",
        points=-500,
        source_ref=str(earn.entry_id),
        created_at=dates["now"] - timedelta(days=1)
    )

    result = create_expiry_entries(
        [earn, previous_expiry],
        dates["now"]
    )

    assert result == []
