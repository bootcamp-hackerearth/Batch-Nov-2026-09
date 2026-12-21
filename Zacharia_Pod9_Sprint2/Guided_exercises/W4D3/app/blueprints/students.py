"""Students CRUD blueprint backed by an in-memory list with field validation."""

from __future__ import annotations

import re
from typing import Any
from flask import Blueprint, current_app, jsonify, request

students_bp = Blueprint("students", __name__, url_prefix="/api/students")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _error(status_code: int, message: str, errors: dict[str, str] | None = None):
    payload: dict[str, Any] = {
        "status": "error",
        "code": status_code,
        "message": message,
    }
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status_code


def _require_json():
    if not request.is_json:
        return None, _error(
            415,
            "Content-Type must be application/json.",
            {"content_type": "Expected application/json"},
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, _error(
            400,
            "Invalid or malformed JSON payload.",
            {"body": "Expected a JSON object"},
        )
    return data, None


def _students_list() -> list[dict[str, Any]]:
    return current_app.extensions["students_list"]


def _find_student(student_id: int) -> dict[str, Any] | None:
    return next((s for s in _students_list() if s["id"] == student_id), None)


def _validate_fields(data: dict[str, Any], partial: bool = False) -> dict[str, str]:
    errors: dict[str, str] = {}

    if not partial or "name" in data:
        name = data.get("name")
        if not isinstance(name, str) or len(name.strip()) < 2:
            errors["name"] = "name is required and must be at least 2 characters."

    if not partial or "email" in data:
        email = data.get("email")
        if not isinstance(email, str) or not _EMAIL_RE.match(email.strip()):
            errors["email"] = "email is required and must be a valid email address."

    if not partial or "age" in data:
        age = data.get("age")
        if isinstance(age, bool) or not isinstance(age, int) or not (16 <= age <= 100):
            errors["age"] = "age is required and must be an integer between 16 and 100."

    if "cohort" in data:
        cohort = data.get("cohort")
        if not isinstance(cohort, str) or not cohort.strip():
            errors["cohort"] = "cohort must be a non-empty string."

    return errors


@students_bp.get("")
@students_bp.get("/")
def list_students():
    items = _students_list()
    return jsonify({"status": "ok", "count": len(items), "students": items}), 200


@students_bp.get("/<int:student_id>")
def get_student(student_id: int):
    student = _find_student(student_id)
    if student is None:
        return _error(404, f"Student {student_id} not found.")
    return jsonify({"status": "ok", "student": student}), 200


@students_bp.post("")
@students_bp.post("/")
def create_student():
    data, err = _require_json()
    if err:
        return err

    errors = _validate_fields(data, partial=False)
    if errors:
        return _error(400, "Validation failed.", errors)

    items = _students_list()
    email = data["email"].strip().lower()
    if any(s["email"].lower() == email for s in items):
        return _error(409, "A student with that email already exists.", {"email": "Already registered."})

    new_id = current_app.extensions["next_student_id"]
    current_app.extensions["next_student_id"] += 1

    student = {
        "id": new_id,
        "name": data["name"].strip(),
        "email": email,
        "age": data["age"],
        "cohort": data.get("cohort", "Nov-2026").strip(),
    }
    items.append(student)
    return jsonify({"status": "ok", "student": student}), 201


@students_bp.put("/<int:student_id>")
def update_student(student_id: int):
    student = _find_student(student_id)
    if student is None:
        return _error(404, f"Student {student_id} not found.")

    data, err = _require_json()
    if err:
        return err

    errors = _validate_fields(data, partial=True)
    if errors:
        return _error(400, "Validation failed.", errors)

    if "email" in data:
        email = data["email"].strip().lower()
        if any(s["id"] != student_id and s["email"].lower() == email for s in _students_list()):
            return _error(409, "A student with that email already exists.", {"email": "Already registered."})
        student["email"] = email

    if "name" in data:
        student["name"] = data["name"].strip()
    if "age" in data:
        student["age"] = data["age"]
    if "cohort" in data:
        student["cohort"] = data["cohort"].strip()

    return jsonify({"status": "ok", "student": student}), 200


@students_bp.delete("/<int:student_id>")
def delete_student(student_id: int):
    items = _students_list()
    for idx, student in enumerate(items):
        if student["id"] == student_id:
            items.pop(idx)
            return jsonify({"status": "ok", "deleted_id": student_id}), 200
    return _error(404, f"Student {student_id} not found.")
