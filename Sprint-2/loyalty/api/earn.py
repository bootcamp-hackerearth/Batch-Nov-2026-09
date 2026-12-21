
from uuid import uuid4
from decimal import Decimal, InvalidOperation

from flask import Blueprint, request
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.domain.earn import calculate_points, calculate_expiry_date
from loyalty.domain.membership import update_member_tier


# Blueprint for the Earn Points API.
earn_bp = Blueprint("earn", __name__)


# Calculates the current points balance of a member.
def get_member_balance(member_id):
    balance = db.session.query(
        db.func.coalesce(db.func.sum(PointsLedger.points), 0)
    ).filter_by(member_id=member_id).scalar()

    return int(balance)


# Earns points for a member after a transaction.
@earn_bp.route("/api/v1/loyalty/earn", methods=["POST"])
def earn_points():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 400

    member_id = data.get("member_id")
    source_ref = data.get("source_ref")
    net_amount = data.get("net_amount_inr")

    # Validate the required request fields.
    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 400

    if not isinstance(source_ref, str) or not source_ref.strip():
        return {"error": "A valid source_ref is required"}, 400

    if isinstance(net_amount, bool) or not isinstance(
        net_amount, (int, float)
    ):
        return {"error": "net_amount_inr must be a number"}, 400

    try:
        amount = Decimal(str(net_amount))
    except InvalidOperation:
        return {"error": "Invalid transaction amount"}, 400

    if not amount.is_finite():
        return {"error": "Invalid transaction amount"}, 400

    if amount < 0:
        return {"error": "Transaction amount cannot be negative"}, 422

    try:
        # Lock the member row to prevent simultaneous duplicate earnings.
        member = Member.query.filter_by(
            member_id=member_id
        ).with_for_update().first()

        if member is None:
            db.session.rollback()
            return {"error": "Member not found"}, 404

        # Check whether this transaction has already earned points.
        existing_entry = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref=source_ref,
            entry_type="earn"
        ).with_for_update().first()

        if existing_entry:
            balance = get_member_balance(member_id)
            points_earned = existing_entry.points
            db.session.commit()

            return {
                "points_earned": points_earned,
                "balance": balance
            }, 200

        # Calculate the points and their expiry date.
        points = calculate_points(amount)
        expiry_date = calculate_expiry_date()

        # Create a new earning entry in the points ledger.
        entry = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="earn",
            points=points,
            source_ref=source_ref,
            expires_at=expiry_date
        )

        db.session.add(entry)

        # Recalculate the member's membership tier.
        update_member_tier(member_id)

        db.session.commit()

        balance = get_member_balance(member_id)

        return {
            "points_earned": points,
            "balance": balance
        }, 201

    except SQLAlchemyError:
        db.session.rollback()
        return {"error": "Unable to process points transaction"}, 500
