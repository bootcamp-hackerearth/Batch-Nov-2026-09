# W5D1 — Aggregates, GROUP BY/HAVING & CASE Classification

## Problem Statement
Write 10 documented SQL queries in `aggregates.sql` to count books and members, compute loan statistics, group books by author and members by loan count using `HAVING`, and classify loans as `returned`, `on time`, or `overdue` using `CASE`.

## Files
- `aggregates.sql` — 10 documented SQL queries on `library_db`:
  1. Catalog & membership counts
  2. Overall loan & fine statistics (`COUNT`, `SUM`, `AVG`, `MAX`, `MIN`)
  3. Books grouped by `author`
  4. Books grouped by `author` with `HAVING` (copies currently on loan)
  5. Members grouped by loan count with `HAVING`
  6. Membership tier summary with `HAVING`
  7. Loan classification with `CASE` (`returned`, `on time`, `overdue`)
  8. Loan counts per `CASE` classification
  9. Per-member conditional `CASE` counts
  10. Monthly loan & fine summary with `HAVING`

## Run in MySQL

Ensure `../W4D4/schema.sql` and `../W4D5/seed.sql` have been executed, then run from the `W5D1` directory:

```sql
SOURCE aggregates.sql;
```
