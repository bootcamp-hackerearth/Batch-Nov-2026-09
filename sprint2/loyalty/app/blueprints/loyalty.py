
from flask import Blueprint, jsonify
from flask.views import MethodView

from app.schemas import (
    EarnRequest,
    RedeemRequest,
    get_json_body,
)
from app.services.loyalty_service import build_loyalty_service


loyalty_bp = Blueprint(
    "loyalty",
    __name__,
    url_prefix="/api/v1/loyalty"
)


class LoyaltyView(MethodView):
    """
    Base class for loyalty API views.

    Every view gets a loyalty service.
    The service can also be injected during testing.
    """

    def __init__(self, service=None):
        self._service = service or build_loyalty_service()


class EarnView(LoyaltyView):

    def post(self):
        req = EarnRequest.from_json(get_json_body())

        result = self._service.earn(
            req.member_id,
            req.source_ref,
            req.net_amount_inr,
            req.campaign_id
        )

        return jsonify(result.to_dict()), (
            201 if result.created else 200
        )


class RedeemView(LoyaltyView):

    def post(self):
        req = RedeemRequest.from_json(get_json_body())

        result = self._service.redeem(
            req.member_id,
            req.points,
            req.source_ref
        )

        return jsonify(result), 201


class BalanceView(LoyaltyView):

    def get(self, member_id):
        result = self._service.balance(member_id)

        return jsonify(result), 200


# Register API routes

loyalty_bp.add_url_rule(
    "/earn",
    view_func=EarnView.as_view("earn")
)

loyalty_bp.add_url_rule(
    "/redeem",
    view_func=RedeemView.as_view("redeem")
)

loyalty_bp.add_url_rule(
    "/members/<member_id>/balance",
    view_func=BalanceView.as_view("balance")
)
