# W4D3 — Student CRUD, Validation & CORS

## Problem Statement
Implement full CRUD operations for students backed by an in-memory list, add field-level input validation and consistent JSON error handlers, enable CORS restricted to `http://localhost:5001`, and verify all success and failure cases in Postman.

## Features
- In-memory list CRUD at `/api/students` (`GET`, `POST`, `PUT`, `DELETE`)
- Field-level validation (`name`, `email`, `age`, `cohort`)
- Consistent JSON error handlers (`400`, `404`, `405`, `409`, `415`, `500`)
- `Flask-CORS` restricted to `http://localhost:5001` on `/api/*`

## Run & Test

```powershell
flask --app run run
```

Import `postman/W4D3_CRUD_Validation_CORS.postman_collection.json` into Postman to test all success and failure cases.
