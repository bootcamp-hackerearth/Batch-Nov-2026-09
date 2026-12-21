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
from reporting.services.tier_report import get_tier_report, get_tier_summary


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


# P4 - Membership Tier Report
@reports_bp.route("/tiers", methods=["GET"])
def membership_tiers():
    data = get_tier_report()
    summary = get_tier_summary(data)

    return jsonify({
        "report": "membership_tiers",
        "count": len(data),
        "summary": summary,
        "data": data
    }), 200