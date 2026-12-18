from flask import Blueprint, jsonify
from flask.views import MethodView

from app.services.liability_service import build_liability_service

campaigns_bp = Blueprint("campaigns", __name__, url_prefix="/api/v1/campaigns")


class CampaignLiabilityView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_liability_service()

    def get(self, campaign_id):
        return jsonify(self._service.liability(campaign_id).to_dict()), 200


campaigns_bp.add_url_rule("/<campaign_id>/liability",
                          view_func=CampaignLiabilityView.as_view("liability"))