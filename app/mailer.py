"""Sending email (password reset links, email verification).

Backends:
  brevo    the real thing, over HTTPS (Render's free plan blocks SMTP ports, so no SMTP here)
  console  development only: the email is printed in the terminal, so you can click the link
  memory   tests: emails are collected in app.extensions["mail_outbox"]
  none     nothing configured: the app works, but anything that needs email says so plainly

The API key is never logged, and neither is the content of a message.
"""
import json
import threading
import urllib.error
import urllib.request

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def init_app(app) -> None:
    configured = (app.config.get("MAIL_BACKEND") or "").strip()
    if configured:
        backend = configured
    elif app.config.get("BREVO_API_KEY") and app.config.get("MAIL_FROM_EMAIL"):
        backend = "brevo"
    elif app.config.get("DEBUG"):
        backend = "console"
    else:
        backend = "none"
    app.extensions["mail_backend"] = backend
    app.extensions["mail_outbox"] = []


def backend(app=None) -> str:
    from flask import current_app
    return (app or current_app).extensions["mail_backend"]


def enabled(app=None) -> bool:
    """True when the app can really send an email (so the sign-up checks and reset flow make sense)."""
    return backend(app) != "none"


def outbox(app=None) -> list:
    from flask import current_app
    return (app or current_app).extensions["mail_outbox"]


def send(to: str, subject: str, text: str, html: str | None = None) -> bool:
    """Hand a message to the provider. True means 'accepted for sending', not 'delivered'."""
    from flask import current_app
    app = current_app._get_current_object()
    kind = backend(app)
    if kind == "none":
        return False
    if kind == "memory":
        app.extensions["mail_outbox"].append({"to": to, "subject": subject, "text": text, "html": html})
        return True
    if kind == "console":
        app.logger.warning("EMAIL (development only, not really sent)\nTo: %s\nSubject: %s\n\n%s", to, subject, text)
        return True
    payload = {
        "sender": {"name": app.config["MAIL_FROM_NAME"], "email": app.config["MAIL_FROM_EMAIL"]},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text,
    }
    if html:
        payload["htmlContent"] = html
    args = (app.config["BREVO_API_KEY"], payload, app.logger)
    if app.config.get("MAIL_ASYNC", True):
        threading.Thread(target=_post_to_brevo, args=args, daemon=True).start()
        return True
    return _post_to_brevo(*args)


def _post_to_brevo(api_key: str, payload: dict, logger) -> bool:
    request = urllib.request.Request(
        BREVO_URL, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"api-key": api_key, "content-type": "application/json", "accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10):
            return True
    except urllib.error.HTTPError as exc:  # the provider answered "no": log the number only
        logger.error("Email provider rejected a message (HTTP %s). Check the API key and the verified sender.", exc.code)
    except Exception as exc:  # network trouble, timeout...
        logger.error("Could not reach the email provider (%s).", type(exc).__name__)
    return False
