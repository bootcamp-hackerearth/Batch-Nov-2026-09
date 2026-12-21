# W5D2 — SQL Joins & Four-Table Report

## Files
- `joins.sql` — Contains:
  1. `INNER JOIN`: Every loan with member and book details
  2. `LEFT JOIN ... IS NULL`: Members with no loans
  3. Self join: Books by the same author (`books b1 JOIN books b2`)
  4. Four-table report: `loans` + `members` + `books` + `fine_payments`

## Run in MySQL

Ensure `W4D4/schema.sql` and `W4D5/seed.sql` have been executed, then run:

```sql
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W5D2/joins.sql;
```
