import json
import re
import time
import urllib.error

import pytest
from itsdangerous import TimestampSigner

from app import create_app, mailer
from app.auth import tokens
from app.config import TestingConfig
from app.extensions import db
from app.models import User

from .conftest import GOOD_PASSWORD, login, register

NEW_PASSWORD = "Brand-New-Pass-77"


def outbox(app):
    return app.extensions["mail_outbox"]


def link_in(message) -> str:
    return re.search(r"https?://\S+", message["text"]).group(0)


def path_of(link: str) -> str:
    return "/" + link.split("/", 3)[3]


def fresh_app(**overrides):
    """A separate app, so two 'browsers' really are separate logins (the shared test fixture keeps one
    app context open, which would make every request look like the same person)."""
    config = type("Cfg", (TestingConfig,), overrides)
    app = create_app(config)
    with app.app_context():
        db.create_all()
    return app


def logged_in(app, email="sara@example.com", name="Sara"):
    c = app.test_client()
    register(c, email=email, name=name)
    return c


# -------------------------------------------------------- verification ----
def test_signup_sends_a_confirmation_email_and_the_link_confirms(app, client):
    register(client)
    assert len(outbox(app)) == 1
    msg = outbox(app)[0]
    assert msg["to"] == "sara@example.com" and "Confirm" in msg["subject"]
    user = User.query.one()
    assert not user.email_verified
    assert "Please confirm your email" in client.get("/").get_data(as_text=True)
    client.get(path_of(link_in(msg)), follow_redirects=True)
    assert User.query.one().email_verified
    assert "Please confirm your email" not in client.get("/").get_data(as_text=True)


def test_resend_works_and_says_so_when_already_confirmed(app, client):
    register(client)
    client.post("/resend-verification")
    assert len(outbox(app)) == 2
    client.get(path_of(link_in(outbox(app)[1])))
    r = client.post("/resend-verification", follow_redirects=True)
    assert b"already confirmed" in r.data and len(outbox(app)) == 2


def test_a_verification_link_is_tied_to_the_email_and_expires(app, client):
    register(client)
    user = User.query.one()
    token = tokens.make_verify_token(user)
    assert tokens.read_verify_token(token) is user
    assert tokens.read_verify_token(token + "x") is None
    assert tokens.read_verify_token("garbage") is None
    assert tokens.read_verify_token(token, max_age=-1) is None
    user.email = "changed@example.com"
    db.session.commit()
    assert tokens.read_verify_token(token) is None


def test_a_verification_link_cannot_be_used_to_reset_a_password(app, client):
    register(client)
    user = User.query.one()
    assert tokens.read_reset_token(tokens.make_verify_token(user)) is None
    assert tokens.read_verify_token(tokens.make_reset_token(user)) is None


def test_bad_verification_link_is_explained(client):
    r = client.get("/verify/not-a-token", follow_redirects=True)
    assert b"expired or isn" in r.data


# ------------------------------------------------------ password reset ----
def request_reset(client, email):
    return client.post("/forgot-password", data={"email": email})


def test_reset_flow_end_to_end(app, client):
    register(client)
    client.post("/logout")
    outbox(app).clear()
    r = request_reset(client, "SARA@example.com ")
    assert r.status_code == 200 and b"sent a link" in r.data
    assert len(outbox(app)) == 1 and "Reset" in outbox(app)[0]["subject"]
    link = link_in(outbox(app)[0])
    assert "/reset-password/" in link
    assert client.get(path_of(link)).status_code == 200

    r = client.post(path_of(link), data={"password": NEW_PASSWORD, "confirm": NEW_PASSWORD}, follow_redirects=True)
    assert b"password is changed" in r.data
    assert login(client, password=GOOD_PASSWORD).status_code == 200      # old password: stays on the login page
    assert login(client, password=NEW_PASSWORD).status_code == 302       # new password works
    assert User.query.one().email_verified   # clicking the emailed link proved they own the address


def test_a_reset_link_works_only_once(app, client):
    register(client)
    client.post("/logout")
    outbox(app).clear()
    request_reset(client, "sara@example.com")
    link = path_of(link_in(outbox(app)[0]))
    client.post(link, data={"password": NEW_PASSWORD, "confirm": NEW_PASSWORD})
    again = client.post(link, data={"password": "Another-Pass-99", "confirm": "Another-Pass-99"})
    assert again.status_code == 400
    assert client.get(link).status_code == 400
    assert login(client, password=NEW_PASSWORD).status_code == 302


