"""Book ORM CRUD blueprint (/api/books)."""

from __future__ import annotations

from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError
from app.blueprints.helpers import error_response, require_json
from app.extensions import db
from app.models import Author, Book

books_bp = Blueprint("books", __name__, url_prefix="/api/books")


@books_bp.get("")
@books_bp.get("/")
def list_books():
    books = db.session.execute(db.select(Book).order_by(Book.id)).scalars().all()
    return jsonify({
        "status": "ok",
        "count": len(books),
        "books": [b.to_dict() for b in books],
    }), 200


@books_bp.get("/<int:book_id>")
def get_book(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        return error_response(404, f"Book {book_id} not found.")
    return jsonify({"status": "ok", "book": book.to_dict()}), 200


@books_bp.post("")
@books_bp.post("/")
def create_book():
    data, err = require_json()
    if err:
        return err

    errors: dict[str, str] = {}
    isbn = data.get("isbn")
    title = data.get("title")
    published_year = data.get("published_year")
    available_copies = data.get("available_copies", 1)
    author_id = data.get("author_id")

    if not isinstance(isbn, str) or not isbn.strip():
        errors["isbn"] = "isbn is required."
    if not isinstance(title, str) or not title.strip():
        errors["title"] = "title is required."
    if isinstance(published_year, bool) or not isinstance(published_year, int):
        errors["published_year"] = "published_year must be an integer."
    if isinstance(available_copies, bool) or not isinstance(available_copies, int) or available_copies < 0:
        errors["available_copies"] = "available_copies must be a non-negative integer."
    if isinstance(author_id, bool) or not isinstance(author_id, int):
        errors["author_id"] = "author_id must be an integer."

    if errors:
        return error_response(400, "Validation failed.", errors)

    if db.session.get(Author, author_id) is None:
        return error_response(404, f"Author {author_id} not found.")

    book = Book(
        isbn=isbn.strip(),
        title=title.strip(),
        published_year=published_year,
        available_copies=available_copies,
        author_id=author_id,
    )
    db.session.add(book)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response(409, "A book with that ISBN already exists.", {"isbn": "Duplicate ISBN."})

    return jsonify({"status": "ok", "book": book.to_dict()}), 201


@books_bp.put("/<int:book_id>")
def update_book(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        return error_response(404, f"Book {book_id} not found.")

    data, err = require_json()
    if err:
        return err

    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return error_response(400, "Validation failed.", {"title": "title must be non-empty."})
        book.title = data["title"].strip()
    if "available_copies" in data:
        ac = data["available_copies"]
        if isinstance(ac, bool) or not isinstance(ac, int) or ac < 0:
            return error_response(400, "Validation failed.", {"available_copies": "Must be >= 0."})
        book.available_copies = ac
    if "author_id" in data:
        if db.session.get(Author, data["author_id"]) is None:
            return error_response(404, f"Author {data['author_id']} not found.")
        book.author_id = data["author_id"]

    db.session.commit()
    return jsonify({"status": "ok", "book": book.to_dict()}), 200


@books_bp.delete("/<int:book_id>")
def delete_book(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        return error_response(404, f"Book {book_id} not found.")
    db.session.delete(book)
    db.session.commit()
    return jsonify({"status": "ok", "deleted_id": book_id}), 200
