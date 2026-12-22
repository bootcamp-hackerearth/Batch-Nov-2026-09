# UST Elevate – Sprint 2
## Loyalty Management System

A Flask-based Loyalty Management System developed as part of the UST Elevate Full-Stack Python training program.

The application provides REST APIs to manage customer loyalty points, coupon validation and redemption, marketing campaigns, and loyalty analytics.

---

## 1. Project Overview

The Loyalty Management System helps businesses manage customer rewards through a points-based loyalty program.

The system supports:

- Earning loyalty points from purchases.
- Redeeming points against customer balances.
- Tracking point transactions through an append-only ledger.
- Managing customer membership tiers.
- Validating and redeeming discount coupons.
- Managing promotional campaigns.
- Generating loyalty analytics and reports.
- Tracking points expiry and outstanding loyalty liabilities.

## 2. Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Database | MySQL |
| ORM | SQLAlchemy |
| Database Migrations | Flask-Migrate |
| API Testing | Postman |
| Automated Testing | Pytest |
| Performance Testing | k6 |
| Version Control | Git & GitHub |

## 3. Project Structure

```text
sprint2/
└── loyalty/
    ├── app/
    │   ├── models/
    │   │   ├── member.py
    │   │   ├── points_ledger.py
    │   │   ├── coupon.py
    │   │   ├── coupon_redemption.py
    │   │   └── campaign.py
    │   │
    │   ├── blueprints/
    │   │   ├── loyalty.py
    │   │   ├── coupons.py
    │   │   ├── campaigns.py
    │   │   └── reports.py
    │   │
    │   ├── services/
    │   ├── domain/
    │   ├── repositories/
    │   ├── schemas.py
    │   ├── extensions.py
    │   └── __init__.py
    │
    ├── sql/
    │   ├── ddl/
    │   ├── dml/
    │   ├── transactions/
    │   └── reports/
    │
    ├── tests/
    ├── postman/
    ├── scripts/
    │   └── seed.py
    │
    ├── config.py
    ├── run.py
    ├── requirements.txt
    ├── .env
    └── README.md
```

*Note: The structure represents the application organization; individual filenames may vary as the project evolves.*

## 4. Core Features

### P1 – Application Foundation & Member Activity
- Flask application setup.
- Database configuration and integration.
- Member management.
- Member activity reporting.

### P2 – Points Earning
- Calculate points based on eligible purchases.
- Maintain an earning transaction history.
- Apply earning and expiry policies.

### P3 – Points Redemption
- Redeem available loyalty points.
- Validate minimum redemption requirements.
- Apply FIFO (First In, First Out) point allocation.
- Maintain redemption transactions.
- Prevent insufficient-balance redemptions.

### P4 – Membership Tier Management
- Manage customer membership tiers.
- Calculate tier eligibility based on points.
- Track membership benefits and tier information.

### P5 – Points Expiry Report
- Identify points approaching expiry.
- Report expired and available points.
- Provide expiry-related loyalty analytics.

### Coupon Management
- Validate coupon eligibility.
- Support percentage-based discounts.
- Support fixed-value discounts.
- Support Buy X Get Y offers.
- Check coupon validity and usage limits.
- Enforce coupon stacking restrictions.
- Record coupon redemption history.

### Campaign Management
- Manage promotional campaigns.
- Associate campaigns with loyalty activities.
- Track campaign-related loyalty liabilities.

## 5. Application Architecture

The application follows a layered architecture to separate HTTP handling, business logic, database operations, and domain rules.

```text
              Client / Postman
                     |
                     v
               Flask API
                     |
                     v
                 Blueprint
                     |
                     v
                  Schema
              (Input Validation)
                     |
                     v
                  Service
              (Business Logic)
                     |
                     v
                Repository
              (Database Queries)
                     |
                     v
              SQLAlchemy ORM
                     |
                     v
                 MySQL DB
```

**Layer Responsibilities**

