
# P2 – Points Earning Report

## Contributor
- Name: Bhuvaneshwari V
- Pod: 9
- Sprint: 2
- Feature branch: Pod9_Report_P2

## Objective

Generate a read-only report that calculates the total historical
points earned and the number of earning transactions for each member.

## Functional Requirements

- Display all registered members.
- Calculate total earned points per member.
- Count earning transactions.
- Exclude redemption, expiry and reversal entries from gross earnings.
- Display zero for members without earning transactions.
- Return the report through a REST API.

## API Endpoint

GET /api/v1/reports/earnings

Success status: 200 OK

## SQL Concepts

- LEFT JOIN: Includes members without ledger transactions.
- SUM: Calculates total earned points.
- CASE WHEN: Filters earning transactions.
- COUNT: Counts earning transactions.
- COALESCE: Handles missing values.
- GROUP BY: Groups results by member.
- ORDER BY: Provides consistent ordering.

## Implementation Files

- sql/points_activity.sql
- reporting/services/earn_report.py
- reporting/api/reports.py
- tests/test_earn_report.py

## Automated Testing

- Successful API response.
- Correct total earned points.
- Correct earning transaction count.
- Members with zero earnings.
- JSON response structure.

## Database Security

The reporting application uses a dedicated MySQL account
with SELECT-only permission. No existing capstone data
is inserted, updated or deleted by the reporting application.

## Team Collaboration

- Reused the application foundation implemented by P1.
- Extended the existing reporting Blueprint.
- Reused the shared SQL execution service.
- Preserved the existing Member Activity Report.
- Developed on a separate P2 feature branch.
- Prepared the shared SQL file for integration with P3.

## Business Value

The earning report helps businesses understand customer
engagement and historical loyalty point accumulation.

Total earned points represent gross historical earnings,
not the currently available points balance.

## Verification Commands

python -m pytest tests/test_earn_report.py -v

python -m pytest tests -v
