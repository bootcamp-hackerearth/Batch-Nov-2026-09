# W5D5 — Library ORM API (Migrations, Secrets & Documentation)

## Problem Statement
Initialize and apply Flask-Migrate database migrations (`init`, `migrate`, `upgrade`), add a new column and upgrade again, manage secrets in `.env` with `.env.example` committed, write the API `README.md` with an updated Postman collection, and prepare the demo and five viva answers.

## Overview
Flask REST API built with the Application Factory pattern, SQLAlchemy ORM, Flask-Migrate (Alembic), Flask-CORS, and `python-dotenv`.

## Setup
1. Copy `.env.example` to `.env` and configure `SECRET_KEY`, `DATABASE_URL`, and `CORS_ORIGINS`.
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Apply database migrations:
   ```powershell
   flask --app run db upgrade
   ```
4. Start the server:
   ```powershell
   flask --app run run
   ```

## API Endpoints

| Method | Endpoint | Description | Status Codes |
| --- | --- | --- | --- |
| `GET` | `/hello` | Health/hello check | `200` |
| `GET` | `/api/authors` | List all authors | `200` |
| `GET` | `/api/authors/<id>` | Get author + their books | `200`, `404` |
| `POST` | `/api/authors` | Create author (`name`, optional `country`) | `201`, `400`, `415` |
| `PUT` | `/api/authors/<id>` | Update author | `200`, `400`, `404` |
| `DELETE` | `/api/authors/<id>` | Delete author | `200`, `404` |
| `GET` | `/api/books` | List all books (includes `genre`) | `200` |
| `GET` | `/api/books/<id>` | Get book by ID | `200`, `404` |
| `POST` | `/api/books` | Create book (`isbn`, `title`, `published_year`, `author_id`, optional `genre`) | `201`, `400`, `404`, `409` |
| `PUT` | `/api/books/<id>` | Update book | `200`, `400`, `404` |
| `DELETE` | `/api/books/<id>` | Delete book | `200`, `404` |
| `GET` | `/api/members` | List all members | `200` |
| `GET` | `/api/members/<id>` | Get member by ID | `200`, `404` |
| `POST` | `/api/members` | Create member (`full_name`, `email`, `membership_type`) | `201`, `400`, `409` |
| `PUT` | `/api/members/<id>` | Update member | `200`, `400`, `404` |
| `DELETE` | `/api/members/<id>` | Delete member | `200`, `404` |

## Postman Collection
Import `postman/W5D5_Migrated_API.postman_collection.json` into Postman and run against `http://127.0.0.1:5000`.
