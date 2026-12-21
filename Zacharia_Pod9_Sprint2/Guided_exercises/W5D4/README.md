# W5D4 — SQLAlchemy + PyMySQL ORM CRUD

## Problem Statement
Install SQLAlchemy and PyMySQL, define `Author`, `Book`, and `Member` ORM models with a one-to-many relationship between authors and books, replace in-memory storage in the Flask API with ORM CRUD operations, and test every endpoint in Postman against MySQL.

## Setup
1. Create the MySQL database once:
   ```sql
   CREATE DATABASE IF NOT EXISTS library_orm_db;
   ```
2. Copy `.env.example` to `.env` and set your MySQL password in `DATABASE_URL`.
3. Run the Flask server (tables are created automatically via `db.create_all()`):
   ```powershell
   flask --app run run
   ```
4. Import `postman/W5D4_SQLAlchemy_ORM_CRUD.postman_collection.json` into Postman and test all endpoints against MySQL.
