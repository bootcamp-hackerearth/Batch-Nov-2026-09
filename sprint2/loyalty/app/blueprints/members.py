from flask import Blueprint, jsonify, request
from flask.views import MethodView

from app.schemas import LedgerQuery, RegisterMemberRequest, get_json_body
from app.services.member_service import build_member_service

members_bp = Blueprint("members", __name__, url_prefix="/api/v1/members")


class MemberView(MethodView):
    def __init__(self, service=None):
        self._service = service or build_member_service()


class RegisterMemberView(MemberView):
    def post(self):
        req = RegisterMemberRequest.from_json(get_json_body())
        return jsonify(self._service.register(req.mobile_hash, req.email_hash)), 201


class MemberDetailView(MemberView):
    def get(self, member_id):
        return jsonify(self._service.details(member_id)), 200


class MemberLedgerView(MemberView):
    def get(self, member_id):
        query = LedgerQuery.from_args(request.args)
        return jsonify(self._service.ledger(member_id, query)), 200


members_bp.add_url_rule("", view_func=RegisterMemberView.as_view("register"))
members_bp.add_url_rule("/<member_id>", view_func=MemberDetailView.as_view("detail"))
members_bp.add_url_rule("/<member_id>/ledger", view_func=MemberLedgerView.as_view("ledger"))