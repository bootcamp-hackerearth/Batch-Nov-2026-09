
from datetime import datetime, timedelta, timezone

from loyalty.models import Member, PointsLedger
from loyalty.config import EXPIRY_DAYS


def test_member_creation():
    member = Member("M001", "mobile_hash", "email_hash")

    assert member.member_id == "M001"
    assert member.mobile_hash == "mobile_hash"
    assert member.email_hash == "email_hash"


def test_default_membership_tier():
    member = Member("M001", "mobile_hash", "email_hash")

    assert member.tier == "Silver"


def test_custom_membership_tier():
    member = Member(
        "M002", "mobile_hash", "email_hash", tier="Gold"
    )

    assert member.tier == "Gold"


def test_member_created_at():
    member = Member("M001", "mobile_hash", "email_hash")

    assert isinstance(member.created_at, datetime)
    assert member.created_at.tzinfo is not None


def test_earn_ledger_entry():
    entry = PointsLedger(
        "E001", "M001", "earn", 500, "TXN001"
    )

    assert entry.entry_id == "E001"
    assert entry.member_id == "M001"
    assert entry.entry_type == "earn"
    assert entry.points == 500
    assert entry.source_ref == "TXN001"


def test_earn_expiry_date():
    created_at = datetime(
        2026, 12, 3, tzinfo=timezone.utc
    )

    entry = PointsLedger(
        "E001",
        "M001",
        "earn",
        500,
        "TXN001",
        created_at=created_at
    )

    assert entry.expires_at == (
        created_at + timedelta(days=EXPIRY_DAYS)
    )


def test_redeem_ledger_entry():
    entry = PointsLedger(
        "E002", "M001", "redeem", -200, "TXN002"
    )

    assert entry.points == -200
    assert entry.expires_at is None


def test_expire_ledger_entry():
    entry = PointsLedger(
        "E003", "M001", "expire", -100, "EXP001"
    )

    assert entry.entry_type == "expire"
    assert entry.expires_at is None


def test_reverse_ledger_entry():
    entry = PointsLedger(
        "E004", "M001", "reverse", -50, "REV001"
    )

    assert entry.entry_type == "reverse"
    assert entry.expires_at is None


def test_optional_campaign_id():
    entry = PointsLedger(
        "E001", "M001", "earn", 500, "TXN001"
    )

    assert entry.campaign_id is None


def test_campaign_id():
    entry = PointsLedger(
        "E001",
        "M001",
        "earn",
        500,
        "TXN001",
        campaign_id="C001"
    )

    assert entry.campaign_id == "C001"
