# Points Redemption Report (P3)

## Overview

The Points Redemption Report provides historical redemption analytics
for loyalty programme members.

It is a read-only reporting feature and does not modify member balances
or points ledger records.

## API Endpoint

- Method: GET
- URL: `/api/v1/reports/redemptions`

## Response Structure

The API returns:

- `report`: Report identifier (`points_redemption`)
- `count`: Number of members returned
- `data`: Redemption analytics for each member

Each member record contains:

| Field | Description |
|---|---|
| member_id | Unique member identifier |
| tier | Member loyalty tier |
| total_redeemed_points | Total historically redeemed points |
| redemption_transaction_count | Number of redemption transactions |
| redemption_inr_value | INR value of redeemed points |

## Business Rules

1. Include all members, even those without redemption transactions.
2. Members without redemption transactions receive zero values.
3. Only `redeem` ledger entries contribute to redemption totals.
4. Earn, expire, and reverse entries are excluded.
5. Negative redemption point values are converted to positive values
   using ABS().
6. Redemption transaction count includes only redemption entries.
7. Point-to-INR conversion rate: **1 point = ₹0.25**.
8. INR value is calculated as `total_redeemed_points * 0.25`.

## SQL Implementation

The report uses `sql/points_activity.sql`.

- LEFT JOIN retains all members.
- CASE includes only redeem entries.
- ABS() calculates positive redeemed points.
- COALESCE() returns zero for members without redemptions.
- GROUP BY aggregates results per member.
- ORDER BY sorts results by member ID.

## Python Service

The report is implemented in
`reporting/services/redemption_report.py`.

It reuses the shared `execute_report()` function and returns
redemption-related fields.

## Automated Tests

The test file is `tests/test_redemption_report.py`.

Tests cover:

- Successful API response.
- Correct redeemed points.
- Redemption transaction count.
- Members without redemption activity.
- INR conversion.
- Exclusion of earn and expire entries.
- Exclusion of reverse entries.
- Response structure and numeric data types.

Tests use an in-memory SQLite database and do not modify
production MySQL records.

## Read-only Access

The application uses a MySQL reporting account with SELECT-only
permissions on the loyalty database.
