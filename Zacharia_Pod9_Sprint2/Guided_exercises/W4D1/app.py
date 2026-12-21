"""W4D1 Flask Basics: Hello route, JSON GET/POST endpoints, and status code handling."""

from __future__ import annotations

from typing import Any
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException


def _initial_members() -> dict[str, dict[str, Any]]:
    """Return initial in-memory loyalty members for W4D1 exercises."""
    return {
        "M001": {"member_id": "M001", "name": "Alice", "balance": 250},
        "M002": {"member_id": "M002", "name": "Bob", "balance": 100},
    }


def _initial_coupons() -> dict[str, dict[str, Any]]:
    """Return initial in-memory coupons for validation exercises."""
    return {
        "SAVE20": {"code": "SAVE20", "discount_percent": 20, "min_order": 50.0, "active": True},
        "EXPIRED10": {"code": "EXPIRED10", "discount_percent": 10, "min_order": 0.0, "active": False},
    }


def _error_response(status_code: int, message: str, errors: dict[str, str] | None = None):
    """Build a consistent JSON error response."""
    payload: dict[str, Any] = {
        "status": "error",
        "code": status_code,
        "message": message,
    }
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status_code


def _require_json_body() -> tuple[dict[str, Any] | None, tuple[Any, int] | None]:
    """Ensure the request has a valid JSON object body."""
    if not request.is_json:
        return None, _error_response(
            415,
            "Content-Type must be application/json.",
            {"content_type": "Expected application/json"},
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, _error_response(
            400,
            "Invalid or malformed JSON payload.",
            {"body": "Expected a JSON object"},
        )
    return data, None


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    members = _initial_members()
    coupons = _initial_coupons()

    @app.get("/")
    @app.get("/hello")
    def hello():
        """Simple hello route for `flask run` verification."""
        return jsonify({
            "status": "ok",
            "message": "Hello from Loyalty & Coupons Flask API!",
        }), 200

    @app.get("/api/v1/loyalty/members/<string:member_id>/balance")
    def get_member_balance(member_id: str):
        """Return the current points balance for a member."""
        clean_id = member_id.strip()
        if not clean_id or len(clean_id) > 32:
            return _error_response(
                400,
                "Invalid member_id.",
                {"member_id": "Must be a non-empty string up to 32 characters."},
            )

        member = members.get(clean_id)
        if member is None:
            return _error_response(404, f"Member '{clean_id}' not found.")

        return jsonify({
            "status": "ok",
            "member_id": member["member_id"],
            "name": member["name"],
            "balance": member["balance"],
        }), 200

    @app.post("/api/v1/loyalty/earn")
    def earn_points():
        """Credit loyalty points to an existing member."""
        data, err = _require_json_body()
        if err:
            return err

        errors: dict[str, str] = {}
        member_id = data.get("member_id")
        points = data.get("points")
        reason = data.get("reason", "purchase")

        if not isinstance(member_id, str) or not member_id.strip():
            errors["member_id"] = "member_id is required and must be a non-empty string."
        if isinstance(points, bool) or not isinstance(points, int) or points <= 0:
            errors["points"] = "points is required and must be a positive integer."
        if not isinstance(reason, str) or not reason.strip():
            errors["reason"] = "reason must be a non-empty string."

        if errors:
            return _error_response(400, "Validation failed.", errors)

        clean_id = member_id.strip()
        member = members.get(clean_id)
        if member is None:
            return _error_response(404, f"Member '{clean_id}' not found.")

        member["balance"] += points
        return jsonify({
            "status": "ok",
            "message": "Points earned successfully.",
            "member_id": member["member_id"],
            "points_added": points,
            "reason": reason.strip(),
            "balance": member["balance"],
        }), 201

    @app.post("/api/v1/loyalty/redeem")
    def redeem_points():
        """Redeem loyalty points from an existing member's balance."""
        data, err = _require_json_body()
        if err:
            return err

        errors: dict[str, str] = {}
        member_id = data.get("member_id")
        points = data.get("points")

        if not isinstance(member_id, str) or not member_id.strip():
            errors["member_id"] = "member_id is required and must be a non-empty string."
        if isinstance(points, bool) or not isinstance(points, int) or points <= 0:
            errors["points"] = "points is required and must be a positive integer."

        if errors:
            return _error_response(400, "Validation failed.", errors)

        clean_id = member_id.strip()
        member = members.get(clean_id)
        if member is None:
            return _error_response(404, f"Member '{clean_id}' not found.")

        if member["balance"] < points:
            return _error_response(
                422,
                "Insufficient points balance.",
                {"points": f"Requested {points}, available {member['balance']}."},
            )

        member["balance"] -= points
        return jsonify({
            "status": "ok",
            "message": "Points redeemed successfully.",
            "member_id": member["member_id"],
            "points_redeemed": points,
            "balance": member["balance"],
        }), 200

    @app.post("/api/v1/coupons/validate")
    def validate_coupon():
        """Validate a coupon code against an order total."""
        data, err = _require_json_body()
        if err:
            return err

        errors: dict[str, str] = {}
        code = data.get("code")
        order_total = data.get("order_total")

        if not isinstance(code, str) or not code.strip():
            errors["code"] = "code is required and must be a non-empty string."
        if isinstance(order_total, bool) or not isinstance(order_total, (int, float)) or order_total < 0:
            errors["order_total"] = "order_total is required and must be a non-negative number."

        if errors:
            return _error_response(400, "Validation failed.", errors)

        clean_code = code.strip().upper()
        coupon = coupons.get(clean_code)
        if coupon is None:
            return _error_response(404, f"Coupon '{clean_code}' not found.")

        if not coupon["active"]:
            return _error_response(
                422,
                f"Coupon '{clean_code}' is inactive or expired.",
                {"code": "Coupon is not active."},
            )

        if order_total < coupon["min_order"]:
            return _error_response(
                422,
                f"Order total must be at least {coupon['min_order']} to use '{clean_code}'.",
                {"order_total": f"Minimum order is {coupon['min_order']}."},
            )

        discount_amount = round(order_total * (coupon["discount_percent"] / 100.0), 2)
        return jsonify({
            "status": "ok",
            "valid": True,
            "code": clean_code,
            "discount_percent": coupon["discount_percent"],
            "discount_amount": discount_amount,
            "final_total": round(order_total - discount_amount, 2),
        }), 200

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        """Return JSON for standard HTTP errors (404, 405, etc.)."""
        return _error_response(exc.code or 500, exc.description or "HTTP error")

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        """Return JSON 500 for unhandled exceptions."""
        return _error_response(500, "Internal server error.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
