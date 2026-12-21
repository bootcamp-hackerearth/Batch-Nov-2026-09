"""Entry point for `flask --app run run` and `flask --app run db ...`."""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
