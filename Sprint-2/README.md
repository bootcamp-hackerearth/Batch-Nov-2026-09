# Loyalty Management System

## Project Overview

The Loyalty Management System is a Flask-based REST API application that manages customer membership, loyalty points, coupon validation and redemption, and campaign liability.

The application uses Python, Flask, MySQL and SQLAlchemy to manage loyalty-related operations.

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- MySQL
- PyMySQL
- SQLAlchemy
- Python Dotenv
- Pytest
- Postman

## Project Structure

```text
Sprint-2/
│
├── loyalty/
│   ├── api/
│   │   ├── campaigns.py
│   │   ├── coupons.py
│   │   ├── earn.py
│   │   ├── ledger.py
│   │   ├── member.py
│   │   ├── redeem.py
│   │   └── reverse.py
│   │
│   ├── domain/
│   ├── jobs/
│   └── models/
│
├── migrations/
│   └── versions/
│
├── scripts/
├── tests/
│
├── .env.example
├── .gitignore
├── app.py
├── config.py
├── extensions.py
├── requirements.txt
└── README.md
```

## Prerequisites

Make sure the following are installed:

- Python 3.13
- MySQL Server
- MySQL Workbench (optional)
- Git
- Postman (for API testing)

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Sprint-2
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

```env
SECRET_KEY=your-secret-key

DATABASE_URL=mysql+pymysql://root:your-password@localhost:3306/loyalty_db

TEST_DATABASE_URL=mysql+pymysql://root:your-password@localhost:3306/loyalty_test_db
```

Replace the example password with your local MySQL password.

Do not commit the actual `.env` file to the repository.

### 5. Create the MySQL Database

Create the application database in MySQL:

```sql
CREATE DATABASE loyalty_db;
```

If a separate test database is required, create it as well:

```sql
CREATE DATABASE loyalty_test_db;
```

### 6. Apply Database Migrations

Run the following command from the project root:

```bash
flask --app app db upgrade
```

This applies the available database migrations.

### 7. Start the Application

Run:

```bash
python app.py
```

The application will be available at:

```text
http://127.0.0.1:5000
```

To check whether the application is running, open:

```text
GET /
```

Expected response:

```json
{
    "message": "Loyalty application is running"
}
```

## API Documentation

Base URL:

```text
http://127.0.0.1:5000
```

All POST requests use JSON request bodies and should include:

```text
Content-Type: application/json
```

### 1. Member Management

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/members` | Register a new member |
| GET | `/api/v1/members/{member_id}` | Retrieve member details |
| GET | `/api/v1/loyalty/members/{member_id}/balance` | Retrieve points balance and tier |
| GET | `/api/v1/loyalty/members/{member_id}/earned` | Retrieve total net points earned |

**Member Registration**

```http
POST /api/v1/members
```

Request:

```json
{
    "mobile": "9876543210",
    "email": "member@example.com"
}
```

Response:

```json
{
    "message": "Member registered successfully",
    "member_id": "generated-member-id",
    "tier": "Silver"
}
```

The email field is optional.

**Retrieve Member Details**

```http
GET /api/v1/members/{member_id}
```

**Retrieve Points Balance**

```http
GET /api/v1/loyalty/members/{member_id}/balance
```

Response:

```json
{
    "balance": 3180,
    "tier": "Silver",
    "expiring_30d": 0
}
```

**Retrieve Earned Points**

```http
GET /api/v1/loyalty/members/{member_id}/earned
```

Response:

```json
{
    "member_id": "member-id",
    "total_points_earned": 3730
}
```

### 2. Earn Points

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/loyalty/earn` | Earn loyalty points from a transaction |

Request:

```json
{
    "member_id": "member-id",
    "source_ref": "TXN1001",
    "net_amount_inr": 1000
}
```

Response:

```json
{
    "points_earned": 10,
    "balance": 3190
}
```

Points are calculated based on the transaction's net amount.

Duplicate earning transactions are prevented using the member and transaction reference.

