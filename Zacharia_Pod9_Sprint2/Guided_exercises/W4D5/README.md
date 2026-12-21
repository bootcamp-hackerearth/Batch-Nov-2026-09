# W4D5 — Seed Data, 10 SELECT Queries & Transaction Rollback

## Files
- `seed.sql` — Inserts seed data into `books` (6), `members` (5), and `loans` (6).
- `queries.sql` — 10 `SELECT` queries covering `WHERE`, `ORDER BY`, `INNER JOIN`, `LEFT JOIN`, `GROUP BY`, `HAVING`, `SUM`/`AVG`/`COUNT`, correlated subquery (`EXISTS`), scalar subquery, self-join, and CTE (`WITH`).
- `transaction_rollback.sql` — Demonstrates a loan transaction (`START TRANSACTION`, `UPDATE`, `SAVEPOINT`, forced `SIGNAL` error, `ROLLBACK`) and verifies before/after state is unchanged.

## Run in MySQL

Make sure `W4D4/schema.sql` has been executed first, then run:

```sql
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W4D5/seed.sql;
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W4D5/queries.sql;
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W4D5/transaction_rollback.sql;
```
