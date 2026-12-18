from flask import Blueprint, jsonify
from flask.views import MethodView

from app.domain.coupon_rules import Reason
from app.errors import UnprocessableError
from app.schemas import RedeemCouponRequest, ValidateCouponRequest, get_json_body
from app.services.coupon_service import build_coupon_service

coupons_bp = Blueprint("coupons", __name__, url_prefix="/api/v1/coupons")


class CouponView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_coupon_service()


class ValidateCouponView(CouponView):
    def post(self):
        req = ValidateCouponRequest.from_json(get_json_body(UnprocessableError))
        result = self._service.validate(req)
        status = 422 if result.reason is Reason.STACKING else 200     # T-05
        return jsonify(result.to_dict()), status


class RedeemCouponView(CouponView):
    def post(self):
        req = RedeemCouponRequest.from_json(get_json_body())
        return jsonify(self._service.redeem(req)), 201


coupons_bp.add_url_rule("/validate", view_func=ValidateCouponView.as_view("validate"))
coupons_bp.add_url_rule("/redeem", view_func=RedeemCouponView.as_view("redeem"))