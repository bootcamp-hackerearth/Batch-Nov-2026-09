"""Shared JSON/error helpers for W5D4 blueprints."""

from __future__ import annotations

from typing import Any
from flask import jsonify, request


def error_response(status_code: int, message: str, errors: dict[str, str] | None = None):
    payload: dict[str, Any] = {
        "status": "error",
        "code": status_code,
        "message": message,
    }
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status_code


def require_json():
    if not request.is_json:
        return None, error_response(
            415,
            "Content-Type must be application/json.",
            {"content_type": "Expected application/json"},
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, error_response(
            400,
            "Invalid or malformed JSON payload.",
            {"body": "Expected a JSON object"},
        )
    return data, None
