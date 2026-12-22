from urllib.parse import urljoin, urlparse

from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from datetime import datetime, timezone

from .. import guest, mailer
from ..extensions import db, limiter
from ..models import User
from . import bp
from .emails import send_password_reset, send_verification
from .forms import ChangePasswordForm, ForgotPasswordForm, LoginForm, RegisterForm, ResetPasswordForm
from .tokens import read_reset_token, read_verify_token


@bp.app_context_processor
def mail_status():
    """Templates use this to decide whether to show the 'confirm your email' banner and reset links."""
    return {"email_features_on": mailer.enabled()}


def _email_key() -> str:
    """Rate-limit key for the 'forgot password' form: one email address, however many devices ask."""
    return "email:" + (request.form.get("email") or "").strip().lower()[:254]


def _is_safe_next(target: str) -> bool:
    """Only allow redirects back to this same site (prevents open-redirect attacks)."""
    if not target:
        return False
    ref = urlparse(request.host_url)
    test = urlparse(urljoin(request.host_url, target))
    return test.scheme in ("http", "https") and ref.netloc == test.netloc


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("That email already has an account. Try logging in.")
        else:
            user = User(email=email, display_name=form.display_name.data.strip())
            user.set_password(form.password.data)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                form.email.errors.append("That email already has an account. Try logging in.")
            else:
                carried = guest.take_all()  # what they chose before signing up, so it isn't lost
                session.clear()
                login_user(user)
                try:
                    guest.apply_to(user, carried)
                except Exception:  # never let a leftover guest choice block a new account
                    db.session.rollback()
                if mailer.enabled():
                    send_verification(user)
                    flash(f"Welcome, {user.display_name}. Your account is ready. "
                          "We've emailed you a link to confirm your address.", "success")
                else:
                    flash(f"Welcome, {user.display_name}. Your account is ready.", "success")
                target = request.args.get("next", "")
                return redirect(target if _is_safe_next(target) else url_for("main.home"))
    return render_template("auth/register.html", form=form, active_page="account")


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("8 per minute; 40 per hour", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user is not None:
            valid = user.check_password(form.password.data)
        else:
            User.fake_check(form.password.data)
            valid = False
        if valid:
            session.clear()  # fresh session on login
            login_user(user, remember=form.remember.data)
            target = request.args.get("next", "")
            return redirect(target if _is_safe_next(target) else url_for("main.home"))
        # Same message for "no such email" and "wrong password".
        flash("That email and password don't match. Please try again.", "error")
    return render_template("auth/login.html", form=form, active_page="account")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    # Clear the session first. logout_user() then marks the "keep me logged in" cookie for deletion;
    # clearing afterwards would erase that mark and the browser would log the person straight back in.
    session.clear()
    logout_user()
    flash("You're logged out. See you soon.", "info")
    return redirect(url_for("main.home"))


# ------------------------------------------------------- password reset ----
FORGOT_REPLY = ("If there's an account for that email, we've sent a link to reset the password. "
                "It works once and lasts 1 hour. Check your spam folder too.")


@bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
@limiter.limit("3 per hour", methods=["POST"], key_func=_email_key)
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("main.account"))
    form = ForgotPasswordForm()
    sent = False
    if form.validate_on_submit():
        if mailer.enabled():
            user = User.query.filter_by(email=form.email.data.strip().lower()).first()
            if user is not None:
                send_password_reset(user)
            # Same answer whether or not the address has an account, so nobody can use this form
            # to find out who is registered.
            sent = True
        else:
            flash("Password reset by email isn't switched on for this site yet.", "error")
    return render_template("auth/forgot.html", form=form, sent=sent, reply=FORGOT_REPLY,
                           email_on=mailer.enabled(), active_page="account")


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
@limiter.limit("20 per hour", methods=["POST"])
def reset_password(token):
    user = read_reset_token(token)
    if user is None:
        return render_template("auth/reset_invalid.html", active_page="account"), 400
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.change_password(form.password.data)
        if not user.email_verified:
            user.email_verified_at = datetime.now(timezone.utc)  # they proved they own the address
        db.session.commit()
        logout_user()
        session.clear()
        flash("Your password is changed. Log in with the new one. Any other devices were logged out.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", form=form, active_page="account")


@bp.route("/account/password", methods=["POST"])
@login_required
@limiter.limit("6 per hour")
def change_password():
    form = ChangePasswordForm()
    user = current_user._get_current_object()
    if form.validate_on_submit():
        if not user.check_password(form.current.data):
            flash("That isn't your current password, so nothing was changed.", "error")
        else:
            user.change_password(form.password.data)
            db.session.commit()
            session.clear()
            login_user(user)  # keep this device logged in; every other session ends
            flash("Password changed. Other devices were logged out.", "success")
    else:
        for errors in form.errors.values():
            flash(errors[0], "error")
    return redirect(url_for("main.account"))


# -------------------------------------------------- email verification ----
@bp.route("/verify/<token>")
def verify_email(token):
    user = read_verify_token(token)
    if user is None:
        flash("That confirmation link has expired or isn't valid. Log in and ask for a new one.", "error")
        return redirect(url_for("main.account" if current_user.is_authenticated else "auth.login"))
    if not user.email_verified:
        user.email_verified_at = datetime.now(timezone.utc)
        db.session.commit()
    flash("Thanks, your email is confirmed.", "success")
    return redirect(url_for("main.home"))


@bp.route("/resend-verification", methods=["POST"])
@login_required
@limiter.limit("3 per hour")
def resend_verification():
    if current_user.email_verified:
        flash("Your email is already confirmed.", "info")
    elif not mailer.enabled():
        flash("Email isn't switched on for this site yet.", "error")
    else:
        send_verification(current_user._get_current_object())
        flash("We've sent a new confirmation link. Check your spam folder too.", "success")
    return redirect(url_for("main.account"))
