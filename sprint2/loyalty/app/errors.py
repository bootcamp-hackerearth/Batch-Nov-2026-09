from flask import jsonify, current_app
from werkzeug.exceptions import HTTPException
from app.extensions import db


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(AppError):        # malformed body: missing field, wrong type
    status_code = 400
    code = "validation_error"

class UnprocessableError(AppError):     # well-formed but breaks a business rule
    status_code = 422
    code = "unprocessable"

class NotFoundError(AppError):
    status_code = 404
    code = "not_found"

class ConflictError(AppError):
    status_code = 409
    code = "conflict"

class InsufficientBalanceError(ConflictError):
    code = "insufficient_balance"

class StackingNotAllowedError(UnprocessableError):
    code = "stacking_not_allowed"

class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


def error_response(status, code, message, details=None):
    body = {"error": {"code": code, "message": message, "details": details or {}}}
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return error_response(e.status_code, e.code, e.message, e.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(e):          # unknown route (404), wrong method (405), ...
        return error_response(e.code, e.name.lower().replace(" ", "_"), e.description)

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        db.session.rollback()
        current_app.logger.exception("Unhandled error")
        return error_response(500, "internal_error", "an unexpected error occurred")

  