from flask import Blueprint, jsonify

from reporting.services.member_report import get_member_activity


reports_bp = Blueprint("reports", __name__, url_prefix="/api/v1/reports")


@reports_bp.route("/members", methods=["GET"])
def member_activity():
    data = get_member_activity()
    return jsonify({
        "report": "member_activity",
        "count": len(data),
        "data": data
    }), 200
