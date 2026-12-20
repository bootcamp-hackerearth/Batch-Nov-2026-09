from flask import Blueprint, jsonify
from loyalty.extensions import db
from loyalty.domain.expiry import expire_points

expiry_bp = Blueprint("expiry", __name__)

@expiry_bp.route("/api/v1/loyalty/expiry/run", methods=["POST"])
def run_expiry():

    try:
        result = expire_points()
        total_expired = sum(result["members"].values())

        if total_expired == 0:
            return jsonify({"message": "No points expired"}), 200

        return jsonify({
            "message": "Expiry job completed successfully",
            "total_points_expired": total_expired,
            "expired_points_by_member": result["members"]
        }), 200

    except Exception:
        db.session.rollback()
        raise