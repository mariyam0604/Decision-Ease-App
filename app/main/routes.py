import json

from flask import (
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    send_from_directory,
    session,
    url_for,
)
from flask_login import current_user, login_required, logout_user

from ..auth.forms import DeleteAccountForm
from ..extensions import db, limiter
from . import bp

MODULES = {
    "meals": {
        "name": "Meals",
        "emoji": "🍽️",
        "kicker": "NEXT TO ARRIVE",
        "description": "Find something delicious without spending forever deciding.",
        "status": "Being built right now",
        "details": "Tell us your time, mood, halal and allergy needs, and what's in your kitchen. We'll suggest a meal.",
    },
    "tasks": {
        "name": "Tasks",
        "emoji": "✓",
        "kicker": "COMING AFTER MEALS",
        "description": "Choose what matters next and make progress at your pace.",
        "status": "Coming soon",
        "details": "An Eisenhower matrix that sorts your tasks for you, with reminders and calendar export.",
    },
    "wardrobe": {
        "name": "Wardrobe",
        "emoji": "👗",
        "kicker": "COMING LAST",
        "description": "Put together an outfit that feels right for your day.",
        "status": "Coming soon",
        "details": "Add the clothes you own and get outfits for the weather, the occasion and your mood.",
    },
}


@bp.route("/")
def home():
    return render_template("index.html", active_page="home")


@bp.route("/<any(meals,tasks,wardrobe):module>")
@login_required
def module(module):
    info = MODULES[module]
    return render_template("module.html", active_page=module, info=info)


# ---------------------------------------------------------------- account ----
@bp.route("/account")
@login_required
def account():
    return render_template("account.html", active_page="account", form=DeleteAccountForm())


@bp.route("/account/export")
@login_required
def export_data():
    payload = json.dumps(current_user.export_data(), indent=2)
    return Response(
        payload,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=decision-ease-my-data.json"},
    )


@bp.route("/account/delete", methods=["POST"])
@login_required
@limiter.limit("5 per hour")
def delete_account():
    form = DeleteAccountForm()
    if form.validate_on_submit() and current_user.check_password(form.password.data):
        user = current_user._get_current_object()
        logout_user()
        session.clear()
        db.session.delete(user)
        db.session.commit()
        flash("Your account and all its data have been deleted.", "info")
        return redirect(url_for("main.home"))
    flash("That password isn't right, so nothing was deleted.", "error")
    return redirect(url_for("main.account"))


# -------------------------------------------------------------------- PWA ----
@bp.route("/manifest.webmanifest")
def manifest():
    return send_from_directory(
        current_app.static_folder, "manifest.webmanifest", mimetype="application/manifest+json"
    )


@bp.route("/sw.js")
def service_worker():
    # Served from the site root so it can control every page.
    response = send_from_directory(current_app.static_folder, "js/sw.js", mimetype="text/javascript")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


@bp.route("/offline")
def offline():
    return render_template("offline.html")


@bp.route("/healthz")
@limiter.exempt
def healthz():
    return {"status": "ok"}
