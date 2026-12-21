
from uuid import uuid4
from decimal import Decimal

from flask import Blueprint, request
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.points_redemption_allocation import (
    PointsRedemptionAllocation
)
from loyalty.domain.redeem import (
    get_available_balance,
    get_available_earn_entries
)


# Blueprint for the Redeem Points API.
redeem_bp = Blueprint("redeem", __name__)


# Redeems points using FIFO allocation.
@redeem_bp.route("/api/v1/loyalty/redeem", methods=["POST"])
def redeem_points():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON request body is required"}, 400

    member_id = data.get("member_id")
    points = data.get("points")
    source_ref = data.get("source_ref")

    # Validate the required request fields.
    if not isinstance(member_id, str) or not member_id.strip():
        return {"error": "A valid member_id is required"}, 400

    if isinstance(points, bool) or not isinstance(points, int):
        return {"error": "Points must be an integer"}, 400

    if not isinstance(source_ref, str) or not source_ref.strip():
        return {"error": "A valid source_ref is required"}, 400

    # Enforce the minimum redemption and multiples of 50.
    if points < 200 or points % 50 != 0:
        return {
            "error": "Redemption must be at least 200 points "
                     "and in multiples of 50"
        }, 422

    try:
        # Lock the member row to prevent concurrent redemptions.
        member = Member.query.filter_by(
            member_id=member_id
        ).with_for_update().first()

        if member is None:
            db.session.rollback()
            return {"error": "Member not found"}, 404

        # Check the member's available unexpired points.
        available_balance = get_available_balance(member_id)

        if points > available_balance:
            db.session.rollback()
            return {"error": "Insufficient points balance"}, 409

        # Get earning entries in FIFO order.
        earn_entries = get_available_earn_entries(member_id)

        remaining_to_redeem = points

        # Create the redemption ledger entry.
        redeem_entry = PointsLedger(
            entry_id=str(uuid4()),
            member_id=member_id,
            entry_type="redeem",
            points=-points,
            source_ref=source_ref
        )

        db.session.add(redeem_entry)
        db.session.flush()

        # Allocate redeemed points to the oldest earning entries first.
        for earn_entry in earn_entries:
            if remaining_to_redeem == 0:
                break

            available = earn_entry["remaining_points"]
            allocated = min(available, remaining_to_redeem)

            allocation = PointsRedemptionAllocation(
                allocation_id=str(uuid4()),
                redeem_entry_id=redeem_entry.entry_id,
                earn_entry_id=earn_entry["entry"].entry_id,
                points_allocated=allocated
            )

            db.session.add(allocation)
            remaining_to_redeem -= allocated

        # Make sure the full requested amount was allocated.
        if remaining_to_redeem > 0:
            db.session.rollback()
            return {"error": "Unable to allocate all requested points"}, 409

        # Save the ledger entry and allocations together.
        db.session.commit()

        balance = get_available_balance(member_id)
        inr_value = Decimal(points) * Decimal("0.25")

        return {
            "inr_value": float(inr_value),
            "balance": balance
        }, 201

    except SQLAlchemyError:
        db.session.rollback()
        return {"error": "Unable to process points redemption"}, 500
