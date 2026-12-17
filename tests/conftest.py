import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db


@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


GOOD_PASSWORD = "Sunny-Day-2026"


def register(client, email="sara@example.com", name="Sara", password=GOOD_PASSWORD):
    return client.post(
        "/register",
        data={"display_name": name, "email": email, "password": password, "confirm": password},
        follow_redirects=True,
    )


def login(client, email="sara@example.com", password=GOOD_PASSWORD, **extra):
    return client.post("/login", data={"email": email, "password": password}, **extra)
