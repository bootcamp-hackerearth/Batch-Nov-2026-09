
from datetime import date
from decimal import Decimal

from loyalty.domain.redeem import redeem_points_fifo


def sample_earn_entries():
    return [
        {
            "points": 100,
            "used_points": 0,
            "created_at": date(2026, 12, 1),
            "expires_at": date(2027, 12, 1),
            "source_ref": "TXN001"
        },
        {
            "points": 200,
            "used_points": 0,
            "created_at": date(2026, 12, 5),
            "expires_at": date(2027, 12, 5),
            "source_ref": "TXN002"
        },
        {
            "points": 200,
            "used_points": 0,
            "created_at": date(2026, 12, 10),
            "expires_at": date(2027, 12, 10),
            "source_ref": "TXN003"
        }
    ]


def test_redeem_points_fifo():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        200,
        date(2026, 12, 15)
    )

    assert result["success"] is True
    assert result["points_redeemed"] == 200
    assert result["inr_value"] == Decimal("50.00")
    assert result["available_points"] == 500
    assert result["remaining_balance"] == 300


def test_fifo_consumes_oldest_points_first():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        200,
        date(2026, 12, 15)
    )

    assert result["allocations"][0]["source_ref"] == "TXN001"
    assert result["allocations"][0]["points_used"] == 100

    assert result["allocations"][1]["source_ref"] == "TXN002"
    assert result["allocations"][1]["points_used"] == 100


def test_expired_points_are_not_used():
    entries = sample_earn_entries()

    entries[0]["expires_at"] = date(2026, 12, 10)

    result = redeem_points_fifo(
        entries,
        200,
        date(2026, 12, 15)
    )

    assert result["success"] is True
    assert result["available_points"] == 400
    assert result["remaining_balance"] == 200

    assert all(
        allocation["source_ref"] != "TXN001"
        for allocation in result["allocations"]
    )


def test_insufficient_points():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        600,
        date(2026, 12, 15)
    )

    assert result["success"] is False
    assert result["reason"] == "Insufficient points"
    assert result["available_points"] == 500


def test_minimum_redemption_rule():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        150,
        date(2026, 12, 15)
    )

    assert result["success"] is False
    assert result["reason"] == "Minimum redemption is 200 points"


def test_multiple_of_50_rule():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        225,
        date(2026, 12, 15)
    )

    assert result["success"] is False
    assert result["reason"] == "Points must be in multiples of 50"


def test_points_must_be_integer():
    entries = sample_earn_entries()

    result = redeem_points_fifo(
        entries,
        200.5,
        date(2026, 12, 15)
    )

    assert result["success"] is False
    assert result["reason"] == "Points must be an integer"


def test_original_entries_are_not_modified():
    entries = sample_earn_entries()

    original_entries = [entry.copy() for entry in entries]

    redeem_points_fifo(
        entries,
        200,
        date(2026, 12, 15)
    )

    assert entries == original_entries
