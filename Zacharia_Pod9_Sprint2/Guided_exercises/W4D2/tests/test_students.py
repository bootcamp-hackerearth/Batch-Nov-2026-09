"""Automated tests for W4D2 app factory, config classes, and /api/students blueprint."""

import os
from app import create_app


def test_config_classes_and_env_vars():
    os.environ["APP_NAME"] = "Custom Test API"
    try:
        from importlib import reload
        import app.config as cfg
        reload(cfg)

        dev_app = create_app("development")
        assert dev_app.config["DEBUG"] is True
        assert dev_app.config["TESTING"] is False

        test_app = create_app("testing")
        assert test_app.config["TESTING"] is True
        assert test_app.config["DEBUG"] is False
    finally:
        os.environ.pop("APP_NAME", None)


def test_hello_endpoint():
    app = create_app("testing")
    client = app.test_client()
    resp = client.get("/hello")
    assert resp.status_code == 200
    assert resp.get_json()["env"] == "testing"


def test_list_and_get_students():
    client = create_app("testing").test_client()
    resp = client.get("/api/students")
    assert resp.status_code == 200
    assert resp.get_json()["count"] == 2

    resp_one = client.get("/api/students/1")
    assert resp_one.status_code == 200
    assert resp_one.get_json()["student"]["name"] == "Alice"

    resp_missing = client.get("/api/students/999")
    assert resp_missing.status_code == 404


def test_create_update_delete_student():
    client = create_app("testing").test_client()

    # Invalid create
    bad = client.post("/api/students", json={"name": "", "email": "bad"})
    assert bad.status_code == 400
    assert "name" in bad.get_json()["errors"]
    assert "email" in bad.get_json()["errors"]
    assert "cohort" in bad.get_json()["errors"]

    # Valid create
    created = client.post(
        "/api/students",
        json={"name": "Charlie", "email": "charlie@example.com", "cohort": "Nov-2026"},
    )
    assert created.status_code == 201
    new_id = created.get_json()["student"]["id"]

    # Duplicate email
    dup = client.post(
        "/api/students",
        json={"name": "Charlie 2", "email": "charlie@example.com", "cohort": "Nov-2026"},
    )
    assert dup.status_code == 409

    # Update
    updated = client.put(f"/api/students/{new_id}", json={"cohort": "Dec-2026"})
    assert updated.status_code == 200
    assert updated.get_json()["student"]["cohort"] == "Dec-2026"

    # Delete
    deleted = client.delete(f"/api/students/{new_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/students/{new_id}").status_code == 404