### 3. Redeem Points

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/loyalty/redeem` | Redeem loyalty points |

Request:

```json
{
    "member_id": "member-id",
    "points": 200,
    "source_ref": "REDEEM1001"
}
```

Response:

```json
{
    "inr_value": 50.0,
    "balance": 2990
}
```

Redemption follows FIFO allocation, using the oldest available earning entries first.

### 4. Points Ledger

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/loyalty/members/{member_id}/ledger` | Retrieve member points transactions |

The ledger response includes transaction details such as entry ID, transaction type, points, source reference, campaign ID and timestamps.

### 5. Coupon Management

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/coupons/validate` | Validate a coupon and calculate the discount |
| POST | `/api/v1/coupons/redeem` | Record coupon redemption |

**Validate Coupon**

```http
POST /api/v1/coupons/validate
```

Request:

```json
{
    "code": "SAVE10",
    "member_id": "member-id",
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

Response:

```json
{
    "valid": true,
    "discount_inr": 100.0,
    "reason": "Coupon applied successfully"
}
```

Supported coupon types include percentage discounts, fixed discounts and Buy X Get Y discounts.

**Redeem Coupon**

```http
POST /api/v1/coupons/redeem
```

Request:

```json
{
    "code": "SAVE10",
    "member_id": "member-id",
    "txn_id": "TXN1001",
    "discount_inr": 100
}
```

Response:

```json
{
    "redemption_id": "generated-redemption-id"
}
```

### 6. Campaign Liability

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/campaigns/{campaign_id}/liability` | Retrieve campaign liability and budget utilisation |

Response:

```json
{
    "liability_inr": 2500.0,
    "budget_inr": 10000.0,
    "percent_used": 25.0,
    "alert": false
}
```

The alert is determined using the campaign's configured alert threshold, which defaults to 80%.

### 7. Transaction Reversal

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/loyalty/reverse` | Reverse remaining points from an earning transaction |
| POST | `/api/v1/loyalty/reverse-redemption` | Restore points from a reversed redemption |

**Reverse Earn Transaction**

```json
{
    "member_id": "member-id",
    "source_ref": "TXN1001"
}
```

**Reverse Redemption**

```json
{
    "member_id": "member-id",
    "source_ref": "REDEEM1001"
}
```

Both operations return the number of points reversed or restored and the updated balance.

## General Business Rules

- Members are assigned a Silver tier upon registration.
- Points are earned based on the net transaction amount.
- One point is equivalent to ₹0.25.
- Points expire after the configured validity period.
- Redemption requires at least 200 points.
- Redemption must be in multiples of 50 points.
- Points are redeemed using FIFO allocation.
- The available points balance cannot become negative.
- Duplicate earning transactions are prevented.
- Coupon usage limits and stacking rules are enforced.
- Campaign liability is calculated from remaining points and coupon liability.

## Database Migrations

Flask-Migrate is used to manage database schema changes.

Apply existing migrations:

```bash
flask --app app db upgrade
```

Generate a new migration after model changes:

```bash
flask --app app db migrate -m "description of changes"
```

Apply the new migration:

```bash
flask --app app db upgrade
```

## Testing

The project contains a `tests` directory for application testing.

The test database configuration is provided through `TEST_DATABASE_URL` in the environment configuration.

## API Testing

Postman can be used to send requests to the application's REST API endpoints.

Use the local base URL:

```text
http://127.0.0.1:5000
```

Select the appropriate HTTP method, provide the endpoint and include JSON request bodies for POST requests.

## Security and Configuration

- Database connection details are stored in environment variables.
- Member mobile numbers and email addresses are hashed before storage.
- The `.env` file should not be committed to version control.
- Database transactions use SQLAlchemy.
- Database migrations are managed through Flask-Migrate.

## Project Status

The application includes API modules for member management, loyalty points, transaction reversals, coupon operations, points ledger and campaign liability.

Individual API behavior should be verified through the relevant tests and Postman requests.
