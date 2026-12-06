from datetime import date
import pytest

from loyalty.domain.redeem import redeem_fifo
from loyalty.models.member import Member
from loyalty.domain.tiers import default_tier

today = date(2026, 12, 4)

entries = [
    {
        "entry_id": "E001",
        "available_points": 500,
        "created_at": date(2026, 12, 1),
        "expires_at": date(2027, 12, 1)
    }
]


def test_default_tier():
    assert default_tier() == "Silver"


def test_member_tier():
    member = Member("M001", "mobile_hash", "email_hash")
    assert member.tier == "Silver"


def test_minimum_points():
    with pytest.raises(ValueError, match="Minimum"):
        redeem_fifo(entries, 100, today)


def test_multiple_of_fifty():
    with pytest.raises(ValueError, match="multiples"):
        redeem_fifo(entries, 225, today)


def test_successful_redemption():
    result = redeem_fifo(entries, 200, today)
    assert result["discount"] == 50
    assert result["balance"] == 300


def test_insufficient_points():
    with pytest.raises(ValueError, match="Insufficient"):
        redeem_fifo(entries, 600, today)


def test_full_redemption():
    result = redeem_fifo(entries, 500, today)
    assert result["balance"] == 0
    assert result["discount"] == 125