"""SQLAlchemy ORM models for W5D5 (initial schema before adding a new column)."""

from __future__ import annotations

from datetime import datetime, timezone
from app.extensions import db


class Author(db.Model):
    __tablename__ = "authors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    country = db.Column(db.String(80), nullable=True)

    books = db.relationship(
        "Book",
        back_populates="author",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def to_dict(self, include_books: bool = False) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "country": self.country,
        }
        if include_books:
            data["books"] = [b.to_dict(include_author=False) for b in self.books]
        return data


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    published_year = db.Column(db.Integer, nullable=False)
    available_copies = db.Column(db.Integer, nullable=False, default=1)
    genre = db.Column(db.String(60), nullable=False, server_default="General")
    author_id = db.Column(db.Integer, db.ForeignKey("authors.id"), nullable=False)

    author = db.relationship("Author", back_populates="books")

    def to_dict(self, include_author: bool = True) -> dict:
        data = {
            "id": self.id,
            "isbn": self.isbn,
            "title": self.title,
            "published_year": self.published_year,
            "available_copies": self.available_copies,
            "genre": self.genre,
            "author_id": self.author_id,
        }
        if include_author and self.author is not None:
            data["author_name"] = self.author.name
        return data


class Member(db.Model):
    __tablename__ = "members"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    membership_type = db.Column(db.String(20), nullable=False, default="standard")
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "membership_type": self.membership_type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
