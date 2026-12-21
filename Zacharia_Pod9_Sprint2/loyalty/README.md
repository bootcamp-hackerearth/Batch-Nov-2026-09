# RET-CP-03: Loyalty Programme & Coupon Redemption Service

Omnichannel loyalty ledger, real-time coupon validation/redemption, and campaign promotional liability API built with **Flask**, **Plain SQLAlchemy 2.0 (`DeclarativeBase`)**, **Flask-SQLAlchemy**, **Flask-Migrate**, **Flask-CORS**, **Pydantic**, and **MySQL 8.0**.

---

## 1. Architecture & Repository Structure

- **App Factory (`app/__init__.py`)**: `create_app()` loads environment config via `python-dotenv`, initializes `db`, `migrate`, restricted `Flask-CORS`, global JSON error handlers, and registers three domain Blueprints plus scheduled job CLI commands.
- **Plain SQLAlchemy 2.0 Data Layer (`app/extensions.py`, `app/models/`)**: Models inherit from `Base(DeclarativeBase)` and are wired into `Flask-SQLAlchemy(model_class=Base)` so models remain framework-agnostic for CLI batch jobs and tests while supporting `Flask-Migrate`.
- **Blueprints (`app/api/`)**:
  - `loyalty` (`/api/v1/loyalty`) — points earn, FIFO redemption, balance/tier/history, batch jobs, and Member CRUD
  - `coupons` (`/api/v1/coupons`) — real-time validation, redemption, and Coupon CRUD
  - `campaigns` (`/api/v1/campaigns`) — liability/budget tracking and Campaign CRUD

```text
app/
  __init__.py               # Flask app factory (create_app)
  config.py                 # BaseConfig, DevelopmentConfig, TestingConfig, ProductionConfig
  extensions.py             # Plain SQLAlchemy DeclarativeBase + db, migrate, cors
  errors.py                 # Global JSON error handlers + field-level validation details
  models/                   # member, points_ledger, coupon, coupon_redemption, campaign
  schemas/                  # Pydantic v2 request validation schemas
  domain/                   # earn.py, ledger.py (FIFO + row lock), coupons.py, expiry.py, tiers.py, liability.py
  api/                      # Blueprints: loyalty.py, coupons.py, campaigns.py
  jobs/                     # Flask CLI commands (expire-points, recalculate-tiers)
migrations/                 # Reversible Flask-Migrate / Alembic migrations
sql/                        # Standalone Practical SQL DDL, DML/Transactions, and Report Queries
postman/                    # Exported Postman v2.1 collection & local environment
scripts/                    # seed.py (seed 42) and load_test_t08.py (200 RPS latency runner)
tests/                      # pytest unit, CRUD, concurrency (T-03), acceptance (T-01..T-07), load (T-08)
```

---

## 2. Setup & Runbook

### Prerequisites
- Python 3.13+ (or 3.11+)
- MySQL 8.0+ running locally (InnoDB engine)

### Local Installation
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Environment Configuration (`.env`)
Copy `.env.example` to `.env` and configure your secrets and rule settings (`.env` is gitignored):
- `SECRET_KEY` — Flask secret key
- `DATABASE_URL` — e.g. `mysql+pymysql://root:<password>@localhost:3306/loyalty_db`
- `CORS_ORIGINS` — comma-separated allowed client origins (e.g. `http://localhost:3000,http://127.0.0.1:5173`)
- Rule constants (TDD Section 19): `POINTS_PER_100_INR=1`, `POINT_VALUE_INR=0.25`, `MIN_REDEEM_POINTS=200`, `REDEEM_STEP_POINTS=50`, `EXPIRY_DAYS=365`, `GOLD_THRESHOLD=5000`, `PLATINUM_THRESHOLD=20000`, `ALERT_THRESHOLD_PCT=80`.

### Database Initialization & Reversible Migrations
```powershell
# 1. Create MySQL database
mysql -u root -p < sql/00_init_database.sql

# 2. Apply Flask-Migrate migrations
flask --app run db upgrade

# Verify reversibility (downgrade & re-upgrade)
flask --app run db downgrade base
flask --app run db upgrade
```

### Seed Sample Data & Start API
```powershell
python scripts/seed.py
python run.py
```

