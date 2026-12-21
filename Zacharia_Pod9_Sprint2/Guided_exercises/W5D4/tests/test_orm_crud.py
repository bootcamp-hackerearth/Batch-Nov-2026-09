"""Automated tests for W5D4 SQLAlchemy ORM models, one-to-many relationship, and CRUD."""

from app import create_app


def test_author_books_one_to_many_and_crud():
    app = create_app("testing")
    client = app.test_client()

    # Create author
    a_resp = client.post("/api/authors", json={"name": "Robert C. Martin", "country": "USA"})
    assert a_resp.status_code == 201
    author_id = a_resp.get_json()["author"]["id"]

    # Create two books for that author
    b1 = client.post(
        "/api/books",
        json={
            "isbn": "978-0-13-235088-4",
            "title": "Clean Code",
            "published_year": 2008,
            "available_copies": 3,
            "author_id": author_id,
        },
    )
    assert b1.status_code == 201
    book_id = b1.get_json()["book"]["id"]

    b2 = client.post(
        "/api/books",
        json={
            "isbn": "978-0-13-449416-6",
            "title": "Clean Architecture",
            "published_year": 2017,
            "available_copies": 2,
            "author_id": author_id,
        },
    )
    assert b2.status_code == 201

    # Verify one-to-many relationship on GET /api/authors/<id>
    author_detail = client.get(f"/api/authors/{author_id}")
    assert author_detail.status_code == 200
    books = author_detail.get_json()["author"]["books"]
    assert len(books) == 2

    # Update book
    u_resp = client.put(f"/api/books/{book_id}", json={"available_copies": 5})
    assert u_resp.status_code == 200
    assert u_resp.get_json()["book"]["available_copies"] == 5

    # Duplicate ISBN -> 409
    dup = client.post(
        "/api/books",
        json={
            "isbn": "978-0-13-235088-4",
            "title": "Duplicate",
            "published_year": 2020,
            "author_id": author_id,
        },
    )
    assert dup.status_code == 409

    # Delete book
    d_resp = client.delete(f"/api/books/{book_id}")
    assert d_resp.status_code == 200
    assert client.get(f"/api/books/{book_id}").status_code == 404


def test_member_orm_crud():
    client = create_app("testing").test_client()

    m_resp = client.post(
        "/api/members",
        json={"full_name": "Alice Johnson", "email": "alice@example.com", "membership_type": "premium"},
    )
    assert m_resp.status_code == 201
    mid = m_resp.get_json()["member"]["id"]

    assert client.get(f"/api/members/{mid}").status_code == 200
    assert client.put(f"/api/members/{mid}", json={"full_name": "Alice J."}).get_json()["member"]["full_name"] == "Alice J."
    assert client.delete(f"/api/members/{mid}").status_code == 200
    assert client.get(f"/api/members/{mid}").status_code == 404
