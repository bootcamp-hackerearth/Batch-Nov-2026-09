"""Automated tests for W5D5 migrated ORM API."""

from app import create_app
from app.extensions import db


def test_books_genre_column_and_crud():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

    client = app.test_client()

    a_resp = client.post("/api/authors", json={"name": "Martin Kleppmann", "country": "UK"})
    assert a_resp.status_code == 201
    aid = a_resp.get_json()["author"]["id"]

    b_resp = client.post(
        "/api/books",
        json={
            "isbn": "978-1-491-95035-7",
            "title": "Designing Data-Intensive Applications",
            "published_year": 2017,
            "available_copies": 2,
            "genre": "Distributed Systems",
            "author_id": aid,
        },
    )
    assert b_resp.status_code == 201
    assert b_resp.get_json()["book"]["genre"] == "Distributed Systems"

    m_resp = client.post(
        "/api/members",
        json={"full_name": "Alice Johnson", "email": "alice@example.com", "membership_type": "premium"},
    )
    assert m_resp.status_code == 201
