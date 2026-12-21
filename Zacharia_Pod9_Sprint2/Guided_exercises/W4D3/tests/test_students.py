"""Automated tests for W4D3 CRUD, field validation, JSON error handlers, and CORS."""

from app import create_app


def test_crud_in_memory_list():
    client = create_app("testing").test_client()

    # List
    resp = client.get("/api/students")
    assert resp.status_code == 200
    assert resp.get_json()["count"] == 2

    # Create
    created = client.post(
        "/api/students",
        json={"name": "Charlie", "email": "charlie@example.com", "age": 21, "cohort": "Nov-2026"},
    )
    assert created.status_code == 201
    sid = created.get_json()["student"]["id"]

    # Read
    fetched = client.get(f"/api/students/{sid}")
    assert fetched.status_code == 200
    assert fetched.get_json()["student"]["name"] == "Charlie"

    # Update
    updated = client.put(f"/api/students/{sid}", json={"age": 23})
    assert updated.status_code == 200
    assert updated.get_json()["student"]["age"] == 23

    # Delete
    deleted = client.delete(f"/api/students/{sid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/students/{sid}").status_code == 404


def test_validation_and_json_error_handlers():
    client = create_app("testing").test_client()

    # Field validation errors
    bad = client.post(
        "/api/students",
        json={"name": "A", "email": "not-an-email", "age": 12},
    )
    assert bad.status_code == 400
    errors = bad.get_json()["errors"]
    assert "name" in errors
    assert "email" in errors
    assert "age" in errors

    # Non-JSON body -> 415
    non_json = client.post("/api/students", data="plain text")
    assert non_json.status_code == 415
    assert non_json.get_json()["status"] == "error"

    # 405 Method Not Allowed -> JSON
    method_err = client.patch("/api/students/1")
    assert method_err.status_code == 405
    assert method_err.get_json()["status"] == "error"


def test_cors_restricted_to_localhost_5001():
    client = create_app("testing").test_client()

    allowed = client.get("/api/students", headers={"Origin": "http://localhost:5001"})
    assert allowed.status_code == 200
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:5001"

    blocked = client.get("/api/students", headers={"Origin": "http://evil.example.com"})
    assert blocked.status_code == 200
    assert blocked.headers.get("Access-Control-Allow-Origin") is None
