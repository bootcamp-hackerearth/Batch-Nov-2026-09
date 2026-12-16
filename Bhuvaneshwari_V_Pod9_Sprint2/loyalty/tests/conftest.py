import pytest

from sqlalchemy.engine import make_url

from loyalty import create_app
from loyalty.config import TestingConfig
from loyalty.extensions import db
# This file contains pytest fixtures that set up the testing environment for the Flask application. It includes fixtures for creating a Flask application instance and providing an isolated database session for each test. The `app` fixture creates the application with the testing configuration and ensures that the tests use the correct testing database. The `session` fixture provides a database session that is rolled back after each test to maintain isolation between tests.

# Create a Flask application for testing
@pytest.fixture(scope="session")#Here we are creating a fixture named app with a session scope, which means it will be created once per test session and shared among all tests.
def app():

    app = create_app(TestingConfig)#This ensures the flask application is for test rather thn the devlopment enviroinment 

    # Safety check to protect the development database
    database_url = make_url(
        app.config["SQLALCHEMY_DATABASE_URI"]#Checking weather the databaseurl we are using is testing rather than the devlopmnet url.
    )

    assert database_url.database == "loyalty_sprint2_test", (#This assertion checks that the database name is "loyalty_sprint2_test", which is the expected testing database. If the assertion fails, it raises an error with the message "Tests must use the testing database only".
        "Tests must use the testing database only"
    )

    with app.app_context():

        # Create tables in the testing database
        db.create_all()
#It is used to create all the tables defined in the SQLAlchemy models within the testing database. This ensures that the database schema is set up correctly before running tests.
    yield app
#This 
    with app.app_context():#

        db.session.remove()


# Provide an isolated database transaction for each test
@pytest.fixture
def session(app):

    with app.app_context():

        try:

            yield db.session

        finally:

            # Cancel uncommitted test changes
            db.session.rollback()

            # Remove the current database session
            db.session.remove()