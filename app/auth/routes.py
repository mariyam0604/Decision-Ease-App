from urllib.parse import urljoin, urlparse

from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db, limiter
from ..models import User
from . import bp
from .forms import LoginForm, RegisterForm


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
                session.clear()
                login_user(user)
                flash(f"Welcome, {user.display_name}. Your account is ready.", "success")
                return redirect(url_for("main.home"))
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
    logout_user()
    session.clear()
    flash("You're logged out. See you soon.", "info")
    return redirect(url_for("main.home"))