- **Blueprint:** Defines API routes and handles HTTP requests.
- **Schema:** Validates incoming request data.
- **Service:** Implements application business logic.
- **Repository:** Handles database queries and persistence.
- **Domain:** Contains business rules and core logic.
- **Models:** Represent database tables using SQLAlchemy.

## 6. API Endpoints

Base URL:

```text
http://127.0.0.1:5000
```

### Loyalty APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/loyalty/earn` | Earn loyalty points |
| POST | `/api/v1/loyalty/redeem` | Redeem loyalty points |
| GET | `/api/v1/loyalty/members/<member_id>/balance` | Get member balance |

### Coupon APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/coupons/validate` | Validate coupon eligibility |
| POST | `/api/v1/coupons/redeem` | Redeem a coupon |

### Campaign APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/campaigns/<campaign_id>/liability` | Get campaign liability |

### Reporting APIs

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/reports/expiry` | Generate points expiry report |

*Endpoints should be verified against the latest registered Flask routes.*

## 7. Database Design

The application uses MySQL with SQLAlchemy ORM.

Main database entities:

| Table | Purpose |
|---|---|
| `members` | Stores customer information |
| `points_ledger` | Stores loyalty point transactions |
| `coupons` | Stores coupon definitions |
| `coupon_redemptions` | Tracks coupon usage |
| `campaigns` | Stores promotional campaign information |

### Points Ledger

The points ledger maintains transaction history using an append-only approach.

Common transaction types:

- `earn`
- `redeem`
- `expire`
- `reverse`

This approach provides transaction traceability and helps maintain accurate loyalty balances.

## 8. Installation & Setup

### Prerequisites

Install the following:

- Python 3.12 or later
- MySQL Server
- MySQL Workbench (optional)
- Git
- Postman

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd Batch-Nov-2026-09/sprint2/loyalty
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root.

```env
SECRET_KEY=your-secret-key
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/loyalty
```

Replace the database credentials with your local MySQL configuration.

### Step 5: Create the Database

```sql
CREATE DATABASE loyalty;
```

Execute the required SQL scripts or database migrations to create the tables and initialize the application data.

### Step 6: Run the Application

```bash
python run.py
```

The application should be accessible at:

```text
http://127.0.0.1:5000
```

## 9. Running Tests

Run the complete test suite:

```bash
pytest -v
```

Run tests with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

Run a specific test:

```bash
pytest tests/test_t01_earn.py -v
```

## 10. API Testing with Postman

Import the Postman collection from the `postman/` directory.

Configure the following environment variables:

| Variable | Value |
|---|---|
| `base_url` | `http://127.0.0.1:5000` |
| `member_id` | `M001` |
| `campaign_id` | `C001` |

Use Postman to test:

- Points earning and redemption.
- Member balance calculations.
- Coupon validation.
- Coupon redemption and usage restrictions.
- Campaign liability.
- Points expiry reporting.

## 11. Git Collaboration Workflow

The project follows a feature-branch-based development workflow.

Main collaboration branch:

```text
Pod9_Sprint2_Collaboration
```

Feature branch example:

```text
Pod9_Report_P5
```

Typical workflow:

```bash
git checkout Pod9_Sprint2_Collaboration

git pull origin Pod9_Sprint2_Collaboration

git checkout -b Pod9_Report_P5

git add .

git commit -m "Implement points expiry report"

git push -u origin Pod9_Report_P5
```

Create a Pull Request targeting `Pod9_Sprint2_Collaboration`.

Do not merge feature branches directly into `main`.

## 12. Key Design Principles

- Separation of concerns through layered architecture.
- Reusable business logic through service classes.
- Database abstraction using repositories.
- Input validation using schemas.
- Append-only transaction history for loyalty points.
- Consistent transaction handling.
- Automated testing for business rules and API behavior.
- Modular and maintainable application structure.

## 13. Contributors

**UST Elevate – Sprint 2 | Pod 9**

Developed collaboratively as part of the UST Elevate Python Full-Stack training program.

---

## License

This project was developed for educational and training purposes as part of the UST Elevate program.