# Loyalty Management API – Sprint 2

## 1. Project Overview

The Loyalty Management API is a Flask-based backend application that manages customer membership, loyalty points, coupon validation and redemption, points expiry, and campaign liability monitoring.

The application provides REST APIs for:

- Member registration and retrieval
- Viewing member loyalty ledger entries
- Earning and redeeming loyalty points
- Checking member points balance and tier
- Coupon validation and redemption
- Campaign liability and budget monitoring
- Running the points expiry process

## 2. Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- SQLAlchemy ORM
- MySQL
- PyMySQL
- Flask-Migrate
- Alembic
- Flask-CORS
- python-dotenv
- pytest
- Postman

## 3. Project Structure

```text
Project_Sprint2/
│
├── loyalty/
│   ├── api/
│   │   ├── campaign_routes.py
│   │   ├── coupon_routes.py
│   │   ├── expiry_routes.py
│   │   ├── loyalty_routes.py
│   │   └── member_routes.py
│   │
│   ├── domain/
│   │   ├── balance.py
│   │   ├── coupon.py
│   │   ├── expiry.py
│   │   └── tiers.py
│   │
│   ├── models/
│   │   ├── campaign.py
│   │   ├── coupon.py
│   │   ├── coupon_redemption.py
│   │   ├── member.py
│   │   ├── points_ledger.py
│   │   └── __init__.py
│   │
│   ├── scripts/
│   │   ├── __init__.py
│   │   └── seed.py
│   │
│   ├── tests/
│   │   ├── apitests/
│   │   ├── concurrency/
│   │   ├── unit/
│   │   ├── conftest.py
│   │   └── __init__.py
│   │
│   ├── extensions.py
│   └── __init__.py
│
├── migrations/
│   └── versions/
│
├── sql/
│   ├── reports.sql
│   └── table_defs.sql
│
├── run.py
├── config.py
├── extensions.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```

## 4. Database Schema

The application uses MySQL with five tables.

| Table | Purpose |
|---|---|
| `member` | Stores member identifiers, hashed contact information, tier and registration timestamp |
| `points_ledger` | Records points earned, redeemed, expired and reversed |
| `coupon` | Stores coupon rules, validity, usage limits and campaign association |
| `coupon_redemption` | Records coupon usage by members against transactions |
| `campaign` | Stores campaign budgets, dates and alert thresholds |

Database relationships are enforced through foreign keys. Primary keys, unique constraints and check constraints help maintain data integrity.

## 5. Configuration

Database connection details and the Flask secret key are stored in environment variables rather than hardcoded in application files.

Example `.env.example`:

```env
SECRET_KEY=replace-with-a-secure-secret
DATABASE_URL=mysql+pymysql://username:password@localhost/loyalty_db
TESTING_DB_URL=mysql+pymysql://username:password@localhost/loyalty_test
CORS_ORIGIN=http://localhost:3000
```

The actual `.env` file contains local credentials and must not be committed to version control.

## 6. Installation and Setup

### Prerequisites

- Python 3.11 or compatible version
- MySQL Server
- Git
- Postman

### Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root and configure:

- Flask secret key
- Development database URL
- Testing database URL
- Allowed client origin for CORS

### Initialize the database

Create the MySQL development database and execute the SQL scripts under the `sql` directory to create the required tables.

The application uses SQLAlchemy models to map the existing database schema.

## 7. Database Seeding

The project includes a seed script at `loyalty/scripts/seed.py` to insert sample records into the development database.

Run the script from the project root:

```powershell
python -m loyalty.scripts.seed
```

The seed script populates sample data across the member, campaign, points ledger, coupon and coupon redemption tables.

It checks for existing records to avoid inserting duplicate sample data when executed again. Existing seeded records can also be updated by the script where applicable.

**Note:** The seed script is intended for the development database, not the testing database. It should not be used to populate the testing database.

## 8. Running the Application

From the project root:

```powershell
python run.py
```

The API is available at:

```text
http://127.0.0.1:5000
```

## 9. API Endpoints

### Member Registration

**POST** `/api/v1/members`

Registers a new loyalty member.

Request:

```json
{
  "mobile": "9876543210",
  "email": "member@example.com"
}
```

Successful response – `201 Created`:

