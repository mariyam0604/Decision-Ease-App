"""The words in our emails, kept short and plain."""
import os

from flask import current_app, request, url_for

from .. import mailer
from .tokens import make_reset_token, make_verify_token


def _base_url() -> str:
    """Links in emails must point at OUR site. A forged Host header must never be able to change that."""
    configured = current_app.config.get("APP_BASE_URL")
    if configured:
        return configured
    render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()  # set by Render itself
    if render_host:
        return f"https://{render_host}"
    return request.host_url.rstrip("/")


def _link(endpoint: str, token: str) -> str:
    return _base_url() + url_for(endpoint, token=token)


def send_verification(user) -> bool:
    link = _link("auth.verify_email", make_verify_token(user))
    text = (f"Hi {user.display_name},\n\n"
            f"Please confirm your email address so you can always get back into Decision Ease:\n{link}\n\n"
            "The link works for 48 hours. If you didn't create an account, you can ignore this email.\n")
    return mailer.send(user.email, "Confirm your email for Decision Ease", text, _html(
        f"Hi {user.display_name},", "Please confirm your email address so you can always get back into Decision Ease.",
        link, "Confirm my email", "The link works for 48 hours. If you didn't create an account, you can ignore this email."))


def send_password_reset(user) -> bool:
    link = _link("auth.reset_password", make_reset_token(user))
    text = (f"Hi {user.display_name},\n\n"
            f"Someone asked to reset the password for your Decision Ease account. To choose a new one:\n{link}\n\n"
            "The link works once and lasts 1 hour. If this wasn't you, ignore this email. "
            "Your password stays the same.\n")
    return mailer.send(user.email, "Reset your Decision Ease password", text, _html(
        f"Hi {user.display_name},", "Someone asked to reset the password for your Decision Ease account.",
        link, "Choose a new password",
        "The link works once and lasts 1 hour. If this wasn't you, ignore this email. Your password stays the same."))


def _esc(value: str) -> str:
    return (value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _html(greeting, line, link, button, footer) -> str:
    return (f'<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#292D2B">'
            f'<p>{_esc(greeting)}</p><p>{_esc(line)}</p>'
            f'<p><a href="{_esc(link)}" style="display:inline-block;padding:12px 22px;background:#00515A;'
            f'color:#fff;border-radius:8px;text-decoration:none;font-weight:bold">{_esc(button)}</a></p>'
            f'<p style="font-size:13px;color:#777873">{_esc(footer)}</p></div>')
