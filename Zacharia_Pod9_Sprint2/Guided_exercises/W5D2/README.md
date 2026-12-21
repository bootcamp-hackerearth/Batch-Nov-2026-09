# W5D2 — SQL Joins & Four-Table Report

## Problem Statement
Write `joins.sql` to list every loan with member and book details using `INNER JOIN`, identify members without loans using `LEFT JOIN ... IS NULL`, find pairs of books by the same author via a self join, and build a four-table report.

## Files
- `joins.sql` — Contains:
  1. `INNER JOIN`: Every loan with member and book details
  2. `LEFT JOIN ... IS NULL`: Members with no loans
  3. Self join: Books by the same author (`books b1 JOIN books b2`)
  4. Four-table report: `loans` + `members` + `books` + `fine_payments`

## Run in MySQL

Ensure `../W4D4/schema.sql` and `../W4D5/seed.sql` have been executed, then run from the `W5D2` directory:

```sql
SOURCE joins.sql;
```
