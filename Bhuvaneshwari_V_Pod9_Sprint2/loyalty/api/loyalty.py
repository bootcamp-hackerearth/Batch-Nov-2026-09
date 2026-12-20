from datetime import date
from uuid import UUID, uuid4
from sqlalchemy import select, func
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
    get_balance_summary,
    LedgerConsistencyError
)

from loyalty.domain.redeem import (
    validate_redemption_points,
    calculate_redemption_value
)

# Create the loyalty Blueprint
loyalty_bp = Blueprint(
    "loyalty_api",
    __name__,
    url_prefix="/api/v1/loyalty"
)


# Common JSON error response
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


# ==========================================
# FUNCTIONALITY 1: EARN POINTS
# ==========================================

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

    # Calculate earned points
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

        # Start database transaction
        with db.session.begin():

            # Find and lock the member row
            member = db.session.execute(
                select(Member)
                .where(Member.member_id == member_id)
                .with_for_update()
            ).scalar_one_or_none()

            # Check member existence
            if member is None:

                return error_response(
                    "MEMBER_NOT_FOUND",
                    "Member does not exist",
                    404
                )

            # Check for duplicate earning transaction
            existing_entry = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id,
                    PointsLedger.source_ref == source_ref,
                    PointsLedger.entry_type == "earn"
                )
            ).scalar_one_or_none()

            # Retrieve member transaction history
            ledger_entries = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id
                )
            ).scalars().all()

            # Calculate current balance
            current_balance = calculate_balance(
                ledger_entries,
                today
            )

            # Return existing result for duplicate request
            if existing_entry is not None:

                return jsonify({
                    "points_earned": existing_entry.points,
                    "balance": current_balance
                }), 200

            # Create a new earning ledger entry
            entry = PointsLedger(
                entry_id=str(uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=points_earned,
                source_ref=source_ref,
                campaign_id=None,
                expires_at=calculate_expiry_date(today)
            )

            # Add the entry to the database session
            db.session.add(entry)

            # Execute the pending INSERT
            db.session.flush()

            # Calculate updated balance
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


# ==========================================
# FUNCTIONALITY 2: CHECK POINTS BALANCE
# ==========================================

@loyalty_bp.get("/members/<uuid:member_id>/balance")
def check_balance(member_id):

    # Convert UUID object into string
    member_id = str(member_id)

    try:

        # Retrieve member and ledger entries using LEFT JOIN
        rows = db.session.execute(
            select(Member, PointsLedger)
            .outerjoin(
                PointsLedger,
                Member.member_id == PointsLedger.member_id
            )
            .where(
                Member.member_id == member_id
            )
        ).all()

        # Check whether the member exists
        if not rows:

            return error_response(
                "MEMBER_NOT_FOUND",
                "Member does not exist",
                404
            )

        # Retrieve member object
        member = rows[0][0]

        # Extract valid ledger objects
        ledger_entries = [
            entry
            for _, entry in rows
            if entry is not None
        ]

        # Calculate balance and upcoming expiry
        summary = get_balance_summary(
            ledger_entries
        )

        # Return balance information
        return jsonify({
            "balance": summary["balance"],
            "tier": member.tier,
            "expiring_30d": summary["expiring_30d"]
        }), 200

    except LedgerConsistencyError:

        current_app.logger.exception(
            "Unable to calculate member balance"
        )

        return error_response(
            "LEDGER_ERROR",
            "Unable to calculate points balance",
            500
        )
    # ==========================================
# FUNCTIONALITY 3: REDEEM POINTS
# ==========================================

@loyalty_bp.post("/redeem")
def redeem_points():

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

    # Validate requested redemption points
    if "points" not in data:

        return error_response(
            "VALIDATION_ERROR",
            "points is required",
            400,
            "points"
        )

    try:

        points = validate_redemption_points(
            data["points"]
        )

        inr_value = calculate_redemption_value(
            points
        )

    except ValueError as error:

        return error_response(
            "INVALID_REDEMPTION",
            str(error),
            422,
            "points"
        )

    try:

        # Start database transaction
        with db.session.begin():

            # Lock member row to prevent concurrent spending
            member = db.session.execute(
                select(Member)
                .where(Member.member_id == member_id)
                .with_for_update()
            ).scalar_one_or_none()

            # Check member existence
            if member is None:

                return error_response(
                    "MEMBER_NOT_FOUND",
                    "Member does not exist",
                    404
                )

            # Use today's date after obtaining the lock
            today = date.today()

            # Check for duplicate redemption
            existing_entry = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id,
                    PointsLedger.entry_type == "redeem",
                    PointsLedger.source_ref == source_ref
                )
            ).scalar_one_or_none()

            if existing_entry is not None:

                return error_response(
                    "DUPLICATE_REDEMPTION",
                    "This redemption transaction already exists",
                    409
                )

            # Retrieve the complete member ledger
            ledger_entries = db.session.execute(
                select(PointsLedger).where(
                    PointsLedger.member_id == member_id
                )
            ).scalars().all()

            # Calculate available balance using FIFO logic
            current_balance = calculate_balance(
                ledger_entries,
                today
            )

            # Prevent insufficient balance
            if points > current_balance:

                return error_response(
                    "INSUFFICIENT_BALANCE",
                    "Insufficient points balance",
                    409
                )

            # Record redemption as negative ledger movement
            entry = PointsLedger(
                entry_id=str(uuid4()),
                member_id=member_id,
                entry_type="redeem",
                points=-points,
                source_ref=source_ref,
                campaign_id=None,
                expires_at=None
            )

            db.session.add(entry)

            # Execute pending INSERT
            db.session.flush()

            remaining_balance = current_balance - points

        # Transaction commits automatically
        return jsonify({

            "inr_value": float(inr_value),

            "balance": remaining_balance

        }), 201

    except LedgerConsistencyError:

        current_app.logger.exception(
            "Inconsistent points ledger during redemption"
        )

        return error_response(
            "LEDGER_ERROR",
            "Unable to redeem points",
            500
        )
    # ==========================================
