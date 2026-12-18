from datetime import date
from uuid import UUID, uuid4

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from sqlalchemy import select

from loyalty.extensions import db

from loyalty.models.member import Member

from loyalty.models.points_ledger import PointsLedger

from loyalty.domain.earn import (
    calculate_earned_points,
    calculate_expiry_date
)

from loyalty.domain.balance import (
    calculate_balance,
    LedgerConsistencyError
)


loyalty_bp = Blueprint(
    "loyalty_api",
    __name__,
    url_prefix="/api/v1/loyalty"
)


def error_response(code, message, status, field=None):

    error = {
        "code": code,
        "message": message
    }

    if field is not None:
        error["field"] = field

    return jsonify({
        "error": error
    }), status


@loyalty_bp.post("/earn")
def earn_points():

    data = request.get_json(silent=True)

    # Validate JSON request
    if not isinstance(data, dict):

        return error_response(
            "VALIDATION_ERROR",
            "Request body must be a JSON object",
            400
        )

    # Validate member ID
    member_id = data.get("member_id")

    try:

        if not isinstance(member_id, str):
            raise ValueError

        member_id = str(UUID(member_id))

    except ValueError:

        return error_response(
            "VALIDATION_ERROR",
            "A valid member_id is required",
            400,
            "member_id"
        )

    # Validate transaction reference
    source_ref = data.get("source_ref")

    if (
        not isinstance(source_ref, str)
        or not source_ref.strip()
        or len(source_ref.strip()) > 100
    ):

        return error_response(
            "VALIDATION_ERROR",
            "source_ref must contain 1 to 100 characters",
            400,
            "source_ref"
        )

    source_ref = source_ref.strip()

    # Validate purchase amount
    if "net_amount_inr" not in data:

        return error_response(
            "VALIDATION_ERROR",
            "net_amount_inr is required",
            400,
            "net_amount_inr"
        )

    try:

        points_earned = calculate_earned_points(
            data["net_amount_inr"]
        )

    except ValueError as error:

        return error_response(
            "INVALID_AMOUNT",
            str(error),
            422,
            "net_amount_inr"
        )

    today = date.today()

    try:

        # Start a database transaction
        with db.session.begin():

            # Find and lock the member row
            member = db.session.execute(
                select(Member)
                .where(Member.member_id == member_id)
                .with_for_update()
            ).scalar_one_or_none()

            if member is None:

                return error_response(
                    "MEMBER_NOT_FOUND",
                    "Member does not exist",
                    404
                )

            # Check whether this earning transaction
            # has already been recorded
            existing_entry = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id,
                    PointsLedger.source_ref == source_ref,
                    PointsLedger.entry_type == "earn"
                )
            ).scalar_one_or_none()

            # Retrieve member's transaction history
            ledger_entries = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id
                )
            ).scalars().all()

            current_balance = calculate_balance(
                ledger_entries,
                today
            )

            # Idempotent response
            if existing_entry is not None:

                return jsonify({
                    "points_earned": existing_entry.points,
                    "balance": current_balance
                }), 200

            # Create a new ledger transaction
            entry = PointsLedger(

                entry_id=str(uuid4()),

                member_id=member_id,

                entry_type="earn",

                points=points_earned,

                source_ref=source_ref,

                campaign_id=None,

                expires_at=calculate_expiry_date(today)
            )

            db.session.add(entry)

            # Verify INSERT before completing transaction
            db.session.flush()

            new_balance = current_balance + points_earned

        # Transaction commits automatically
        return jsonify({

            "points_earned": points_earned,

            "balance": new_balance

        }), 201

    except LedgerConsistencyError:

        current_app.logger.exception(
            "Inconsistent points ledger"
        )

        return error_response(
            "LEDGER_ERROR",
            "Unable to calculate points balance",
            500
        )