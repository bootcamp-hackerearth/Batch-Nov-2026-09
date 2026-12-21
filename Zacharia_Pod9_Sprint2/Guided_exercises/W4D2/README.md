# W4D2 — App Factory, Blueprints & Config Classes

## Problem Statement
Refactor the Flask application into a modular `app` package using the `create_app()` application factory pattern, mount a `students` blueprint under `/api/students`, add environment-driven configuration classes, and verify all routes in Postman.

## Structure

- `app/__init__.py` — `create_app(config_name)` application factory
- `app/config.py` — `Config`, `DevelopmentConfig`, `TestingConfig`, `ProductionConfig` reading environment variables
- `app/blueprints/students.py` — `students_bp` mounted at `/api/students`
- `run.py` — Flask entry point (`flask --app run run`)
- `postman/W4D2_App_Factory_Blueprints.postman_collection.json` — Postman collection

## Run & Test

```powershell
flask --app run run
```

Or run the test suite:

```powershell
python -m pytest -v
```