### Scheduled Nightly Jobs (IST)
- **Automatic In-App Scheduler (`app/jobs/scheduler.py`)**: When running the server (`python run.py`), daemon threads automatically trigger `expire_points()` at **00:30 IST** (`F-07`) and `recalculate_tiers()` at **01:00 IST** (`F-03`) (disabled automatically in `TestingConfig` or via `ENABLE_SCHEDULER=false`).
- **00:30 IST — Points Expiry (`F-07`)**: `flask --app run jobs expire-points` (optional `--as-of YYYY-MM-DD`)
- **01:00 IST — Tier Recalculation (`F-03`)**: `flask --app run jobs recalculate-tiers` (optional `--as-of YYYY-MM-DD`)

---

## 3. API Conventions

- **Versioning**: All endpoints are prefixed with `/api/v1`.
- **Content Type**: JSON (`application/json`) for all requests and responses. Malformed JSON returns `400`.
- **Validation Errors (`422`)**: Field-level errors are returned in a consistent envelope:
  ```json
  {
    "error": "validation_error",
    "message": "Request validation failed.",
    "details": {
      "net_amount_inr": ["Input should be greater than or equal to 0"]
    }
  }
  ```
- **Standard Status Codes**: `200` OK / idempotent replay, `201` Created, `400` Bad Request, `404` Not Found, `409` Conflict (insufficient balance, duplicate redemption, unique constraint), `422` Validation / Stacking error.
- **CORS**: Restricted via `CORS_ORIGINS` on `/api/*` (never wildcard `*` by default).
- **Idempotency**: `POST /api/v1/loyalty/earn` is idempotent on `(member_id, source_ref)` (`201` first call, `200` replay).

---

## 4. API Endpoint Reference

### Core Endpoints (TDD Section 14)

| Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|
| `POST` | `/api/v1/loyalty/earn` | Earn points (`floor(net_amount_inr / 100)`, +365d expiry; idempotent on `member_id` + `source_ref`) | `201` / `200` `{points_earned, balance}` | `404` unknown member, `422` negative/invalid |
| `POST` | `/api/v1/loyalty/redeem` | FIFO points redemption with row lock (`min 200`, step `50`, `0.25 INR/pt`) | `201` `{inr_value, balance}` | `422` `<200` or `%50!=0`, `409` insufficient balance, `404` unknown member |
| `GET` | `/api/v1/loyalty/members/{member_id}/balance` | Current balance, tier, and points expiring in 30 days | `200` `{balance, tier, expiring_30d}` | `404` unknown member |
| `POST` | `/api/v1/coupons/validate` | Real-time coupon validation (dates, limits, stacking, discount) | `200` `{valid, discount_inr, reason}` | `422` invalid body or `stacking not allowed` |
| `POST` | `/api/v1/coupons/redeem` | Record coupon use on a transaction | `201` `{redemption_id}` | `409` already used on txn or limit reached, `404` unknown |
| `GET` | `/api/v1/campaigns/{campaign_id}/liability` | Campaign liability, budget, utilization %, and alert flag | `200` `{liability_inr, budget_inr, percent_used, alert}` | `404` unknown campaign |

### Full CRUD, History & Job Endpoints

- **Members (`/api/v1/loyalty`)**: `POST /members`, `GET /members`, `GET /members/{member_id}`, `PUT /members/{member_id}`, `DELETE /members/{member_id}`, `GET /members/{member_id}/history` (`FR-04`)
- **Batch Jobs (`/api/v1/loyalty/jobs`)**: `POST /expire`, `POST /recalculate-tiers`
- **Coupons (`/api/v1/coupons`)**: `POST ""`, `GET ""`, `GET /{code}`, `PUT /{code}`, `DELETE /{code}`
- **Campaigns (`/api/v1/campaigns`)**: `POST ""`, `GET ""`, `GET /{campaign_id}`, `PUT /{campaign_id}`, `DELETE /{campaign_id}`
- **Health**: `GET /health`

---

## 5. Business Rules & Sources

