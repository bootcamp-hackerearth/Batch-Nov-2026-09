import hmac

from flask import Blueprint, current_app, jsonify, request
from flask.views import MethodView

from app.errors import UnauthorizedError
from app.schemas import MaintenanceRequest, get_optional_json_body
from app.services.expiry_service import build_expiry_service
from app.services.tier_service import build_tier_service

maintenance_bp = Blueprint("maintenance", __name__, url_prefix="/api/v1")


@maintenance_bp.before_request
def require_job_token():
    """The POST endpoints change data for many members. If JOB_TOKEN is set in .env,
    callers must send it in the X-Job-Token header. The GET preview stays open."""
    expected = current_app.config.get("JOB_TOKEN")
    if request.method != "POST" or not expected:
        return
    supplied = request.headers.get("X-Job-Token", "")
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        raise UnauthorizedError("invalid or missing job token")


class TierPreviewView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_tier_service()

    def get(self, member_id):
        return jsonify(self._service.calculate(member_id)), 200


class RecalculateTiersView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_tier_service()

    def post(self):
        req = MaintenanceRequest.from_json(get_optional_json_body())
        return jsonify(self._service.recalculate(req.as_of, req.member_id)), 200


class ExpirePointsView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_expiry_service()

    def post(self):
        req = MaintenanceRequest.from_json(get_optional_json_body())
        return jsonify(self._service.expire(req.as_of, req.member_id)), 200


maintenance_bp.add_url_rule("/members/<member_id>/tier", view_func=TierPreviewView.as_view("tier_preview"))
maintenance_bp.add_url_rule("/tiers/recalculate", view_func=RecalculateTiersView.as_view("tiers_recalculate"))
maintenance_bp.add_url_rule("/points/expire", view_func=ExpirePointsView.as_view("points_expire"))