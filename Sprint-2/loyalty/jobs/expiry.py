
from datetime import date
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from loyalty.models import PointsLedger, PointsRedemptionAllocation


# Expires the remaining points from earning entries past their expiry date.
def run_expiry_job(as_of=None):
    if as_of is None:
        as_of = date.today()

    expired_points = 0
    expired_entries = 0

    try:
        # Find earning entries whose expiry date has passed.
        earn_entries = PointsLedger.query.filter(
            PointsLedger.entry_type == "earn",
            PointsLedger.points > 0,
            PointsLedger.expires_at.isnot(None),
            PointsLedger.expires_at < as_of
        ).with_for_update().all()

        for earn_entry in earn_entries:
            expiry_source_ref = f"expiry:{earn_entry.entry_id}"

            # Skip entries that have already been processed.
            existing_expiry = PointsLedger.query.filter_by(
                member_id=earn_entry.member_id,
                entry_type="expire",
                source_ref=expiry_source_ref
            ).first()

            if existing_expiry:
                continue

            # Calculate points already consumed through redemption.
            allocations = PointsRedemptionAllocation.query.filter_by(
                earn_entry_id=earn_entry.entry_id
            ).all()

            allocated_points = sum(
                allocation.points_allocated - allocation.points_reversed
                for allocation in allocations
            )

            # Calculate points already removed through earning reversals.
            reverse_entries = PointsLedger.query.filter_by(
                member_id=earn_entry.member_id,
                entry_type="reverse",
                source_ref=earn_entry.source_ref
            ).filter(
                PointsLedger.points < 0
            ).all()

            reversed_points = sum(
                abs(entry.points) for entry in reverse_entries
            )

            remaining_points = max(
                0,
                earn_entry.points - allocated_points - reversed_points
            )

            if remaining_points == 0:
                continue

            # Record the remaining expired points in the ledger.
            expiry_entry = PointsLedger(
                entry_id=str(uuid4()),
                member_id=earn_entry.member_id,
                entry_type="expire",
                points=-remaining_points,
                source_ref=expiry_source_ref,
                campaign_id=earn_entry.campaign_id
            )

            db.session.add(expiry_entry)

            expired_points += remaining_points
            expired_entries += 1

        db.session.commit()

        return {
            "expired_entries": expired_entries,
            "expired_points": expired_points
        }

    except SQLAlchemyError:
        db.session.rollback()
        raise
