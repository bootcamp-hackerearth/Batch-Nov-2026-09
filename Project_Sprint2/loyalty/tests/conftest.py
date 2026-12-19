import pytest
from sqlalchemy.engine import make_url
from loyalty import create_app
from config import TestingConfig
from loyalty.extensions import db

@pytest.fixture(scope="function") 
def app():
    app = create_app(TestingConfig)
    # Safety check to make sure loyalty_test is being used
    database_url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])

    assert database_url.database == "loyalty_test", (
        "Tests must use the testing database only"
    )

    with app.app_context():
        # Start with a clean testing database
        db.drop_all()
        db.create_all()

        yield app

        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()
