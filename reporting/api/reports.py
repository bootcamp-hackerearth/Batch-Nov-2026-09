# from flask import Blueprint, jsonify

# from reporting.services.member_report import get_member_activity


# reports_bp = Blueprint(
#     "reports",
#     __name__,
#     url_prefix="/api/v1/reports"
# )


# # P1 - Member Activity Report
# @reports_bp.route("/members", methods=["GET"])
# def member_activity():

#     data = get_member_activity()

#     return jsonify({
#         "report": "member_activity",
#         "count": len(data),
#         "data": data
#     }), 200

# @reports_bp.route("/redemptions", methods=["GET"])
# def points_redemption():
#     data = get_redemption_report()

#     return jsonify({
#         "report": "points_redemption",
#         "count": len(data),
#         "data": data
#     }), 200


# # P2 - Points Earning Report
# @reports_bp.route("/earnings", methods=["GET"])
# def points_earning():

#     data = get_earn_report()

#     return jsonify({
#         "report": "points_earning",
#         "count": len(data),
#         "data": data
#     }), 200
from flask import Blueprint, jsonify

from reporting.services.member_report import get_member_activity
from reporting.services.earn_report import get_earn_report
from reporting.services.redemption_report import get_redemption_report

from reporting.services.expiry_report import get_expiry_report


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/api/v1/reports"
)


# P1 - Member Activity Report
@reports_bp.route("/members", methods=["GET"])
def member_activity():
    data = get_member_activity()

    return jsonify({
        "report": "member_activity",
        "count": len(data),
        "data": data
    }), 200


# P2 - Points Earning Report
@reports_bp.route("/earnings", methods=["GET"])
def points_earning():
    data = get_earn_report()

    return jsonify({
        "report": "points_earning",
        "count": len(data),
        "data": data
    }), 200


# P3 - Points Redemption Report
@reports_bp.route("/redemptions", methods=["GET"])
def points_redemption():
    data = get_redemption_report()

    return jsonify({
        "report": "points_redemption",
        "count": len(data),
        "data": data
    }), 200

@reports_bp.route("/expiry", methods=["GET"])
def points_expiry_report():
    data = get_expiry_report()

    return jsonify({
        "report": "points_expiry",
        "count": len(data),
        "data": data
    }), 200