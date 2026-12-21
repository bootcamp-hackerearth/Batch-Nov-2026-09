"""Daily points expiry job (F-07, R-03, T-06)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select

from app.domain.ledger import compute_balance_summary
from app.extensions import db
from app.models import Member, PointsLedger


@dataclass(frozen=True)
class ExpiryJobResult:
    """Summary metrics from running the points expiry job."""

    as_of_date: str
    expired_entries_created: int
    total_points_expired: int


def expire_points(as_of_date: date | None = None) -> ExpiryJobResult:
    """Create negative expire ledger entries for unredeemed earn lots past expires_at."""
    run_date = as_of_date or date.today()

    # Find distinct members that have earn entries whose expires_at has passed.
    candidate_member_ids = db.session.execute(
        select(PointsLedger.member_id)
        .where(
            PointsLedger.entry_type == "earn",
            PointsLedger.expires_at < run_date,
        )
        .distinct()
    ).scalars().all()

    created_count = 0
    total_expired = 0

    for member_id in candidate_member_ids:
        member = db.session.execute(
            select(Member).where(Member.member_id == member_id).with_for_update()
        ).scalar_one_or_none()
        if member is None:
            continue

        summary = compute_balance_summary(member, as_of_date=run_date)
        existing_expire_refs = set(
            db.session.execute(
                select(PointsLedger.source_ref).where(
                    PointsLedger.member_id == member_id,
                    PointsLedger.entry_type == "expire",
                )
            ).scalars().all()
        )

        for lot in summary.lots:
            if lot.expires_at < run_date and lot.remaining > 0:
                ref = f"expire:{lot.entry_id}"
                if ref in existing_expire_refs:
                    continue
                db.session.add(
                    PointsLedger(
                        member_id=member_id,
                        entry_type="expire",
                        points=-lot.remaining,
                        source_ref=ref,
                    )
                )
                created_count += 1
                total_expired += lot.remaining

    db.session.commit()
    return ExpiryJobResult(
        as_of_date=run_date.isoformat(),
        expired_entries_created=created_count,
        total_points_expired=total_expired,
    )
