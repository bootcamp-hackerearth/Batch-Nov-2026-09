from flask import Flask, request, jsonify
from sqlalchemy.exc import IntegrityError
from models import Base, engine, SessionLocal, Book, Author, Member

app = Flask(__name__)
Base.metadata.create_all(engine)

def get_session():
    return SessionLocal()


# CREATE BOOK
@app.route("/books", methods=["POST"])
def create_book():
    data = request.get_json()

    session = get_session()

    try:
        author = session.get(Author, data["author_id"])

        if not author:
            return jsonify({"error": "Author not found"}), 404

        book = Book(
            title=data["title"],
            isbn=data["isbn"],
            published_year=data.get("published_year"),
            available_copies=data.get("available_copies", 1),
            author_id=data["author_id"]
        )

        session.add(book)
        session.commit()

        return jsonify({
            "message": "Book created",
            "book_id": book.book_id
        }), 201

    except IntegrityError:
        session.rollback()
        return jsonify({"error": "ISBN already exists or invalid data"}), 400

    finally:
        session.close()


# READ ALL BOOKS
@app.route("/books", methods=["GET"])
def get_books():
    session = get_session()

    try:
        books = session.query(Book).all()

        result = [{
            "book_id": b.book_id,
            "title": b.title,
            "isbn": b.isbn,
            "published_year": b.published_year,
            "available_copies": b.available_copies,
            "author_id": b.author_id,
            "author_name": b.author.name if b.author else None
        } for b in books]

        return jsonify(result)

    finally:
        session.close()


# READ SINGLE BOOK
@app.route("/books/<int:book_id>", methods=["GET"])
def get_book(book_id):
    session = get_session()

    try:
        book = session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404

        return jsonify({
            "book_id": book.book_id,
            "title": book.title,
            "isbn": book.isbn,
            "published_year": book.published_year,
            "available_copies": book.available_copies,
            "author_id": book.author_id,
            "author_name": book.author.name if book.author else None
        })

    finally:
        session.close()


# UPDATE BOOK
@app.route("/books/<int:book_id>", methods=["PUT"])
def update_book(book_id):
    data = request.get_json()
    session = get_session()

    try:
        book = session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404

        book.title = data.get("title", book.title)
        book.isbn = data.get("isbn", book.isbn)
        book.published_year = data.get(
            "published_year", book.published_year
        )
        book.available_copies = data.get(
            "available_copies", book.available_copies
        )

        if "author_id" in data:
            author = session.get(Author, data["author_id"])
            if not author:
                return jsonify({"error": "Author not found"}), 404

            book.author_id = author.author_id

        session.commit()
        return jsonify({"message": "Book updated"})

    except IntegrityError:
        session.rollback()
        return jsonify({"error": "ISBN already exists or invalid data"}), 400

    finally:
        session.close()

# DELETE BOOK
@app.route("/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    session = get_session()

    try:
        book = session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404

        session.delete(book)
        session.commit()
        return jsonify({"message": "Book deleted"})

    finally:
        session.close()

if __name__ == "__main__":
    app.run(debug=True)