| ID | Rule | Source | Implementation |
|---|---|---|---|
| `R-01` | Earn 1 point per 100 INR of net amount, rounded down | BRD Sec 17 / `F-01` | `app/domain/earn.py` |
| `R-02` | Redeem 1 point = 0.25 INR; min 200; multiples of 50 | BRD Sec 17 / `F-02` | `app/domain/ledger.py` |
| `R-03` | Points expire 365 days after earning; balance >= 0 | BRD Sec 17 / `F-07` | `app/domain/expiry.py` |
| `R-04` | Tiers: Silver default, Gold >= 5,000, Platinum >= 20,000 (12m) | BRD Sec 17 / `F-03` | `app/domain/tiers.py` |
| `R-05` | At most 1 non-stackable coupon & 1 points redemption per txn | BRD Sec 17 / `F-05` | `app/domain/coupons.py` & `uq_ledger_member_type_ref` |
| `R-06` | Coupon validity dates inclusive of `valid_from` and `valid_to` | BRD Sec 17 / `F-04` | `app/domain/coupons.py` |
| `R-07` | Campaign alert when liability >= 80% of `budget_inr` | BRD Sec 17 / `F-08` | `app/domain/liability.py` |

---

## 6. Design Decisions (TDD Section 21)

1. **Concurrency control for balances**: Chose **pessimistic row-level locking (`SELECT ... FOR UPDATE` on `member` in MySQL InnoDB, plus `BEGIN IMMEDIATE` fallback on SQLite)** paired with an append-only ledger and `UNIQUE(member_id, entry_type, source_ref)` constraint. *Why*: Guarantees zero overdraws under simultaneous cross-channel redemptions (`T-03`) without retry storms on hot single-account contention.
2. **Where stacking rules live**: Stored the `stackable` flag on the **`coupon` definition** and enforced the transaction rule (`R-05` / `F-05`) inside the **central validation domain service (`app/domain/coupons.py`)**. *Why*: Keeps all channels (POS, web, mobile) consistent via one API without duplicating rules across callers.
3. **Liability timing**: Computed **dynamically from unredeemed FIFO campaign points (`* 0.25 INR`) + remaining unredeemed `fixed_off` coupon capacity** (`F-08`), freezing evaluation at `end_date` once a campaign closes. *Why*: Finance always sees real-time exposure (issued liability minus redemptions and expiry breakage) reconciled directly to the ledger.

---

## 7. Traceability Matrix (BRD Section 19)

| Requirement | Description | Test IDs | Status |
|---|---|---|---|
| `BR-01` | Points and balances must be consistent across channels | `T-01`, `T-02`, `T-03`, `T-06` | Passed |
| `BR-02` | Coupons must be validated in real time at redemption | `T-04`, `T-05`, `T-08` | Passed |
| `BR-03` | Promotional liability must be tracked against campaign budget | `T-07` | Passed |

---

## 8. Testing, Postman & Practical SQL

- **Run full automated `pytest` suite (`T-01`–`T-08`, CRUD, constraints, concurrency)**:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Run full 5-minute `200 RPS` latency benchmark (`T-08`)**:
  ```powershell
  .\.venv\Scripts\python.exe scripts\load_test_t08.py --rps 200 --duration 300
  ```
- **Postman Collection & Environment**:
  Import [postman/loyalty_coupon_collection.json](postman/loyalty_coupon_collection.json) and [postman/loyalty_local.postman_environment.json](postman/loyalty_local.postman_environment.json) into Postman, start `python run.py`, and run the **"Acceptance Tests T-01 to T-07"** folder in Collection Runner.
- **Practical SQL Scripts**:
  - [sql/01_schema_ddl.sql](sql/01_schema_ddl.sql) — Documented MySQL 8.0 InnoDB schema DDL (`CREATE`, `ALTER`, keys, constraints)
  - [sql/02_dml_and_transactions.sql](sql/02_dml_and_transactions.sql) — `INSERT`/`UPDATE`/`DELETE` with `WHERE`, `SAVEPOINT`, `COMMIT`, and `F-02` `SELECT ... FOR UPDATE` + `ROLLBACK`
  - [sql/03_report_queries.sql](sql/03_report_queries.sql) — `INNER`/`LEFT`/self joins, `GROUP BY`/`HAVING`, `COUNT`/`SUM`/`AVG`, correlated subqueries, and `WITH` CTEs
