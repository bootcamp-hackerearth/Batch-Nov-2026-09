
from flask import Blueprint

from extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger


# Blueprint for viewing points ledger transactions.
ledger_bp = Blueprint("ledger", __name__)


# Retrieves all points transactions belonging to a member.
@ledger_bp.route(
    "/api/v1/loyalty/members/<string:member_id>/ledger",
    methods=["GET"]
)
def get_member_ledger(member_id):
    member = db.session.get(Member, member_id)

    if member is None:
        return {"error": "Member not found"}, 404

    # Retrieve transactions with the newest transaction first.
    entries = PointsLedger.query.filter_by(
        member_id=member_id
    ).order_by(
        PointsLedger.created_at.desc()
    ).all()

    transactions = []

    for entry in entries:
        transactions.append({
            "entry_id": entry.entry_id,
            "entry_type": entry.entry_type,
            "points": entry.points,
            "source_ref": entry.source_ref,
            "campaign_id": entry.campaign_id,
            "created_at": (
                entry.created_at.isoformat()
                if entry.created_at else None
            ),
            "expires_at": (
                entry.expires_at.isoformat()
                if entry.expires_at else None
            )
        })

    return {
        "member_id": member_id,
        "total_transactions": len(transactions),
        "transactions": transactions
    }, 200
