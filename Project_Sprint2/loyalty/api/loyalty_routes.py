from datetime import date, timedelta
import math
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger
from loyalty.domain.balance import calculate_member_balance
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

    points = math.floor(net_amount / 100)

    if points > 0:
        entry = PointsLedger(member_id=member_id,entry_type="earn",points=points,
                             source_ref=source_ref,expires_at=date.today() + timedelta(days=365))
        db.session.add(entry)
        db.session.commit()

    return jsonify({
        "points_earned": points,
        "balance": calculate_member_balance(PointsLedger.query.filter_by(member_id=member_id).all())
    }), 201
