"""Students blueprint mounted under /api/students."""

from __future__ import annotations

from typing import Any
from flask import Blueprint, current_app, jsonify, request

students_bp = Blueprint("students", __name__, url_prefix="/api/students")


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


def _store() -> dict[str, Any]:
    """Return the app-scoped in-memory student store."""
    return current_app.extensions["students_store"]


def _validate_student_payload(data: dict[str, Any], partial: bool = False) -> dict[str, str]:
    """Validate student fields for POST (full) or PUT (partial/full)."""
    errors: dict[str, str] = {}

    if not partial or "name" in data:
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            errors["name"] = "name is required and must be a non-empty string."

    if not partial or "email" in data:
        email = data.get("email")
        if not isinstance(email, str) or "@" not in email or not email.strip():
            errors["email"] = "email is required and must be a valid email address."

    if not partial or "cohort" in data:
        cohort = data.get("cohort")
        if not isinstance(cohort, str) or not cohort.strip():
            errors["cohort"] = "cohort is required and must be a non-empty string."

    return errors


@students_bp.get("")
@students_bp.get("/")
def list_students():
    """List all students, optionally filtered by ?cohort=."""
    store = _store()
    cohort_filter = request.args.get("cohort", "").strip().lower()
    items = list(store["items"].values())
    if cohort_filter:
        items = [s for s in items if s["cohort"].lower() == cohort_filter]
    return jsonify({"status": "ok", "count": len(items), "students": items}), 200


@students_bp.get("/<int:student_id>")
def get_student(student_id: int):
    """Fetch a single student by ID."""
    student = _store()["items"].get(student_id)
    if student is None:
        return _error(404, f"Student {student_id} not found.")
    return jsonify({"status": "ok", "student": student}), 200


@students_bp.post("")
@students_bp.post("/")
def create_student():
    """Create a new student record."""
    data, err = _require_json()
    if err:
        return err

    errors = _validate_student_payload(data, partial=False)
    if errors:
        return _error(400, "Validation failed.", errors)

    store = _store()
    email = data["email"].strip().lower()
    if any(s["email"].lower() == email for s in store["items"].values()):
        return _error(409, "A student with that email already exists.", {"email": "Already registered."})

    new_id = store["next_id"]
    store["next_id"] += 1
    student = {
        "id": new_id,
        "name": data["name"].strip(),
        "email": email,
        "cohort": data["cohort"].strip(),
    }
    store["items"][new_id] = student
    return jsonify({"status": "ok", "student": student}), 201


@students_bp.put("/<int:student_id>")
def update_student(student_id: int):
    """Update an existing student record."""
    store = _store()
    student = store["items"].get(student_id)
    if student is None:
        return _error(404, f"Student {student_id} not found.")

    data, err = _require_json()
    if err:
        return err

    errors = _validate_student_payload(data, partial=True)
    if errors:
        return _error(400, "Validation failed.", errors)

    if "email" in data:
        new_email = data["email"].strip().lower()
        if any(s["id"] != student_id and s["email"].lower() == new_email for s in store["items"].values()):
            return _error(409, "A student with that email already exists.", {"email": "Already registered."})
        student["email"] = new_email

    if "name" in data:
        student["name"] = data["name"].strip()
    if "cohort" in data:
        student["cohort"] = data["cohort"].strip()

    return jsonify({"status": "ok", "student": student}), 200


@students_bp.delete("/<int:student_id>")
def delete_student(student_id: int):
    """Delete a student record by ID."""
    store = _store()
    student = store["items"].pop(student_id, None)
    if student is None:
        return _error(404, f"Student {student_id} not found.")
    return jsonify({"status": "ok", "deleted_id": student_id}), 200