def test_expired_and_tampered_reset_links_are_refused(app, client, monkeypatch):
    register(client)
    user = User.query.one()
    good = tokens.make_reset_token(user)
    assert client.get(f"/reset-password/{good}x").status_code == 400
    assert client.get("/reset-password/abc").status_code == 400
    monkeypatch.setattr(TimestampSigner, "get_timestamp", lambda self: int(time.time()) - 2 * 3600)
    old = tokens.make_reset_token(user)
    monkeypatch.undo()
    assert client.get(f"/reset-password/{old}").status_code == 400
    assert client.get(f"/reset-password/{good}").status_code == 200


def test_reset_rejects_weak_or_mismatched_passwords(app, client):
    register(client)
    token = tokens.make_reset_token(User.query.one())
    for data in ({"password": "short1", "confirm": "short1"}, {"password": "1234567890123", "confirm": "1234567890123"},
                 {"password": NEW_PASSWORD, "confirm": "different-Pass-1"}):
        assert client.post(f"/reset-password/{token}", data=data).status_code == 200
    assert login(client, password=GOOD_PASSWORD).status_code in (200, 302)
    assert User.query.one().check_password(GOOD_PASSWORD)


def test_unknown_and_known_emails_get_the_same_answer(app, client):
    register(client)
    client.post("/logout")
    outbox(app).clear()
    known = request_reset(client, "sara@example.com")
    unknown = request_reset(client, "nobody@example.com")
    def strip(r):
        page = re.sub(r'name="csrf_token"[^>]*>', "", r.get_data(as_text=True))
        page = re.sub(r'<div class="flash-stack.*?</div>', "", page, flags=re.S)
        return re.sub(r"\s+", " ", page)
    assert known.status_code == unknown.status_code == 200
    assert strip(known) == strip(unknown)
    assert len(outbox(app)) == 1 and outbox(app)[0]["to"] == "sara@example.com"


def test_resetting_logs_out_every_other_device():
    app = fresh_app()
    phone = logged_in(app)
    assert phone.get("/tasks/all").status_code == 200
    laptop = app.test_client()
    laptop.post("/forgot-password", data={"email": "sara@example.com"})
    link = path_of(link_in(outbox(app)[-1]))
    laptop.post(link, data={"password": NEW_PASSWORD, "confirm": NEW_PASSWORD})
    r = phone.get("/tasks/all")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_changing_the_password_logs_out_others_but_not_this_device():
    app = fresh_app()
    phone, laptop = logged_in(app), app.test_client()
    login(laptop)
    assert laptop.get("/tasks/all").status_code == 200
    r = phone.post("/account/password", data={"current": GOOD_PASSWORD, "password": NEW_PASSWORD, "confirm": NEW_PASSWORD},
                   follow_redirects=True)
    assert b"Password changed" in r.data
    assert phone.get("/tasks/all").status_code == 200                 # still logged in here
    assert laptop.get("/tasks/all").status_code == 302                # signed out there


def test_change_password_needs_the_right_current_password(app, client):
    register(client)
    r = client.post("/account/password", data={"current": "wrong-Pass-1", "password": NEW_PASSWORD, "confirm": NEW_PASSWORD},
                    follow_redirects=True)
    assert b"isn&#39;t your current password" in r.data
    assert User.query.one().check_password(GOOD_PASSWORD)
    client.post("/account/password", data={"current": GOOD_PASSWORD, "password": "weak", "confirm": "weak"})
    assert User.query.one().check_password(GOOD_PASSWORD)


def test_old_style_sessions_from_before_this_update_still_work(app, client):
    register(client)
    with client.session_transaction() as s:
        s["_user_id"] = str(User.query.one().id)  # the old format: just the number
    assert client.get("/tasks/all").status_code == 200


def test_forgot_password_link_is_on_the_login_page(client):
    assert "Forgot your password?" in client.get("/login").get_data(as_text=True)


