# W5D3 — Subqueries, EXISTS & CTEs (`WITH`)

## Problem Statement
Write `subqueries.sql` to find books borrowed more than average using a scalar subquery, identify members with an active loan using `EXISTS`, retrieve each member's latest loan with a correlated subquery, and rewrite two reports using `WITH` (CTEs).

## Files
- `subqueries.sql` — Contains:
  1. Scalar subquery: Books borrowed more than average
  2. `EXISTS` subquery: Members with at least one active loan
  3. Correlated subquery: Each member's latest loan
  4. `WITH` (CTE) rewrite #1: Books borrowed more than average
  5. `WITH` (CTE) rewrite #2: Each member's latest loan + active loan count

## Run in MySQL

Ensure `../W4D4/schema.sql` and `../W4D5/seed.sql` have been executed, then run from the `W5D3` directory:

```sql
SOURCE subqueries.sql;
```
