from datetime import datetime, timedelta, timezone

from loyalty.models.points_ledger import PointsLedger
from extensions import db

# Calculates qualifying points earned during the previous 12 months.
def calculate_qualifying_points(member_id, as_of=None):
    if as_of is None:
        as_of = datetime.now(timezone.utc).replace(tzinfo=None)

    start_date = as_of - timedelta(days=365)

    earn_entries = PointsLedger.query.filter(
        PointsLedger.member_id == member_id,
        PointsLedger.entry_type == "earn",
        PointsLedger.points > 0,
        PointsLedger.created_at >= start_date,
        PointsLedger.created_at <= as_of
    ).all()

    total_points = 0

    for entry in earn_entries:
        reversed_points = db.session.query(
            db.func.coalesce(
                db.func.sum(db.func.abs(PointsLedger.points)), 0
            )
        ).filter(
            PointsLedger.member_id == member_id,
            PointsLedger.entry_type == "reverse",
            PointsLedger.source_ref == entry.source_ref,
            PointsLedger.points < 0
        ).scalar()

        total_points += max(0, entry.points - int(reversed_points))

    return total_points


# Determines the membership tier from qualifying points.
def calculate_membership_tier(qualifying_points):
    if qualifying_points >= 20000:
        return "Platinum"

    if qualifying_points >= 5000:
        return "Gold"

    return "Silver"

from loyalty.models.member import Member


# Updates the member's tier based on qualifying points.
def update_member_tier(member_id):
    member = Member.query.filter_by(member_id=member_id).first()

    if member is None:
        return None

    qualifying_points = calculate_qualifying_points(member_id)
    new_tier = calculate_membership_tier(qualifying_points)

    member.tier = new_tier

    return new_tier