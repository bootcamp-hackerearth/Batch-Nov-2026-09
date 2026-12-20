# Points Expiry Report (P5)

## Overview

The Points Expiry Report provides read-only analytics on expired loyalty points per member and overall expiry transaction statistics without modifying member balances or ledger history.

## Endpoint

- **Method**: `GET`
- **Path**: `/api/v1/reports/expiry`

### Sample Response (`200 OK`)

```json
{
  "report": "points_expiry",
  "count": 3,
  "summary": {
    "total_expired_points": 100,
    "total_expiry_transactions": 1,
    "members_with_expired_points": 1,
    "avg_expired_per_transaction": 100.0
  },
  "data": [
    {
      "member_id": "M001",
      "tier": "Silver",
      "expired_points": 0,
      "expiry_transaction_count": 0,
      "avg_expired_points": 0.0,
      "first_expired_date": null,
      "last_expired_date": null,
      "scheduled_expiry_lot_count": 0,
      "next_scheduled_expiry_date": null
    },
    {
      "member_id": "M002",
      "tier": "Gold",
      "expired_points": 100,
      "expiry_transaction_count": 1,
      "avg_expired_points": 100.0,
      "first_expired_date": "2026-02-05",
      "last_expired_date": "2026-02-05",
      "scheduled_expiry_lot_count": 0,
      "next_scheduled_expiry_date": null
    }
  ]
}
```

## SQL Query Explanation (`sql/points_expiry.sql`)

The query uses **Common Table Expressions (`WITH`)**, **date functions**, and **aggregate functions** across the `member` and `points_ledger` tables:

1. **`expiry_entries` CTE**: Filters `points_ledger` to `entry_type = 'expire'`, converts negative ledger amounts to positive expired quantities via `ABS(points)`, and extracts `DATE(created_at)`.
2. **`member_expiry_stats` CTE**: Uses `LEFT JOIN` from `member` to `expiry_entries` so members with zero expiry history are preserved with `0` totals (`COALESCE`) and `NULL` expiry dates (`MIN` / `MAX` / `AVG`).
3. **`scheduled_expiry_lots` CTE**: Counts `earn` entries whose `DATE(expires_at) >= CURRENT_DATE` and identifies the earliest upcoming expiry date (`MIN(DATE(expires_at))`).
4. **Final `SELECT`**: Joins `member_expiry_stats` and `scheduled_expiry_lots` ordered by `member_id`.

## TDD Alignment: Historical Expiry vs. Redeemable Balance

- Per TDD `F-07` and `R-03`, `expire` entries are negative ledger movements created after `expires_at` passes.
- `expired_points` represents **historical breakage** (`SUM(ABS(points))` for `entry_type = 'expire'`) and must **not** be confused with a member's current redeemable points balance (`SUM(points)` across valid ledger entries).
- `earn`, `redeem`, and `reverse` entries are excluded from `expired_points` and `expiry_transaction_count`.
