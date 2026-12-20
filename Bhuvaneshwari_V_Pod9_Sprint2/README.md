# RET-CP-03 – Loyalty Programme & Coupon Redemption

## Sprint 2 – Flask REST API and MySQL

### Project Information

- Training Programme: UST ELEVATE Python Full-Stack
- Developer: Bhuvaneshwari V
- Pod: 9
- Sprint: 2
- Project ID: RET-CP-03
- Git Branch: Bhuvaneshwari_V_Pod9_Sprint2

## 1. Project Overview

The Loyalty Programme and Coupon Redemption system
is a REST API application designed to manage customer
loyalty points, membership tiers, coupons, points expiry,
transaction history and campaign liability.

Sprint 2 is developed as an independent Flask application
without modifying or depending on the Sprint 1 CLI application.

## 2. Objectives

- Reward customers with loyalty points.
- Track available points and transaction history.
- Enable secure points redemption.
- Prevent duplicate earning transactions.
- Prevent negative points balances.
- Validate coupon eligibility and stacking rules.
- Prevent invalid coupon redemption.
- Monitor points expiry and campaign liability.
- Provide structured REST API responses.
- Support automated functional and performance testing.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | REST API development |
| MySQL 8.4 | Relational database |
| SQLAlchemy | Object Relational Mapping |
| Flask-SQLAlchemy | Flask database integration |
| Flask-Migrate | Database migrations |
| Alembic | Schema version management |
| PyMySQL | MySQL database driver |
| Flask-CORS | Cross-origin request configuration |
| python-dotenv | Environment configuration |
| Pytest | Automated testing |
| Postman | Manual API testing |
| Grafana k6 | Performance testing |
| Waitress | WSGI application server |
| Git and GitHub | Version control |

## 4. Application Functionalities

1. Member registration
2. View member details
3. Earn loyalty points
4. Check points balance
5. Redeem loyalty points
6. View membership tier
7. Coupon management (CRUD)
8. Coupon validation
9. Coupon stacking validation
10. Coupon redemption
11. Points expiry processing
12. Campaign liability monitoring
13. View points transaction ledger

Coupon management and stacking are grouped business capabilities.
Some capabilities share the same API endpoint.

## 5. Application Architecture

The application follows a modular architecture using:

- Flask application factory.
- Flask Blueprints.
- Environment-based configuration.
- SQLAlchemy ORM models.
- Separate business logic modules.
- Centralised JSON error handling.
- Automated testing.
- Database migrations.

Request flow:

Client (Postman)
    |
    v
Flask Blueprint
    |
    v
Input Validation
    |
    v
Business Logic
    |
    v
SQLAlchemy ORM
    |
    v
MySQL Database
    |
    v
JSON Response

## 6. Database Design

The database contains five main business tables.

| Table | Purpose |
|---|---|
| member | Stores customer membership information |
| points_ledger | Records loyalty points transactions |
| coupon | Stores coupon rules and validity |
| coupon_redemption | Records actual coupon usage |
| campaign | Stores campaign information |

### Database Relationships

- One member can have multiple points ledger entries.
- One member can have multiple coupon redemptions.
- One coupon can have multiple redemption records.
- Campaigns can be associated with coupons and points ledger entries.

Primary keys, foreign keys and database constraints
maintain data integrity.

## 7. Installation and Setup

Open PowerShell inside the Sprint 2 project directory.

Create a virtual environment if one does not exist:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Configure a local MySQL database and an authorised
database user.

Create a local .env file using the project's environment
configuration example.

Configure the database connection, secret key,
allowed client origin and separate test database.

Never commit the actual .env file or database credentials.

Apply database migrations:

```powershell
python -m flask --app run:app db upgrade
```

Start the Flask development server:

```powershell
python run.py
```

Base URL:

http://127.0.0.1:5000

## 8. REST API Documentation

### Health Checks

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Application health |
| GET | /health/db | Database connectivity |

### Member Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/loyalty/members | Register a member |
| GET | /api/v1/loyalty/members/{member_id} | View member details |

### Points Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/loyalty/earn | Earn points |
| POST | /api/v1/loyalty/redeem | Redeem points |
| GET | /api/v1/loyalty/members/{member_id}/balance | Check balance |
| GET | /api/v1/loyalty/members/{member_id}/tier | View membership tier |
| GET | /api/v1/loyalty/members/{member_id}/ledger | View transactions |

### Coupon Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/coupons | Create coupon |
| GET | /api/v1/coupons | List coupons |
| GET | /api/v1/coupons/{code} | Retrieve coupon |
| PUT | /api/v1/coupons/{code} | Update coupon |
| DELETE | /api/v1/coupons/{code} | Delete coupon |
| POST | /api/v1/coupons/validate | Validate coupon |
| POST | /api/v1/coupons/redeem | Redeem coupon |

### Campaign Management

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/campaigns/{campaign_id}/liability | View campaign liability |

### API Conventions

- API version: v1.
- Request and response format: JSON.
- UUID-based member identifiers.
- Field-level input validation.
- Consistent JSON error responses.
- Appropriate HTTP methods and status codes.
- Environment-based CORS configuration.

## 9. Example API Requests

### Earn Points

POST /api/v1/loyalty/earn

```json
{
    "member_id": "YOUR_MEMBER_UUID",
    "net_amount_inr": 50000,
    "source_ref": "DEMO-EARN-001"
}
```

Use an existing member UUID and a unique transaction reference.

### Coupon Validation

POST /api/v1/coupons/validate

