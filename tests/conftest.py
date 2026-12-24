import os

import pytest

from capture_where import create_app
from capture_where.extensions import db

PASSWORD = "correct horse battery"


@pytest.fixture
def make_app():
    contexts = []

    def make(**overrides):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test",
                "SQLALCHEMY_DATABASE_URI": os.environ.get("TEST_DATABASE_URL", "sqlite://"),
                "GEO_API_KEY": "test-key",
                "WTF_CSRF_ENABLED": False,
                "RATELIMIT_ENABLED": False,
                **overrides,
            }
        )
        with app.app_context():
            db.drop_all()
            db.create_all()
        contexts.append(app)
        return app

    yield make
    for app in contexts:
        with app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def signup(app):
    """Create an account and return a client logged in to it."""

    def _signup(email="a@example.com"):
        client = app.test_client()
        response = client.post(
            "/signup",
            data={"email": email, "password": PASSWORD, "password_confirmation": PASSWORD},
        )
        assert response.status_code == 302
        return client

    return _signup
