# Membership Tier Report (P4)

## Overview

The Membership Tier Report provides read-only analytics on **Silver, Gold, and Platinum** member distribution, percentage shares, and historical earned/redeemed engagement statistics without modifying member tiers, balances, or ledger entries.

## Endpoint

- **Method**: `GET`
- **Path**: `/api/v1/reports/tiers`

### Sample Response (`200 OK`)

```json
{
  "report": "membership_tiers",
  "count": 3,
  "summary": {
    "total_members": 3,
    "tiers_present": 3,
    "distribution": {
      "Silver": 1,
      "Gold": 1,
      "Platinum": 1
    }
  },
  "data": [
    {
      "tier": "Silver",
      "member_count": 1,
      "distribution_pct": 33.33,
      "avg_earned_points": 700.0,
      "avg_transactions_per_member": 3.0,
      "total_earned_points": 700,
      "total_redeemed_points": 200,
      "members_above_avg_earners": 1
    }
  ]
}
```

## SQL Query Explanation (`sql/membership_tier.sql`)

The query uses **`WITH` CTEs**, **`LEFT JOIN`**, **`GROUP BY`**, **`HAVING`**, **`COUNT`**, **`SUM`**, **`AVG`**, **`CASE`**, **`COALESCE`**, **`NULLIF`**, and **subqueries**:

1. **`tiers` CTE**: Generates the canonical `Silver`, `Gold`, and `Platinum` rows so all three tiers always appear even when a tier has zero members or the database is empty.
2. **`member_metrics` CTE**: Aggregates `points_ledger` per `member_id` first (`LEFT JOIN` from `member`), preventing members with multiple ledger transactions from being counted multiple times and keeping members without transactions (`0` earned/redeemed).
3. **Tier Aggregation (`GROUP BY t.tier, t.sort_order`, `HAVING t.tier IN ('Silver', 'Gold', 'Platinum')`)**: Computes `member_count`, `SUM`, and `AVG` per tier.
4. **Scalar Subquery & Divide-by-Zero Guard**: Computes `distribution_pct` using `NULLIF((SELECT COUNT(*) FROM member), 0)` and `COALESCE(..., 0.0)` so an empty database returns `0.0` cleanly.
5. **Correlated Subquery (`members_above_avg_earners`)**: Counts members in each tier whose earned points exceed the overall average earned points across all members.
