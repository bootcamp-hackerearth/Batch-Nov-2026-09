# W4D5 — Seed Data, 10 SELECT Queries & Transaction Rollback

## Problem Statement
Populate all tables in `library_db` with seed data, write 10 `SELECT` queries saved in `queries.sql`, execute a loan transaction that rolls back after a forced error, and verify that the database state remains unchanged after the rollback.

## Files
- `seed.sql` — Inserts seed data into `books` (6), `members` (5), and `loans` (6).
- `queries.sql` — 10 `SELECT` queries covering `WHERE`, `ORDER BY`, `INNER JOIN`, `LEFT JOIN`, `GROUP BY`, `HAVING`, `SUM`/`AVG`/`COUNT`, correlated subquery (`EXISTS`), scalar subquery, self-join, and CTE (`WITH`).
- `transaction_rollback.sql` — Demonstrates a loan transaction (`START TRANSACTION`, `UPDATE`, `SAVEPOINT`, forced `SIGNAL` error, `ROLLBACK`) and verifies before/after state is unchanged.

## Run in MySQL

Make sure `../W4D4/schema.sql` has been executed first, then run from the `W4D5` directory:

```sql
SOURCE seed.sql;
SOURCE queries.sql;
SOURCE transaction_rollback.sql;
```