```json
{
  "member_id": "generated-member-uuid",
  "tier": "Silver",
  "message": "Member registered successfully"
}
```

Possible errors:

- `422` – Invalid request body or contact details
- `409` – Member already registered

Mobile and email values are hashed before storage.

### Get Member

**GET** `/api/v1/members/{member_id}`

Retrieves member details by member ID.

Successful response – `200 OK`:

```json
{
  "member_id": "member-uuid",
  "tier": "Silver",
  "created_at": "2026-12-19T10:30:00"
}
```

Possible error:

- `404` – Member not found

Contact hashes are not exposed in the API response.

### View Member Ledger

**GET** `/api/v1/members/{member_id}/ledger`

Retrieves all loyalty ledger entries belonging to a specific member.

Example response – `200 OK`:

```json
{
  "member_id": "member-uuid",
  "ledger_entries": [
    {
      "entry_id": "ledger-entry-uuid",
      "entry_type": "earn",
      "points": 500,
      "source_ref": "TXN001",
      "campaign_id": null,
      "created_at": "2026-12-19T10:30:00",
      "expires_at": "2027-12-19"
    }
  ]
}
```

Ledger entries include transaction type, points, source reference, campaign association and expiry date.

Possible error:

- `404` – Member not found

### Earn Points

**POST** `/api/v1/loyalty/earn`

Records points earned from a transaction.

Request:

```json
{
  "member_id": "member-uuid",
  "source_ref": "TXN001",
  "net_amount_inr": 1250
}
```

Example successful response – `201 Created`:

```json
{
  "points_earned": 12,
  "balance": 12
}
```

Business rules:

- Points are earned based on eligible transaction amount.
- Duplicate earning requests for the same member and source reference are idempotent.
- Earned points are recorded in the points ledger.
- Points have an expiry date based on the configured expiry period.
- Member tier is updated according to the applicable loyalty thresholds.

Possible errors:

- `404` – Unknown member
- `422` – Invalid or negative transaction amount

### Redeem Points

**POST** `/api/v1/loyalty/redeem`

Redeems loyalty points against a transaction.

Request:

```json
{
  "member_id": "member-uuid",
  "source_ref": "TXN002",
  "points": 200
}
```

Example successful response – `201 Created`:

```json
{
  "points_redeemed": 200,
  "inr_value": 50.00,
  "balance": 300
}
```

Business rules:

- Redemption must meet the configured minimum.
- Redemption must be in multiples of 50 points.
- The member must have sufficient available balance.
- Points are deducted using ledger entries.
- Concurrent redemption requests must not overspend the member's balance.

Possible errors:

- `422` – Redemption below minimum or invalid point multiple
- `409` – Insufficient balance or conflicting redemption

### Get Member Balance

**GET** `/api/v1/loyalty/members/{member_id}/balance`

Retrieves the member's available points balance, tier and balance-related information.

Possible error:

- `404` – Unknown member

The balance is calculated from ledger transactions, taking expiry and redemption into account.

### Validate Coupon

**POST** `/api/v1/coupons/validate`

Validates a coupon against a basket and member.

Request:

```json
{
  "code": "SAVE10",
  "member_id": "member-uuid",
  "basket_total_inr": 1000,
  "items": [
    {
      "sku_id": "SKU001",
      "qty": 2,
      "unit_price": 500
    }
  ],
  "other_coupons": []
}
```

Example response:

```json
{
  "valid": true,
  "discount_inr": 100,
  "reason": "valid"
}
```

Business rules include:

- Coupon validity dates
- Coupon type and discount limits
- Minimum basket requirements
- Total usage limits
- Per-member usage limits
- Coupon stacking rules

Possible errors:

- `422` – Invalid request body
- `200` with `valid: false` – Coupon fails a business validation rule

### Redeem Coupon

**POST** `/api/v1/coupons/redeem`

Records a coupon redemption for a member and transaction.

Request:

```json
{
  "code": "SAVE10",
  "member_id": "member-uuid",
  "txn_id": "TXN003",
  "discount_inr": 100
}
```

Example successful response – `201 Created`:

```json
{
  "redemption_id": "redemption-uuid"
}
```

Possible errors:

- `409` – Coupon already used on the transaction
- `409` – Coupon usage limit reached
- Other validation errors as defined by the implementation

### Get Campaign Details