# ------------------------------------------------------- when email is off ----
def test_everything_still_works_without_email_set_up():
    app = fresh_app(MAIL_BACKEND="none")
    c = logged_in(app)
    assert outbox(app) == []
    page = c.get("/").get_data(as_text=True)
    assert "Please confirm your email" not in page
    assert c.get("/tasks/all").status_code == 200
    assert "Forgot your password?" not in app.test_client().get("/login").get_data(as_text=True)
    r = app.test_client().get("/forgot-password")
    assert b"isn't switched on" in r.data or b"isn&#39;t switched on" in r.data
    r = app.test_client().post("/forgot-password", data={"email": "sara@example.com"})
    assert outbox(app) == [] and b"sent a link" not in r.data


# ------------------------------------------------------------ links ----
def test_links_use_the_configured_address_not_the_host_header():
    app = fresh_app(APP_BASE_URL="https://decision-ease.example.com")
    c = app.test_client()
    register(c)
    c.post("/logout")
    outbox(app).clear()
    app.test_client().post("/forgot-password", data={"email": "sara@example.com"}, headers={"Host": "evil.example.net"})
    link = link_in(outbox(app)[0])
    assert link.startswith("https://decision-ease.example.com/reset-password/") and "evil" not in link


def test_links_use_render_hostname_when_no_address_is_configured(monkeypatch):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "my-app.onrender.com")
    app = fresh_app()
    c = app.test_client()
    register(c)
    assert link_in(outbox(app)[0]).startswith("https://my-app.onrender.com/verify/")


# -------------------------------------------------------- rate limiting ----
def test_asking_for_reset_links_is_rate_limited_per_email():
    app = fresh_app(RATELIMIT_ENABLED=True)
    c = app.test_client()
    register(c)
    c.post("/logout")
    codes = [app.test_client().post("/forgot-password", data={"email": "sara@example.com"}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and 429 in codes[3:]
    # a different address is not blocked by that
    assert app.test_client().post("/forgot-password", data={"email": "other@example.com"}).status_code == 200


# ----------------------------------------------------------- the provider ----
class FakeResponse:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def brevo_app():
    return fresh_app(MAIL_BACKEND="brevo", BREVO_API_KEY="secret-key-123", MAIL_FROM_EMAIL="hello@example.com",
                     MAIL_FROM_NAME="Decision Ease", MAIL_ASYNC=False)


def test_brevo_request_is_built_correctly(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout=None):
        seen.update(url=request.full_url, headers=dict(request.header_items()), body=json.loads(request.data), timeout=timeout)
        return FakeResponse()
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    app = brevo_app()
    register(app.test_client())
    assert seen["url"] == "https://api.brevo.com/v3/smtp/email" and seen["timeout"] == 10
    assert seen["headers"]["Api-key"] == "secret-key-123"
    body = seen["body"]
    assert body["sender"] == {"name": "Decision Ease", "email": "hello@example.com"}
    assert body["to"] == [{"email": "sara@example.com"}] and "/verify/" in body["textContent"]


def test_a_failing_provider_never_breaks_the_page_or_leaks_the_key(monkeypatch, caplog):
    def boom(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)
    monkeypatch.setattr("urllib.request.urlopen", boom)
    app = brevo_app()
    with caplog.at_level("ERROR"):
        c = app.test_client()
        r = register(c)
        assert b"Your account is ready" in r.data
        c.post("/logout")
        assert c.post("/forgot-password", data={"email": "sara@example.com"}).status_code == 200
    logs = caplog.text
    assert "HTTP 401" in logs and "secret-key-123" not in logs and "sara@example.com" not in logs


def test_a_network_error_is_handled(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
    app = brevo_app()
    assert b"Your account is ready" in register(app.test_client()).data


def test_backend_choice_is_automatic():
    class Plain(TestingConfig):
        MAIL_BACKEND = ""
    for extra, expected in (({}, "none"), ({"DEBUG": True}, "console"),
                            ({"BREVO_API_KEY": "k", "MAIL_FROM_EMAIL": "a@b.co"}, "brevo"),
                            ({"BREVO_API_KEY": "k"}, "none")):
        app = create_app(type("C", (Plain,), extra))
        assert mailer.backend(app) == expected, extra


def test_export_says_whether_the_email_is_confirmed(app, client):
    register(client)
    assert json.loads(client.get("/account/export").get_data(as_text=True))["email_verified"] is False
