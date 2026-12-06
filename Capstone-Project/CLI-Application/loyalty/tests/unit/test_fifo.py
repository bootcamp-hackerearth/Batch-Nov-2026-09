from datetime import date
import pytest
from loyalty.domain.redeem import redeem_fifo


def test_fifo():
    entries = [
        {
            "entry_id": "E001",
            "available_points": 500,
            "created_at": date(2026, 12, 1),
            "expires_at": date(2027, 12, 1)
        }
    ]

    result = redeem_fifo(entries, 200, date(2026, 12, 3))

    assert result["balance"] == 300
    assert result["discount"] == 50
    assert entries[0]["available_points"] == 500

    with pytest.raises(ValueError):
        redeem_fifo(entries, 600, date(2026, 12, 3))