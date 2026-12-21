"""Consistent JSON error handlers and field-level validation formatting."""

from __future__ import annotations

from typing import Any

from flask import Flask, jsonify
from pydantic import ValidationError
#Imports the exception Pydantic raises whenever incoming request data fails schema validation (e.g., missing required field, wrong type, negative points).
from sqlalchemy.exc import IntegrityError
#Imports the exception SQLAlchemy raises when a database constraint fails (e.g., duplicate unique mobile_hash, missing foreign key, or NOT NULL violation).
from werkzeug.exceptions import HTTPException
#Imports the base class for Flask/Werkzeug's built-in HTTP errors like 404 Not Found, 405 Method Not Allowed, or 401 Unauthorized.

class ApiError(Exception):
    """Structured domain or request error returned as JSON."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error: str = "bad_request",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error = error
        self.details = details


def _format_pydantic_errors(exc: ValidationError) -> dict[str, list[str]]:
    """Group Pydantic validation errors by field path for client clarity."""
    field_errors: dict[str, list[str]] = {}
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "_root"
        field_errors.setdefault(loc, []).append(err.get("msg", "Invalid value"))
    return field_errors


def register_error_handlers(app: Flask) -> None:
    """Register global JSON error handlers on the Flask application."""

    @app.errorhandler(ApiError)
    def handle_api_error(exc: ApiError):
        payload: dict[str, Any] = {
            "error": exc.error,
            "message": exc.message,
        }
        if exc.details is not None:
            payload["details"] = exc.details
        return jsonify(payload), exc.status_code

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        return (
            jsonify(
                {
                    "error": "validation_error",
                    "message": "Request validation failed.",
                    "details": _format_pydantic_errors(exc),
                }
            ),
            422,
        )

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(exc: IntegrityError):
        return (
            jsonify(
                {
                    "error": "conflict",
                    "message": "Database constraint violated.",
                }
            ),
            409,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        return (
            jsonify(
                {
                    "error": exc.name.lower().replace(" ", "_"),
                    "message": exc.description or exc.name,
                }
            ),
            exc.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception("Unhandled exception: %s", exc)
        return (
            jsonify(
                {
                    "error": "internal_server_error",
                    "message": "An unexpected error occurred.",
                }
            ),
            500,
        )
