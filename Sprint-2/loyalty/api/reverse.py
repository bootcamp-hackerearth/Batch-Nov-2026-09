
from uuid import uuid4

from flask import Blueprint, request
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import (
    PointsRedemptionAllocation
)
from loyalty.domain.redeem import (
    get_available_earn_entries,
    get_available_balance
)
from loyalty.domain.membership import update_member_tier


# Blueprint for reversing points transactions.
reverse_bp = Blueprint("reverse", __name__)


# Reverses the remaining points from a cancelled earning transaction.
@reverse_bp.route("/api/v1/loyalty/reverse", methods=["POST"])
def reverse_earn_points():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 400

    member_id = data.get("member_id")
    source_ref = data.get("source_ref")

    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 400

    if not isinstance(source_ref, str) or not source_ref.strip():
        return {"error": "A valid source_ref is required"}, 400

    try:
        # Lock the member row to prevent duplicate reversals.
        member = Member.query.filter_by(
            member_id=member_id
        ).with_for_update().first()

        if member is None:
            db.session.rollback()
            return {"error": "Member not found"}, 404

        # Find the original earning transaction.
        earn_entry = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref=source_ref,
            entry_type="earn"
        ).first()

        if earn_entry is None:
            db.session.rollback()
            return {"error": "Original earning transaction not found"}, 404

        # Prevent the same earning transaction from being reversed twice.
        existing_reverse = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref=source_ref,
            entry_type="reverse"
        ).first()

        if existing_reverse:
            db.session.rollback()
            return {
                "error": "This earning transaction was already reversed"
            }, 409

        # Find the remaining points belonging to the original earning.
        earn_entries = get_available_earn_entries(member_id)

        remaining_points = 0

        for item in earn_entries:
            if item["entry"].entry_id == earn_entry.entry_id:
                remaining_points = item["remaining_points"]
                break

        if remaining_points <= 0:
            db.session.rollback()
            return {
                "error": "No unredeemed points are available to reverse"
            }, 409

        # Create a negative ledger entry for the reversal.
        reverse_entry = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="reverse",
            points=-remaining_points,
            source_ref=source_ref
        )

        db.session.add(reverse_entry)

        # Recalculate the member's tier after earning reversal.
        update_member_tier(member_id)

        db.session.commit()

        balance = get_available_balance(member_id)

        return {
            "points_reversed": remaining_points,
            "balance": balance
        }, 201

    except SQLAlchemyError:
        db.session.rollback()
        return {"error": "Unable to reverse earning transaction"}, 500


# Restores redeemed points when the redemption transaction is cancelled.
@reverse_bp.route(
    "/api/v1/loyalty/reverse-redemption",
    methods=["POST"]
)
def reverse_redemption():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 400

    member_id = data.get("member_id")
    source_ref = data.get("source_ref")

    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 400

    if not isinstance(source_ref, str) or not source_ref.strip():
        return {"error": "A valid source_ref is required"}, 400

    try:
        # Lock the member row to prevent simultaneous reversals.
        member = Member.query.filter_by(
            member_id=member_id
        ).with_for_update().first()

        if member is None:
            db.session.rollback()
            return {"error": "Member not found"}, 404

        # Find the original redemption transaction.
        redeem_entry = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref=source_ref,
            entry_type="redeem"
        ).first()

        if redeem_entry is None:
            db.session.rollback()
            return {"error": "Original redemption not found"}, 404

        # Prevent the same redemption from being restored twice.
        existing_reverse = PointsLedger.query.filter_by(
            member_id=member_id,
            source_ref=source_ref,
            entry_type="reverse"
        ).first()

        if existing_reverse:
            db.session.rollback()
            return {
                "error": "This redemption was already reversed"
            }, 409

        # Find all FIFO allocations for this redemption.
        allocations = PointsRedemptionAllocation.query.filter_by(
            redeem_entry_id=redeem_entry.entry_id
        ).with_for_update().all()

        if not allocations:
            db.session.rollback()
            return {
                "error": "No redemption allocations were found"
            }, 409

        # Restore the points to their original earning entries.
        restored_points = 0

        for allocation in allocations:
            remaining_allocation = (
                allocation.points_allocated - allocation.points_reversed
            )

            if remaining_allocation > 0:
                allocation.points_reversed += remaining_allocation
                restored_points += remaining_allocation

        if restored_points != abs(redeem_entry.points):
            db.session.rollback()
            return {
                "error": "Redemption allocation amount does not match"
            }, 409

        # Record the redemption reversal in the points ledger.
        reverse_entry = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="reverse",
            points=restored_points,
            source_ref=source_ref
        )

        db.session.add(reverse_entry)
        db.session.commit()

        balance = get_available_balance(member_id)

        return {
            "points_restored": restored_points,
            "balance": balance
        }, 201

    except SQLAlchemyError:
        db.session.rollback()
        return {"error": "Unable to reverse points redemption"}, 500
