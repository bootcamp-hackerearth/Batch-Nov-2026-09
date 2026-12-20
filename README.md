# Loyalty Analytics and Reporting

This repository contains the P1 contribution for Module 13:
**Application Foundation and Member Activity Report**.

The reporting application reads existing loyalty data and does not modify
member balances, points, coupons, redemptions or campaigns.

## Requirements

- Python 3
- Flask
- Flask-SQLAlchemy
- Flask-CORS
- PyMySQL
- Python-dotenv
- Pytest
- MySQL 8.4 for production reporting

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Environment Configuration

Create a local `.env` file from `.env.example`:

```text
SECRET_KEY=replace-with-a-random-secret
REPORT_DATABASE_URL=mysql+pymysql://report_user:password@localhost:3306/loyalty_db
```

Use credentials for a reporting account with SELECT permissions only.
Do not commit `.env`. Database credentials are placeholders and must not be
invented or committed.

## Start the Application

```powershell
python run.py
```

The application runs on `http://127.0.0.1:5002`.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health |
| GET | `/health/db` | Database connectivity health |
| GET | `/api/v1/reports/members` | Member activity report |

Example Member Activity response:

```json
{
  "report": "member_activity",
  "count": 3,
  "data": [
    {
      "member_id": "M001",
      "tier": "Silver",
      "transaction_count": 3
    }
  ]
}
```

The report includes members without ledger transactions. Such members have a
transaction count of `0`.

## Member Activity SQL

The report joins `member` to `points_ledger` using `member_id`.

- `LEFT JOIN` keeps every member, including members with no ledger row.
- `COUNT(p.entry_id)` counts non-null matching entry IDs.
- `GROUP BY` combines all ledger rows for the same member.
- `ORDER BY m.member_id` returns members in member ID order.
- `COUNT(p.entry_id)` returns `0` when no matching ledger row exists.
- `COUNT(*)` is not used because it would count the unmatched member row.

SQL files are loaded only through `execute_report()` in the reusable query
service. API callers cannot provide SQL filenames or SQL statements.

## Project Structure

```text
reporting/
  api/
  services/
sql/
tests/
docs/
postman/
```

## Run Tests

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```

Tests use a separate SQLite in-memory database and never insert synthetic
records into the production MySQL database.


## Points Redemption Report (P3)

The Points Redemption Report provides historical redemption analytics
for all loyalty programme members.

### API Endpoint

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/reports/redemptions` | Points redemption report |

### Report Fields

- `member_id`: Unique member identifier
- `tier`: Member loyalty tier
- `total_redeemed_points`: Total historically redeemed points
- `redemption_transaction_count`: Number of redemption transactions
- `redemption_inr_value`: INR value of redeemed points

### Business Rules

- All members are included, even those without redemptions.
- Members without redemptions receive zero values.
- Only `redeem` ledger entries are included.
- Earn, expire, and reverse entries are excluded.
- Negative redemption points are converted to positive values.
- Conversion rate: **1 point = ₹0.25**.

### Implementation

- SQL: `sql/points_activity.sql`
- Service: `reporting/services/redemption_report.py`
- Tests: `tests/test_redemption_report.py`
- Documentation: `docs/points_redemption.md`

### Run Tests

```bash
python -m pytest -v
```
