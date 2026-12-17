# Member Activity Report

## Purpose

The Member Activity report shows every member and the number of rows that
member has in `points_ledger`.

```sql
SELECT
m.member_id,
m.tier,
COUNT(p.entry_id) AS transaction_count
FROM member m
LEFT JOIN points_ledger p
ON m.member_id = p.member_id
GROUP BY
m.member_id,
m.tier
ORDER BY
m.member_id;
```

## Why LEFT JOIN is used

An inner join would omit members who have never earned, redeemed or expired
points. `LEFT JOIN` keeps every member and adds matching ledger rows when they
exist.

## How the count works

`COUNT(p.entry_id)` counts ledger entry IDs that are present. For a member with
no matching ledger row, that value is `NULL` in the unmatched join result, and
SQL returns `0`.

`COUNT(*)` would instead count the unmatched member row and incorrectly return
`1` for a member with no transactions.
