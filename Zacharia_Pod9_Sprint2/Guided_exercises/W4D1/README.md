# W4D1 — Flask Basics & JSON API

## Problem Statement
Set up a Flask application, verify a basic hello route with `flask run`, implement `GET` and `POST` endpoints that accept and return JSON, enforce appropriate HTTP status codes for valid and invalid inputs, and test every endpoint in a saved Postman collection.

## Setup & Run

```powershell
pip install -r requirements.txt
flask --app app run
```

The server starts on `http://127.0.0.1:5000`.

## Endpoints

| Method | Path | Description | Status Codes |
| --- | --- | --- | --- |
| `GET` | `/` / `/hello` | Hello route | `200` |
| `GET` | `/api/v1/loyalty/members/<member_id>/balance` | Get member points balance | `200`, `400`, `404` |
| `POST` | `/api/v1/loyalty/earn` | Credit points (`member_id`, `points`, optional `reason`) | `201`, `400`, `404`, `415` |
| `POST` | `/api/v1/loyalty/redeem` | Redeem points (`member_id`, `points`) | `200`, `400`, `404`, `415`, `422` |
| `POST` | `/api/v1/coupons/validate` | Validate coupon (`code`, `order_total`) | `200`, `400`, `404`, `415`, `422` |

## Tests

Run automated tests:

```powershell
python -m pytest -v
```

## Postman

Import `postman/W4D1_Flask_Basics.postman_collection.json` into Postman and run the collection against `http://127.0.0.1:5000`.
