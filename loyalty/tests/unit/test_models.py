
from datetime import date, datetime
from uuid import UUID, uuid4
from dataclasses import FrozenInstanceError

import pytest

from loyalty.domain.models import Member, PointsLedger


# Member tests

def test_member_creation():
    member = Member(
        member_id=UUID("11111111-1111-1111-1111-111111111111"),
        mobile_hash="mobile_hash_123",
        email_hash="email_hash_123"
    )

    assert member.member_id == UUID(
        "11111111-1111-1111-1111-111111111111"
    )
    assert member.mobile_hash == "mobile_hash_123"
    assert member.email_hash == "email_hash_123"
    assert member.tier == "Silver"
    assert isinstance(member.created_at, datetime)


def test_member_default_values():
    member = Member(
        member_id=uuid4(),
        mobile_hash="mobile_hash_456"
    )

    assert member.email_hash is None
    assert member.tier == "Silver"


# PointsLedger tests

def test_points_ledger_creation():
    ledger = PointsLedger(
        entry_id=UUID("22222222-2222-2222-2222-222222222222"),
        member_id=UUID("11111111-1111-1111-1111-111111111111"),
        entry_type="earn",
        points=100,
        source_ref="TXN001",
        campaign_id="CAMP001",
        expires_at=date(2027, 12, 3)
    )

    assert ledger.entry_type == "earn"
    assert ledger.points == 100
    assert ledger.source_ref == "TXN001"
    assert ledger.campaign_id == "CAMP001"
    assert ledger.expires_at == date(2027, 12, 3)
    assert isinstance(ledger.created_at, datetime)


def test_points_ledger_default_values():
    ledger = PointsLedger(
        entry_id=uuid4(),
        member_id=uuid4(),
        entry_type="earn",
        points=100,
        source_ref="TXN002"
    )

    assert ledger.campaign_id is None
    assert ledger.expires_at is None
    assert isinstance(ledger.created_at, datetime)


def test_points_ledger_is_immutable():
    ledger = PointsLedger(
        entry_id=uuid4(),
        member_id=uuid4(),
        entry_type="earn",
        points=100,
        source_ref="TXN003"
    )

    with pytest.raises(FrozenInstanceError):
        ledger.points = 200
