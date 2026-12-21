"""Author ORM CRUD blueprint (/api/authors)."""

from __future__ import annotations

from flask import Blueprint, jsonify
from app.blueprints.helpers import error_response, require_json
from app.extensions import db
from app.models import Author

authors_bp = Blueprint("authors", __name__, url_prefix="/api/authors")


@authors_bp.get("")
@authors_bp.get("/")
def list_authors():
    authors = db.session.execute(db.select(Author).order_by(Author.id)).scalars().all()
    return jsonify({
        "status": "ok",
        "count": len(authors),
        "authors": [a.to_dict() for a in authors],
    }), 200


@authors_bp.get("/<int:author_id>")
def get_author(author_id: int):
    author = db.session.get(Author, author_id)
    if author is None:
        return error_response(404, f"Author {author_id} not found.")
    return jsonify({"status": "ok", "author": author.to_dict(include_books=True)}), 200


@authors_bp.post("")
@authors_bp.post("/")
def create_author():
    data, err = require_json()
    if err:
        return err

    name = data.get("name")
    country = data.get("country")
    if not isinstance(name, str) or not name.strip():
        return error_response(400, "Validation failed.", {"name": "name is required."})
    if country is not None and not isinstance(country, str):
        return error_response(400, "Validation failed.", {"country": "country must be a string."})

    author = Author(name=name.strip(), country=country.strip() if country else None)
    db.session.add(author)
    db.session.commit()
    return jsonify({"status": "ok", "author": author.to_dict()}), 201


@authors_bp.put("/<int:author_id>")
def update_author(author_id: int):
    author = db.session.get(Author, author_id)
    if author is None:
        return error_response(404, f"Author {author_id} not found.")

    data, err = require_json()
    if err:
        return err

    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return error_response(400, "Validation failed.", {"name": "name must be a non-empty string."})
        author.name = data["name"].strip()
    if "country" in data:
        if data["country"] is not None and not isinstance(data["country"], str):
            return error_response(400, "Validation failed.", {"country": "country must be a string."})
        author.country = data["country"].strip() if data["country"] else None

    db.session.commit()
    return jsonify({"status": "ok", "author": author.to_dict()}), 200


@authors_bp.delete("/<int:author_id>")
def delete_author(author_id: int):
    author = db.session.get(Author, author_id)
    if author is None:
        return error_response(404, f"Author {author_id} not found.")
    db.session.delete(author)
    db.session.commit()
    return jsonify({"status": "ok", "deleted_id": author_id}), 200
