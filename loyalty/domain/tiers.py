"""F-03: Loyalty tiers (R-04)."""

from datetime import datetime, timezone
from typing import Literal, Optional, Sequence
from uuid import UUID

from dateutil.relativedelta import relativedelta

from config import GOLD_THRESHOLD, PLATINUM_THRESHOLD
from domain.models import Member, PointsLedger

Tier = Literal["Silver", "Gold", "Platinum"]


def determine_tier(
    points_earned_12m: int,
    gold_threshold: int = GOLD_THRESHOLD,
    platinum_threshold: int = PLATINUM_THRESHOLD,
) -> Tier:
    """F-03 / R-04: Silver default, Gold >= 5,000, Platinum >= 20,000."""
    if points_earned_12m >= platinum_threshold:
        return "Platinum"
    if points_earned_12m >= gold_threshold:
        return "Gold"
    return "Silver"


def points_earned_in_last_12_months(
    member_id: UUID,
    entries: Sequence[PointsLedger],
    as_of: Optional[datetime] = None,
) -> int:
    """Sum earn points for a member within the trailing 12 months."""
    effective_now = as_of or datetime.now(timezone.utc)
    if effective_now.tzinfo is None:
        effective_now = effective_now.replace(tzinfo=timezone.utc)
    cutoff = effective_now - relativedelta(months=12)

    total = 0
    for entry in entries:
        if entry.member_id != member_id or entry.entry_type != "earn":
            continue
        created = entry.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if cutoff <= created <= effective_now:
            total += entry.points
    return total


def calculate_member_tier(
    member: Member,
    entries: Sequence[PointsLedger],
    as_of: Optional[datetime] = None,
    gold_threshold: int = GOLD_THRESHOLD,
    platinum_threshold: int = PLATINUM_THRESHOLD,
) -> Tier:
    """Calculate a member's tier from their trailing 12-month earned points."""
    earned_12m = points_earned_in_last_12_months(member.member_id, entries, as_of=as_of)
    return determine_tier(
        earned_12m,
        gold_threshold=gold_threshold,
        platinum_threshold=platinum_threshold,
    )


def recalculate_tiers(
    members: Sequence[Member],
    entries: Sequence[PointsLedger],
    as_of: Optional[datetime] = None,
    gold_threshold: int = GOLD_THRESHOLD,
    platinum_threshold: int = PLATINUM_THRESHOLD,
) -> list[Member]:
    """Recalculate tiers for all members (used by nightly 01:00 IST job)."""
    return [
        member.model_copy(
            update={
                "tier": calculate_member_tier(
                    member,
                    entries,
                    as_of=as_of,
                    gold_threshold=gold_threshold,
                    platinum_threshold=platinum_threshold,
                )
            }
        )
        for member in members
    ]