**GET** `/api/v1/campaigns/{campaign_id}`

Retrieves campaign details, including its budget, dates and configured alert threshold.

Possible error:

- `404` – Campaign not found

### Campaign Liability

**GET** `/api/v1/campaigns/{campaign_id}/liability`

Retrieves campaign loyalty liability and budget utilization.

The response includes:

- Campaign budget
- Outstanding points liability
- Remaining fixed-value coupon liability
- Total campaign liability
- Percentage of budget used
- Alert status

Points liability is calculated from outstanding, unexpired campaign points. Coupon liability is calculated from remaining usage capacity for applicable fixed-value coupons.

An alert is raised when campaign liability reaches the threshold configured for that campaign.

Possible error:

- `404` – Unknown campaign

### Run Points Expiry

**POST** `/api/v1/loyalty/expiry/run`

Runs the points expiry process.

The expiry process:

- Identifies earned points that have passed their expiry date.
- Accounts for previous redemptions and reversals.
- Processes remaining points using FIFO allocation.
- Records expired points as negative ledger entries.
- Avoids creating duplicate expiry entries when the job is run again.

Example successful response:

```json
{
  "message": "Expiry job completed successfully",
  "total_points_expired": 500,
  "expired_points_by_member": {
    "member-uuid": 500
  }
}
```

If there are no points to expire:

```json
{
  "message": "No points expired"
}
```

## 10. Business Rules and Configuration

The application uses configuration values for:

- Points earned per transaction amount
- Monetary value of a loyalty point
- Minimum redemption points
- Points expiry period
- Gold and Platinum tier thresholds
- Campaign budget alert threshold

Coupon and loyalty business rules are implemented in the API and domain layers.

## 11. Testing

The project uses pytest for automated testing.

Run the complete test suite:

```powershell
python -m pytest -v loyalty/tests
```

Acceptance scenarios include:

| Test | Scenario |
|---|---|
| T-01 | Earn points |
| T-02 | Redeem points |
| T-03 | Concurrent redemption |
| T-04 | Coupon reuse |
| T-05 | Coupon stacking |
| T-06 | Points expiry |
| T-07 | Campaign alert threshold |

T-01 through T-07 are covered by automated pytest tests. API requests can also be tested manually using Postman.

The tests use a dedicated testing database configured through `TESTING_DB_URL`.

The test configuration includes a database safety check to ensure that automated tests do not run against the development database.

## 12. Database Migrations

Flask-Migrate and Alembic are used to track schema changes.

Generate a migration:

```powershell
python -m flask --app run.py db migrate -m "Describe schema change"
```

Apply pending migrations:

```powershell
python -m flask --app run.py db upgrade
```

Check current migration revision:

```powershell
python -m flask --app run.py db current
```

The initial migration establishes the baseline for the existing development schema. The development database is stamped at the initial revision to prevent the initial migration from recreating existing tables.

## 13. CORS

Flask-CORS is configured to allow requests to `/api/*` from the client origin specified by the `CORS_ORIGIN` environment variable.

The allowed origin should be configured to match the frontend application.

## 14. Error Responses

The application uses HTTP status codes to indicate success or failure.

| Status | Meaning |
|---|---|
| `200` | Request successful |
| `201` | Resource created |
| `400` | Bad request |
| `404` | Resource not found |
| `405` | HTTP method not allowed |
| `409` | Conflict or business rule violation |
| `422` | Validation error |
| `500` | Internal server error |

Errors are returned as JSON responses.

## 15. Postman

Postman can be used to test the Loyalty Management API endpoints.

Set the base URL to:

```text
http://127.0.0.1:5000
```

Use Postman to:

- Send GET and POST requests to the API endpoints.
- Verify response status codes and JSON response bodies.
- Test valid and invalid request payloads.
- Verify loyalty points earning, redemption and balance calculations.
- Test coupon validation and redemption rules.
- Run the points expiry process.
- Check campaign liability and alert status.

The Postman collection can be used to organize API requests and support repeatable manual testing.

## 16. Security Notes

- Database credentials and Flask secret key are stored in `.env`.
- The `.env` file must not be committed to Git.
- Contact information is hashed before database storage.
- Member API responses do not expose contact hashes.
- CORS is restricted to the configured client origin.
- Production deployment should use secure secret management and HTTPS.