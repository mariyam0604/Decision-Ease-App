from app.extensions import db
from app.models import User

from .conftest import GOOD_PASSWORD, login, register


def test_home_page_loads(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Decision Ease" in r.data


def test_register_creates_user_with_hashed_password(client, app):
    r = register(client)
    assert r.status_code == 200
    assert b"Your account is ready" in r.data
    user = User.query.filter_by(email="sara@example.com").first()
    assert user is not None
    assert GOOD_PASSWORD not in user.password_hash
    assert user.password_hash.startswith("$argon2")


def test_email_is_normalised_and_unique(client):
    register(client, email="Sara@Example.com")
    client.post("/logout")
    r = register(client, email="sara@example.com", name="Other")
    assert b"already has an account" in r.data
    assert User.query.count() == 1


def test_weak_passwords_rejected(client):
    for bad in ("short1", "alllettersonlyhere", "1234567890", "password123"):
        r = register(client, email=f"{bad}@example.com", password=bad)
        assert User.query.filter_by(email=f"{bad}@example.com").first() is None


def test_login_wrong_password_gives_generic_error(client):
    register(client)
    client.post("/logout")
    r = login(client, password="wrong-password-123", follow_redirects=True)
    assert b"don&#39;t match" in r.data or b"don't match" in r.data
    r2 = login(client, email="nobody@example.com", follow_redirects=True)
    assert b"don&#39;t match" in r2.data or b"don't match" in r2.data


def test_login_and_logout(client):
    register(client)
    client.post("/logout")
    r = login(client, follow_redirects=True)
    assert b"Sara" in r.data
    r = client.post("/logout", follow_redirects=True)
    assert b"logged out" in r.data


def test_account_pages_require_login(client):
    for path in ("/account", "/tasks/all"):
        r = client.get(path)
        assert r.status_code == 302
        assert "/login" in r.headers["Location"]


def test_modules_open_to_guests_without_saving_anything(client):
    for m in ("meals", "tasks", "wardrobe"):
        assert client.get(f"/{m}").status_code == 200


def test_modules_open_when_logged_in(client):
    register(client)
    for m in ("meals", "tasks", "wardrobe"):
        assert client.get(f"/{m}").status_code == 200


def test_open_redirect_is_blocked(client):
    register(client)
    client.post("/logout")
    r = login(client, query_string={"next": "https://evil.example.com/"})
    assert r.status_code == 302
    assert "evil.example.com" not in r.headers["Location"]


def test_safe_next_redirect_is_followed(client):
    register(client)
    client.post("/logout")
    r = login(client, query_string={"next": "/meals"})
    assert r.headers["Location"].endswith("/meals")


def test_logout_requires_post(client):
    register(client)
    assert client.get("/logout").status_code == 405


def test_export_data(client):
    register(client)
    r = client.get("/account/export")
    assert r.status_code == 200
    assert r.is_json
    assert r.get_json()["email"] == "sara@example.com"
    assert "password" not in r.get_data(as_text=True).lower()


def test_delete_account_needs_correct_password(client):
    register(client)
    client.post("/account/delete", data={"password": "wrong-password-123"})
    assert User.query.count() == 1
    client.post("/account/delete", data={"password": GOOD_PASSWORD})
    assert User.query.count() == 0


def test_security_headers(client):
    r = client.get("/")
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


def test_pages_are_not_cached(client):
    assert "no-store" in client.get("/").headers["Cache-Control"]


def test_pwa_files_served(client):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200
    assert m.mimetype == "application/manifest+json"
    assert m.get_json()["display"] == "standalone"
    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert sw.headers["Service-Worker-Allowed"] == "/"
    assert client.get("/offline").status_code == 200
    assert client.get("/static/icons/icon-512.png").status_code == 200


def test_custom_404(client):
    r = client.get("/definitely-not-a-page")
    assert r.status_code == 404
    assert b"can&#39;t find" in r.data or b"can't find" in r.data


def test_csrf_is_enforced_when_enabled():
    from app import create_app
    from app.config import TestingConfig

    class Strict(TestingConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(Strict)
    with app.app_context():
        db.create_all()
        c = app.test_client()
        r = c.post("/login", data={"email": "a@b.com", "password": "x"})
        assert r.status_code == 400  # missing CSRF token is rejected


def test_production_refuses_to_start_without_secret_key(monkeypatch):
    import pytest
    from app import create_app
    from app.config import ProductionConfig

    class NoKey(ProductionConfig):
        SECRET_KEY = None

    with pytest.raises(RuntimeError):
        create_app(NoKey)


def test_postgres_urls_use_psycopg2_driver(monkeypatch):
    import importlib

    from app import config

    for given in (
        "postgres://u:p@host/db",
        "postgresql://u:p@host/db?sslmode=require&channel_binding=require",
    ):
        monkeypatch.setenv("DATABASE_URL", given)
        importlib.reload(config)
        assert config.Config.SQLALCHEMY_DATABASE_URI.startswith("postgresql+psycopg2://")
        # The driver must really be importable, or the deploy would crash on startup.
        from sqlalchemy import create_engine

        create_engine(config.Config.SQLALCHEMY_DATABASE_URI)

    monkeypatch.delenv("DATABASE_URL")
    importlib.reload(config)
    assert config.Config.SQLALCHEMY_DATABASE_URI.startswith("sqlite")
