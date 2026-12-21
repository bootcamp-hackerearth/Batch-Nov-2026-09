# P5 – Points Expiry Report

## API Endpoint
GET /api/v1/reports/expiry

## Overview
Provides a read-only report of expired points and
points approaching expiry for each loyalty member.

## Metrics
- Total expired points
- Remaining points approaching expiry
- Points expiring within the next 30 days
- Earliest upcoming expiry date

## Calculation Limitation
The current ledger schema does not establish a direct
relationship between redemption/reversal entries and
their original earning entries.

The implementation provisionally assumes FIFO allocation,
applying net deductions to the oldest earning entries first.

Reversal sign handling is also provisional and must be
verified against the actual business rules.

Therefore, remaining points by expiry date are estimates,
not confirmed earning-lot balances.

The report does not modify the points ledger or member balances.

## NULL Expiry Dates
Earning entries with NULL expiry dates are not included
in upcoming expiry totals.

## Testing
Automated tests should cover expired points, upcoming
expiry dates, the 30-day boundary, NULL expiry dates,
redemptions, reversals and members without expiry records.