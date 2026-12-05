from datetime import datetime, timedelta, timezone

from domain.models import Member, PointsLedger
from domain.tiers import (
    calculate_member_tier,
    determine_tier,
    points_earned_in_last_12_months,
    recalculate_tiers,
)


def test_determine_tier_thresholds():
    assert determine_tier(0) == "Silver"
    assert determine_tier(4999) == "Silver"
    assert determine_tier(5000) == "Gold"
    assert determine_tier(19999) == "Gold"
    assert determine_tier(20000) == "Platinum"


def test_points_earned_12m_and_recalculate_tiers():
    m1 = Member(mobile_hash="m1")
    m2 = Member(mobile_hash="m2")
    now = datetime(2026, 12, 4, tzinfo=timezone.utc)

    old_earn = PointsLedger(
        member_id=m1.member_id, entry_type="earn", points=6000, source_ref="old",
        created_at=now - timedelta(days=400), expires_at=now.date(),
    )
    recent_earn = PointsLedger(
        member_id=m1.member_id, entry_type="earn", points=5000, source_ref="new",
        created_at=now - timedelta(days=10), expires_at=now.date() + timedelta(days=355),
    )
    redeem_entry = PointsLedger(
        member_id=m1.member_id, entry_type="redeem", points=-1000, source_ref="r1",
        created_at=now - timedelta(days=5),
    )
    plat_earn = PointsLedger(
        member_id=m2.member_id, entry_type="earn", points=20000, source_ref="p1",
        created_at=now - timedelta(days=2), expires_at=now.date() + timedelta(days=363),
    )

    entries = [old_earn, recent_earn, redeem_entry, plat_earn]
    assert points_earned_in_last_12_months(m1.member_id, entries, as_of=now) == 5000
    assert calculate_member_tier(m1, entries, as_of=now) == "Gold"
    assert calculate_member_tier(m2, entries, as_of=now) == "Platinum"

    updated = recalculate_tiers([m1, m2], entries, as_of=now)
    assert [m.tier for m in updated] == ["Gold", "Platinum"]
    assert m1.tier == "Silver"  # input not mutated