# FUNCTIONALITY: VIEW MEMBERSHIP TIER
# ==========================================

@loyalty_bp.get("/members/<uuid:member_id>/tier")
def view_membership_tier(member_id):

    member = db.session.get(
        Member,
        str(member_id)
    )

    if member is None:

        return error_response(
            "MEMBER_NOT_FOUND",
            "Member does not exist",
            404
        )

    return jsonify({
        "member_id": member.member_id,
        "tier": member.tier
    }), 200
# GET /api/v1/loyalty/members/{member_id}/ledger
@loyalty_bp.get("/members/<uuid:member_id>/ledger")
def view_ledger(member_id):

    member_id = str(member_id)

    # STEP 1: Validate pagination parameters
    try:

        page = int(
            request.args.get("page", 1)
        )

        limit = int(
            request.args.get("limit", 10)
        )

    except ValueError:

        return error_response(

            "VALIDATION_ERROR",

            "Page and limit must be integers",

            400
        )

    if not 1 <= page <= 1000000:

        return error_response(

            "VALIDATION_ERROR",

            "Page must be between 1 and 1000000",

            400,

            "page"
        )

    if not 1 <= limit <= 100:

        return error_response(

            "VALIDATION_ERROR",

            "Limit must be between 1 and 100",

            400,

            "limit"
        )

    # STEP 2: Get optional transaction filter
    entry_type = request.args.get("entry_type")

    allowed_types = {

        "earn",

        "redeem",

        "expire",

        "reverse"
    }

    if (

        entry_type is not None

        and entry_type not in allowed_types

    ):

        return error_response(

            "VALIDATION_ERROR",

            "Invalid ledger entry type",

            400,

            "entry_type"
        )

    # STEP 3: Validate sorting
    sort_order = request.args.get(
        "sort",
        "desc"
    )

    if sort_order not in ("asc", "desc"):

        return error_response(

            "VALIDATION_ERROR",

            "Sort must be asc or desc",

            400,

            "sort"
        )

    # STEP 4: Verify member existence
    member = db.session.get(
        Member,
        member_id
    )

    if member is None:

        return error_response(

            "MEMBER_NOT_FOUND",

            "Member does not exist",

            404
        )

    # STEP 5: Prepare database filters
    conditions = [

        PointsLedger.member_id == member_id
    ]

    if entry_type is not None:

        conditions.append(

            PointsLedger.entry_type == entry_type
        )

    # STEP 6: Count matching records
    total_records = db.session.execute(

        select(

            func.count(PointsLedger.entry_id)
        )

        .where(*conditions)

    ).scalar_one()

    # STEP 7: Apply sorting
    query = select(
        PointsLedger
    ).where(*conditions)

    if sort_order == "asc":

        query = query.order_by(

            PointsLedger.created_at.asc(),

            PointsLedger.entry_id.asc()
        )

    else:

        query = query.order_by(

            PointsLedger.created_at.desc(),

            PointsLedger.entry_id.desc()
        )

    # STEP 8: Apply pagination
    offset = (page - 1) * limit

    entries = db.session.execute(

        query.offset(offset).limit(limit)

    ).scalars().all()

    total_pages = (

        total_records + limit - 1

    ) // limit

    # STEP 9: Return JSON response
    return jsonify({

        "member_id": member_id,

        "page": page,

        "limit": limit,

        "total_records": total_records,

        "total_pages": total_pages,

        "entries": [

            entry.to_dict()

            for entry in entries
        ]

    }), 200