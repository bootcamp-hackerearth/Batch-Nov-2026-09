# Retail Loyalty Management System

## Overview

A retail loyalty management system designed to manage customer loyalty points, redemptions, membership tiers, coupons, point expiry, and loyalty liabilities.

The project is organized into modular components to separate business logic, API endpoints, background jobs, and tests.

## Features

| ID | Feature | Module |
|---|---|---|
| F-01 | Earn loyalty points | `domain/earn.py` |
| F-02 | Redeem loyalty points using FIFO | `domain/redeem.py` |
| F-03 | Customer loyalty tiers | `domain/tiers.py` |
| F-04 | Coupon functionality | `domain/coupons.py` |
| F-05 | Coupon functionality | `domain/coupons.py` |
| F-06 | Coupon functionality | `domain/coupons.py` |
| F-07 | Points expiry | `domain/expiry.py` |
| F-08 | Loyalty liability calculation | `domain/liability.py` |

> Detailed business rules for each feature should be implemented according to the capstone specification.

## Project Structure

```text
loyalty/
├── api/
│   └── routes.py
│
├── domain/
│   ├── earn.py
│   ├── redeem.py
│   ├── tiers.py
│   ├── coupons.py
│   ├── expiry.py
│   └── liability.py
│
├── jobs/
│   ├── tier_job.py
│   └── expiry_job.py
│
├── tests/
│   ├── unit/
│   ├── concurrency/
│   └── load/
│
├── scripts/
│   └── seed.py
│
└── README.md
```

## Technology Stack

- Python
- REST API
- Pytest for testing
- k6 for load testing
- Database persistence
- Background jobs

## Architecture

### API Layer

The API layer handles incoming HTTP requests, validates inputs, and invokes the appropriate business logic.

### Domain Layer

The domain layer contains the core business rules of the loyalty system.

- `earn.py`: Point earning logic.
- `redeem.py`: Point redemption and FIFO allocation.
- `tiers.py`: Customer tier management.
- `coupons.py`: Coupon-related rules.
- `expiry.py`: Point expiry logic.
- `liability.py`: Loyalty liability calculations.

### Jobs Layer

Background jobs automate scheduled operations.

- `tier_job.py`: Periodic tier processing.
- `expiry_job.py`: Expired loyalty point processing.

### Tests

- `tests/unit/`: Unit tests for individual features.
- `tests/concurrency/`: Concurrent redemption testing.
- `tests/load/`: Load and performance testing.

## Implementation Roadmap

1. Set up the project structure and Python environment.
2. Implement F-01: Earn loyalty points.
3. Implement F-02: Redeem points using FIFO.
4. Implement F-03: Loyalty tiers.
5. Implement F-04, F-05, and F-06: Coupon features.
6. Implement F-07: Points expiry.
7. Implement F-08: Loyalty liability calculation.
8. Implement API endpoints.
9. Implement background jobs.
10. Add unit, concurrency, and load tests.
11. Validate all acceptance criteria.

## Setup

Clone the repository and navigate to the project directory.

```bash
git clone <repository-url>
cd <repository-name>/loyalty
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies once a `requirements.txt` file is available:

```bash
pip install -r requirements.txt
```

## Running Tests

Run unit tests:

```bash
pytest tests/unit
```

Run concurrency tests:

```bash
pytest tests/concurrency
```

Run all tests:

```bash
pytest
```

Load testing will be performed using k6.

## Development Workflow

Work on feature branches, write tests for business rules, and commit changes incrementally.

```bash
git switch -c feature/earn-points
git add .
git commit -m "Implement loyalty points earning"
git push -u origin feature/earn-points
```

Create a pull request when the feature is ready for review.

## Project Status

Currently under development as part of the Retail Capstone Project.

## Contributors

POD 9
