# W5D5 — Demo Rehearsal & 5 Viva Answers

## Demo Flow (3-4 minutes)
1. Show `.env.example` (no real secrets) vs `.env` (gitignored) loaded by `python-dotenv` in `create_app()`.
2. Show `migrations/versions/` with the initial migration and the second migration adding `books.genre`.
3. Run `flask --app run db current` to prove the DB is at the latest revision.
4. Start `flask --app run run` and run the Postman collection (`GET /hello`, `POST /api/authors`, `POST /api/books` with `genre`, `GET /api/authors/1`, `POST /api/members`, and an invalid `400` validation case).

## Five Viva Questions & Answers

1. **Why use `create_app()` (Application Factory) instead of a global `app = Flask(__name__)`?**
   It allows creating multiple isolated app instances with different configurations (`development`, `testing`, `production`), avoids circular imports with extensions like `db` and `migrate`, and makes automated testing clean.

2. **How does `Flask-Migrate` differ from `db.create_all()`?**
   `db.create_all()` only creates missing tables and cannot alter existing tables when models change. `Flask-Migrate` (wrapping Alembic) tracks incremental schema revisions in `migrations/versions/` so changes like adding `books.genre` can be applied (`upgrade`) and reverted (`downgrade`) safely without dropping data.

3. **Why do we commit `.env.example` and keep `.env` out of Git?**
   `.env` holds sensitive credentials (`SECRET_KEY`, database passwords in `DATABASE_URL`) that must never be exposed in version control. `.env.example` documents the required environment variable names and format so teammates can configure their local `.env` safely.

4. **How is the one-to-many relationship between `Author` and `Book` modeled in SQLAlchemy?**
   `Book` has a foreign key `author_id = db.Column(db.Integer, db.ForeignKey("authors.id"), nullable=False)`, and both models define `db.relationship(..., back_populates=...)`. Setting `cascade="all, delete-orphan"` on `Author.books` ensures deleting an author cleanly removes orphaned books.

5. **How do you prevent `IntegrityError` crashes and return clean API errors?**
   Input is validated before DB writes (returning `400` with field-level `errors`), `IntegrityError` on unique constraints (like duplicate `isbn` or `email`) is caught with `db.session.rollback()` and mapped to `409 Conflict`, and global `@app.errorhandler` handlers ensure all HTTP/server errors return structured JSON.
