from datetime import date, timedelta
import math
from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import func
from loyalty.domain.tiers import update_member_tier
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger
from loyalty.domain.balance import calculate_member_balance, reconstruct_points_lots
loyalty_bp = Blueprint("loyalty", __name__)

@loyalty_bp.route("/api/v1/loyalty/earn", methods=["POST"])
def earn_points():
    """Used to calculate points earned for a transaction.
        Request: {member_id, source_ref, net_amount_inr}
        Response: 201 {points_earned, balance}; 200 if already recorded
        Error: 404 unknown member; 422 negative amount, Invalid request body, missing fields"""

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 422

    member_id = data.get("member_id")
    source_ref = data.get("source_ref")
    amount = data.get("net_amount_inr")

    if not member_id or not source_ref or amount is None:
        return jsonify({"error": "Missing required fields"}), 422

    try:
        net_amount = int(float(amount))
    except (ValueError, TypeError, OverflowError):
        return jsonify({"error": "Invalid amount"}), 422

    if net_amount < 0:
        return jsonify({"error": "Amount cannot be negative"}), 422

    member = db.session.get(Member, member_id)
    if member is None:
        return jsonify({"error": "Member not found"}), 404

    #Already recorded-200
    existing = PointsLedger.query.filter_by(member_id=member_id,source_ref=source_ref,entry_type="earn").first()
    if existing:
        return jsonify({
            "points_earned": existing.points,
            "balance": calculate_member_balance(PointsLedger.query.filter_by(member_id=member_id).all())
        }), 200
    
    points = math.floor(net_amount/100*current_app.config["POINTS_PER_100_INR"])

    if points > 0:
        entry = PointsLedger(member_id=member_id,entry_type="earn",points=points,
                             source_ref=source_ref,expires_at=date.today() + timedelta(days=365))
        db.session.add(entry)
        update_member_tier(member)
        db.session.commit()

    return jsonify({
        "points_earned": points,
        "balance": calculate_member_balance(PointsLedger.query.filter_by(member_id=member_id).all())
    }), 201


@loyalty_bp.route("/api/v1/loyalty/redeem",methods=["POST"])
def redeem():
    """Redeem loyalty points against a transaction.
    Request:{"member_id","points","source_ref"}
    Response: 201 {inr_value, balance}
    Errors: 404 unknown member; 409 insufficient balance; 
    422 points<200, points%50!=0, invalid request, missing fields"""

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 422

    member_id = data.get("member_id")
    points = data.get("points")
    source_ref = data.get("source_ref")
    if not member_id or not source_ref or points is None:
        return jsonify({"error": "Missing required fields"}), 422

    if isinstance(points, bool) or not isinstance(points, int):
        return jsonify({"error": "Points must be an integer"}), 422

    if points < current_app.config["MIN_REDEEM_POINTS"]:
        return jsonify({"error": "Minimum 200 points should be redeemed"}), 422

    if points % 50 != 0:
        return jsonify({"error": "Points should be multiples of 50"}), 422

    try:
        # Lock member row to prevent simultaneous redemptions
        member = Member.query.filter_by(member_id=member_id).with_for_update().first()
        if member is None:
            db.session.rollback()
            return jsonify({"error": "Member not found"}), 404

        # Fetch member ledger entries
        ledger_entries = PointsLedger.query.filter_by(member_id=member_id).all()

        # Calculate available balance
        balance = calculate_member_balance(ledger_entries)
        if points > balance:
            db.session.rollback()
            return jsonify({"error": "Insufficient points balance"}), 409

        # Record redemption as a negative ledger entry
        entry = PointsLedger(member_id=member_id,entry_type="redeem",
                            points=-points,source_ref=source_ref)
        db.session.add(entry)
        db.session.commit()

        # Calculate updated balance
        updated_balance = balance-points

        inr_value = round(points * current_app.config["POINT_VALUE_INR"],2)
        return jsonify({"inr_value": inr_value,"balance": updated_balance}), 201

    except Exception:
        db.session.rollback()
        raise



@loyalty_bp.route("/api/v1/loyalty/members/<member_id>/balance",methods=["GET"])
def get_member_balance(member_id):

    member = db.session.get(Member, member_id)
    if member is None:
        return jsonify({"error": "Member not found"}), 404

    today = date.today()
    twelve_months_ago = today - timedelta(days=365)
    thirty_days_later = today + timedelta(days=30)

    # Get member's ledger entries
    ledger_entries = PointsLedger.query.filter_by(member_id=member_id).all()

    # Calculate current balance
    balance = calculate_member_balance(ledger_entries,on_date=today)
    
    # Calculate points earned in the last 12 months
    points_earned = db.session.query(
        func.coalesce(func.sum(PointsLedger.points), 0)
    ).filter(
        PointsLedger.member_id == member_id,
        PointsLedger.entry_type == "earn",
        PointsLedger.created_at >= twelve_months_ago
    ).scalar()

    # Determine tier
    if points_earned >= current_app.config["PLATINUM_THRESHOLD"]:
        tier = "Platinum"
    elif points_earned >= current_app.config["GOLD_THRESHOLD"]:
        tier = "Gold"
    else:
        tier = "Silver"

    # Reconstruct remaining points lots for expiry calculation
    lots = reconstruct_points_lots(ledger_entries,calculation_date=today)

    # Calculate remaining points expiring within the next 30 days
    expiring_30d = sum(lot["remaining"] for lot in lots
        if today <= lot["expires_at"] <= thirty_days_later)

    return jsonify({"balance": balance,"tier": tier,"expiring_30d": expiring_30d}), 200

