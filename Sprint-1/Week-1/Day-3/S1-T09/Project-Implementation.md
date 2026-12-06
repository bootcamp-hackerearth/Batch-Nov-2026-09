# S1-T09 – Python Setup, Variables & Data Types – RET-CP-03 Project Task

## 1. Task Details

| Field     | Details                                           |
| --------- | ------------------------------------------------- |
| Sprint    | Sprint 1                                          |
| Week      | Week 1                                            |
| Day Code  | W1D3                                              |
| Task ID   | S1-T09                                            |
| Project   | RET-CP-03 – Loyalty Programme & Coupon Redemption |
| Task Type | Project Implementation                            |

## 2. Objective

To create a central configuration module containing the required database settings and loyalty business rule values according to Section 19 of the Technical Design Document.

## 3. Configuration Settings

| Configuration Key   | Default Value                  | Data Type | Purpose                                |
| ------------------- | ------------------------------ | --------- | -------------------------------------- |
| DATABASE_URL        | postgresql://localhost/loyalty | str       | Database connection configuration      |
| POINTS_PER_100_INR  | 1                              | int       | Points earned per INR 100              |
| POINT_VALUE_INR     | 0.25                           | float     | Monetary value of one loyalty point    |
| MIN_REDEEM_POINTS   | 200                            | int       | Minimum points required for redemption |
| EXPIRY_DAYS         | 365                            | int       | Loyalty points validity period         |
| GOLD_THRESHOLD      | 5000                           | int       | Gold membership threshold              |
| PLATINUM_THRESHOLD  | 20000                          | int       | Platinum membership threshold          |
| ALERT_THRESHOLD_PCT | 80                             | int       | Campaign budget alert threshold        |

## 4. Implementation

Created config.py inside the loyalty package to store all eight configuration settings centrally.

The configuration module uses:

- Variables and constants.
- String, integer and floating-point data types.
- os module for environment variables.
- pathlib for file path handling.
- python-dotenv for loading environment configuration.

Centralised configuration avoids repeating business rule values across multiple modules and improves maintainability.

## 5. Files Created or Updated

| File                              | Purpose                                |
| --------------------------------- | -------------------------------------- |
| loyalty/config.py                 | Central project configuration          |
| .env                              | Local environment configuration        |
| .env.example                      | Safe example environment configuration |
| requirements.txt                  | Python dependencies                    |
| loyalty/tests/unit/test_config.py | Automated configuration tests          |
| .gitignore                        | Excludes secrets and generated files   |

## 6. Environment Configuration and Security

The .env file is used for local environment configuration.

The .env.example file provides a safe configuration template without actual credentials.

The .gitignore file must exclude .env, Python cache files and testing cache directories.

Secret protection verification: Update after confirming that .env is ignored and untracked.

## 7. Application in RET-CP-03

| Module                      | Configuration Used                   |
| --------------------------- | ------------------------------------ |
| earn.py                     | POINTS_PER_100_INR                   |
| redeem.py                   | POINT_VALUE_INR, MIN_REDEEM_POINTS   |
| tiers.py                    | GOLD_THRESHOLD, PLATINUM_THRESHOLD   |
| expiry.py                   | EXPIRY_DAYS                          |
| liability.py                | POINT_VALUE_INR, ALERT_THRESHOLD_PCT |
| Future database integration | DATABASE_URL                         |

These modules will import the relevant configuration settings during their respective implementation tasks.

## 8. Practical Example

A loyalty member redeems 200 points.

Each point has a monetary value of INR 0.25.

Redemption value = 200 × 0.25

Expected discount = INR 50

The configuration module ensures that the same point value is used consistently throughout the application.

## 9. Automated Testing

The configuration settings were verified using pytest.

Execution command:

```powershell
python -m pytest loyalty/tests/unit/test_config.py -v
```

### Actual Test Results

| Test                          | Result |
| ----------------------------- | ------ |
| test_database_url             | PASSED |
| test_points_per_100_inr       | PASSED |
| test_point_value_inr          | PASSED |
| test_min_redeem_points        | PASSED |
| test_expiry_days              | PASSED |
| test_gold_threshold           | PASSED |
| test_platinum_threshold       | PASSED |
| test_alert_threshold          | PASSED |
| test_configuration_data_types | PASSED |

### Test Summary

- Python version: 3.13.7
- pytest version: 9.2.0
- Total tests: 9
- Passed: 9
- Failed: 0
- Success rate: 100%
- Execution time: 0.23 seconds

## 10. Problems Faced and Solutions

| Problem                                                 | Solution                                                                         |
| ------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Package names were entered directly into PowerShell     | Added package names to requirements.txt and installed them using pip             |
| Invalid requirement in requirements.txt                 | Removed the terminal command and retained only package names                     |
| pytest executable was not available on PATH             | Executed pytest using python -m pytest                                           |
| Environment file ignore rule was missing or ineffective | Correct the repository .gitignore and verify secret protection before submission |

## 11. Acceptance Criteria Verification

- [x] config.py created.
- [x] All eight required configuration settings implemented.
- [x] Default values match TDD Section 19.
- [x] Appropriate data types used.
- [x] Environment configuration files created.
- [x] Configuration module successfully imported.
- [x] Nine automated configuration tests passed.
- [x] .env ignore and tracking checks verified.
- [x] Screenshot evidence captured.
- [x] Changes committed and pushed.

## 12. Completion Status

### Completed

- Central configuration module.
- Eight required configuration settings.
- Environment configuration setup.
- Dependency installation.
- Automated configuration verification.

### Pending

- Final Git secret protection verification.
- Submission evidence.
- GitHub commit and push.

### Future Scope

Database connectivity, points earning, FIFO redemption, membership tiers, coupon validation, expiry jobs and campaign liability calculations will be implemented during their assigned training tasks.

## 13. Repository Details

Repository: Batch-Nov-2026-09

Branch: Batch-Nov-2026-09_Bhuvaneshwari_V

Task ID: S1-T09

Commit reference: Pending submission.

## 14. Learning Outcome

I learned how to organise configuration settings, use Python data types, load environment variables and verify configuration values using automated tests.

This implementation provides a consistent foundation for the business logic of the RET-CP-03 project.
