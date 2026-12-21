"""Nightly loyalty tier recalculation job (F-03, R-04)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from flask import current_app
from sqlalchemy import func, select

from app.extensions import db
from app.models import Member, PointsLedger


@dataclass(frozen=True)
class TierJobResult:
    """Summary metrics from running tier recalculation."""

    as_of_date: str
    members_evaluated: int
    members_updated: int


def recalculate_tiers(as_of_date: date | None = None) -> TierJobResult:
    """Recalculate Silver/Gold/Platinum tiers from points earned in the last 12 months."""
    run_date = as_of_date or date.today()
    window_start = datetime.combine(
        run_date - timedelta(days=365),
        datetime.min.time(),
        tzinfo=timezone.utc,
    )
    gold_threshold = int(current_app.config.get("GOLD_THRESHOLD", 5000))
    platinum_threshold = int(current_app.config.get("PLATINUM_THRESHOLD", 20000))

    earned_rows = db.session.execute(
        select(
            PointsLedger.member_id,
            func.coalesce(func.sum(PointsLedger.points), 0),
        )
        .where(
            PointsLedger.entry_type == "earn",
            PointsLedger.created_at >= window_start,
        )
        .group_by(PointsLedger.member_id)
    ).all()
    earned_by_member = {m_id: int(pts) for m_id, pts in earned_rows}

    members = db.session.execute(select(Member)).scalars().all()
    updated = 0
    for member in members:
        earned_12m = earned_by_member.get(member.member_id, 0)
        if earned_12m >= platinum_threshold:
            target_tier = "Platinum"
        elif earned_12m >= gold_threshold:
            target_tier = "Gold"
        else:
            target_tier = "Silver"

        if member.tier != target_tier:
            member.tier = target_tier
            updated += 1

    db.session.commit()
    return TierJobResult(
        as_of_date=run_date.isoformat(),
        members_evaluated=len(members),
        members_updated=updated,
    )
