"""Staying logged in: 'Keep me logged in' must survive a change of network or browser details."""
from app import create_app
from app.config import TestingConfig
from app.extensions import db

from .conftest import GOOD_PASSWORD


def fresh_app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
    return app


def signup_and_login(app, remember):
    c = app.test_client()
    c.post("/register", data={"display_name": "Sara", "email": "sara@example.com",
                              "password": GOOD_PASSWORD, "confirm": GOOD_PASSWORD})
    c.post("/logout")
    data = {"email": "sara@example.com", "password": GOOD_PASSWORD}
    if remember:
        data["remember"] = "y"
    c.post("/login", data=data, headers={"User-Agent": "Phone/1.0"}, environ_overrides={"REMOTE_ADDR": "10.0.0.1"})
    return c


def test_remember_me_survives_a_network_change_and_a_lost_session_cookie():
    app = fresh_app()
    c = signup_and_login(app, remember=True)
    assert c.get("/tasks/all").status_code == 200
    # Wi-Fi to mobile data: a new address, and a slightly different browser string.
    moved = {"headers": {"User-Agent": "Phone/1.0 (in-app)"}, "environ_overrides": {"REMOTE_ADDR": "172.16.9.9"}}
    assert c.get("/tasks", **moved).status_code == 200
    # The browser forgets the short session cookie (closed the tab), but keeps the remember cookie.
    c.delete_cookie("session")
    assert c.get("/tasks", **moved).status_code == 200


def test_without_remember_me_closing_the_browser_logs_out():
    app = fresh_app()
    c = signup_and_login(app, remember=False)
    assert c.get("/tasks/all").status_code == 200
    c.delete_cookie("session")
    assert c.get("/tasks/all").status_code == 302


def test_clicking_the_confirmation_link_keeps_you_logged_in():
    app = fresh_app()
    c = app.test_client()
    c.post("/register", data={"display_name": "Sara", "email": "sara@example.com",
                              "password": GOOD_PASSWORD, "confirm": GOOD_PASSWORD, "remember": "y"})
    link = app.extensions["mail_outbox"][0]["text"].split("\n")
    path = "/" + next(l for l in link if l.startswith("http")).split("/", 3)[3]
    assert c.get(path).status_code == 302
    assert c.get("/tasks/all").status_code == 200
    # ...even when the link is opened from another network
    assert c.get("/tasks", environ_overrides={"REMOTE_ADDR": "203.0.113.5"}).status_code == 200


def test_logging_out_also_ends_keep_me_logged_in():
    app = fresh_app()
    c = signup_and_login(app, remember=True)
    assert c.get("/tasks/all").status_code == 200
    assert c.get_cookie("remember_token") is not None
    c.post("/logout")
    # The browser still presents whatever cookies it has left; the remember cookie must be gone.
    assert c.get_cookie("remember_token") is None
    c.delete_cookie("session")  # even with the session cookie dropped, nobody is logged in
    assert c.get("/tasks/all").status_code == 302
