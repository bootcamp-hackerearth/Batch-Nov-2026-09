# W4D1 — Flask Basics & JSON API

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
