from flask import Blueprint, jsonify

from reporting.services.expiry_report import get_expiry_report, get_expiry_summary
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


@reports_bp.route("/expiry", methods=["GET"])
def points_expiry():
    data = get_expiry_report()
    summary = get_expiry_summary(data)
    return jsonify({
        "report": "points_expiry",
        "count": len(data),
        "summary": summary,
        "data": data
    }), 200