```json
{
    "code": "LOADTEST10",
    "member_id": "YOUR_MEMBER_UUID",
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

The coupon must exist, be active and satisfy its
eligibility and redemption-limit rules.

## 10. HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource or transaction created |
| 400 | Malformed or invalid request |
| 404 | Resource not found |
| 405 | HTTP method not allowed |
| 409 | Business conflict |
| 422 | Business rule or payload validation failure |
| 500 | Internal server error |
| 503 | Service temporarily unavailable |

The status returned depends on the endpoint and
the applicable API contract.

## 11. Points Management Business Rules

- Points are earned according to eligible purchase amounts.
- Duplicate earnings are prevented using member ID
  and source reference.
- Points redemption follows FIFO allocation.
- Redemption must satisfy the minimum redemption requirement.
- Redemption must be in multiples of 50 points.
- Available points must be sufficient for redemption.
- Database transactions protect ledger consistency.
- Row-level locking helps prevent concurrent overspending.
- Expired points cannot be redeemed.

## 12. Membership Tiers

The application supports:

- Silver
- Gold
- Platinum

Membership tiers are evaluated according to
the configured business thresholds.

## 13. Coupon Business Rules

Supported coupon types:

- Percentage discount.
- Fixed amount discount.
- Buy X Get Y.

Coupon validation considers:

- Coupon existence.
- Member existence.
- Validity dates.
- Minimum basket amount.
- Customer usage limits.
- Overall usage limits.
- Stacking restrictions.
- Eligible basket items.

Validation checks eligibility.
Redemption records actual coupon usage.

## 14. Points Expiry

The expiry job identifies expired points and
updates the transaction ledger according to
the implemented expiry rules.

Execute the expiry job:

```powershell
python -m flask --app run:app run-expiry
```

## 15. Database Transactions

The application uses database transactions to
maintain points and coupon consistency.

SQL transaction demonstrations include:

- COMMIT
- ROLLBACK
- SAVEPOINT
- Constraint violation handling
- Row-level locking

## 16. SQL Practice and Reporting

The SQL scripts cover:

- DDL and DML
- Primary and foreign keys
- Database constraints
- Aggregate functions
- GROUP BY and HAVING
- INNER JOIN and LEFT JOIN
- Subqueries
- Correlated subqueries
- Common Table Expressions
- Transaction management
- Index and query plan inspection

## 17. Automated Testing

Unit tests verify individual business logic functions.

Integration tests verify REST APIs and database operations.

Use a dedicated test database.

Do not execute destructive test fixtures against
the development database.

Run unit tests:

```powershell
python -m pytest loyalty/tests/unit -v
```

Run integration tests:

```powershell
python -m pytest loyalty/tests/integration -v
```

Run all automated Python tests:

```powershell
python -m pytest loyalty/tests -v
```

## 18. Official Acceptance Tests

| Test ID | Scenario |
|---|---|
| T-01 | Earn points |
| T-02 | Redeem points |
| T-03 | Concurrent redemption |
| T-04 | Coupon reuse |
| T-05 | Coupon stacking |
| T-06 | Points expiry |
| T-07 | Campaign alert threshold |
| T-08 | Coupon validation performance |

Final acceptance status must be determined
using actual test execution results.

## 19. Performance Testing

Performance testing is implemented using Grafana k6.

Smoke test command:

```powershell
k6 run -e SMOKE=1 loyalty/tests/load/coupon_validation.js
```

Full performance test command:

```powershell
k6 run loyalty/tests/load/coupon_validation.js
```

### Verified Smoke Test Results

| Metric | Result |
|---|---|
| HTTP requests | 51 |
| Successful checks | 102 out of 102 |
| HTTP request failures | 0% |
| Dropped iterations | 0 |
| p95 response time | 14.31 ms |
| Result | Passed |

### Known Performance Limitation

The full T-08 performance target has not yet been
achieved in the tested local Windows environment.

Connection-limit exhaustion and degraded response times
were observed during sustained load testing.

Further investigation and optimisation are required.

The unsuccessful attempts are retained as testing
and troubleshooting evidence.

## 20. Database Migration Commands

Check migration status:

```powershell
python -m flask --app run:app db current
```

View migration history:

```powershell
python -m flask --app run:app db history
```

Apply pending migrations:

```powershell
python -m flask --app run:app db upgrade
```

Migration downgrade and upgrade must be tested using
a separate disposable database to avoid data loss.

## 21. Security and Data Integrity

- Environment variables for sensitive configuration.
- Restricted CORS configuration.
- Input validation.
- JSON error handling.
- Database constraints.
- Transaction management.
- ORM-based database access.
- Duplicate transaction prevention.
- Concurrency protection.

These controls do not replace production authentication,
authorisation and deployment security requirements.

## 22. Version Control

GitHub Repository:

https://github.com/bootcamp-hackerearth/Batch-Nov-2026-09

Individual Sprint 2 branch:

Bhuvaneshwari_V_Pod9_Sprint2

Sprint 2 is maintained independently of Sprint 1.

Team collaboration activities are maintained separately
from the individual implementation.

## 23. Individual Presentation Responsibility

Points Management:

- Earn Points.
- Check Balance.
- Redeem Points.
- FIFO algorithm.
- Idempotency.
- Database transactions.
- Concurrent redemption.
- Acceptance tests T-01, T-02 and T-03.

## 24. Conclusion

The project demonstrates the transition from a Python
CLI application to a modular Flask REST API backed by MySQL.

It demonstrates business logic, REST API development,
ORM relationships, migrations, database transactions,
input validation and automated testing.

Final verification and performance optimisation
remain part of the project completion process.