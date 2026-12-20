from datetime import date, timedelta
from flask import current_app
from sqlalchemy import func
from loyalty.extensions import db
from loyalty.models import PointsLedger

def calculate_member_tier(member_id):
    points_earned = db.session.query(
        func.coalesce(func.sum(PointsLedger.points), 0)
    ).filter(
        PointsLedger.member_id == member_id,
        PointsLedger.entry_type == "earn",
        PointsLedger.created_at >= date.today() - timedelta(days=365)
    ).scalar()

    if points_earned >= current_app.config["PLATINUM_THRESHOLD"]:
        return "Platinum"
    elif points_earned >= current_app.config["GOLD_THRESHOLD"]:
        return "Gold"
    return "Silver"


def update_member_tier(member):
    new_tier = calculate_member_tier(member.member_id)
    if member.tier != new_tier:
        member.tier = new_tier
        db.session.flush()

    return new_tier