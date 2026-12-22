import os

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_talisman import Talisman
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import get_config
from . import crypto, mailer
from .extensions import csrf, db, limiter, login_manager, migrate

CSP = {
    "default-src": "'self'",
    "script-src": "'self'",
    "style-src": ["'self'", "https://fonts.googleapis.com"],
    "font-src": ["'self'", "https://fonts.gstatic.com"],
    "img-src": ["'self'", "data:"],
    "connect-src": "'self'",
    "manifest-src": "'self'",
    "worker-src": "'self'",
    "object-src": "'none'",
    "base-uri": "'self'",
    "form-action": "'self'",
    "frame-ancestors": "'none'",
}


def create_app(config_object=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not set. Generate one with: "
            'python -c "import secrets; print(secrets.token_hex(32))"'
        )

    # Render (and most hosts) terminate HTTPS in front of the app.
    if not app.config.get("TESTING"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    crypto.init_app(app)
    mailer.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)

    Talisman(
        app,
        content_security_policy=CSP,
        force_https=app.config["FORCE_HTTPS"],
        strict_transport_security=app.config["FORCE_HTTPS"],
        session_cookie_secure=app.config["SESSION_COOKIE_SECURE"],
        frame_options="DENY",
        referrer_policy="strict-origin-when-cross-origin",
    )

    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .meals import models as _meal_models  # noqa: F401  (registers the tables)
    from .meals import library as meal_library
    from .meals.cli import meals_cli
    from .meals.routes import bp as meals_bp
    from .tasks import models as _task_models  # noqa: F401  (registers the tables)
    from .tasks.routes import bp as tasks_bp
    from .wardrobe import models as _wardrobe_models  # noqa: F401  (registers the tables)
    from .wardrobe.routes import bp as wardrobe_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(meals_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(wardrobe_bp)
    meal_library.init_app(app)
    app.cli.add_command(meals_cli)

    register_error_handlers(app)

    @app.after_request
    def no_store_for_private_pages(response):
        # Pages that depend on the logged-in user should never sit in a shared cache.
        if response.mimetype == "text/html":
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(_e):
        return render_template("errors/413.html"), 413

    @app.errorhandler(429)
    def too_many(_e):
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return render_template("errors/500.html"), 500
