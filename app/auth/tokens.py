"""Signed, expiring links for email verification and password reset.

Tokens are signed with SECRET_KEY (nothing is stored in the database) and each purpose has its own salt,
so a verification link can never be used as a reset link.
  verify: tied to the email address, so changing the address kills old links. Lasts 48 hours.
  reset:  tied to the account's `auth_version`, which changes whenever the password does, so a reset
          link works exactly once. Lasts 1 hour.
"""
from flask import current_app
from itsdangerous import BadData, URLSafeTimedSerializer

from ..extensions import db
from ..models import User

VERIFY_MAX_AGE = 48 * 3600
RESET_MAX_AGE = 3600


def _serializer(salt: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=salt)


def make_verify_token(user: User) -> str:
    return _serializer("verify-email").dumps({"u": user.id, "e": user.email})


def make_reset_token(user: User) -> str:
    return _serializer("reset-password").dumps({"u": user.id, "v": user.auth_version})


def read_verify_token(token: str, max_age: int = VERIFY_MAX_AGE):
    try:
        data = _serializer("verify-email").loads(token, max_age=max_age)
        user = db.session.get(User, int(data["u"]))
    except (BadData, KeyError, TypeError, ValueError):
        return None
    return user if user is not None and user.email == data.get("e") else None


def read_reset_token(token: str, max_age: int = RESET_MAX_AGE):
    try:
        data = _serializer("reset-password").loads(token, max_age=max_age)
        user = db.session.get(User, int(data["u"]))
    except (BadData, KeyError, TypeError, ValueError):
        return None
    return user if user is not None and user.auth_version == data.get("v") else None
