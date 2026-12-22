import re
from dataclasses import replace
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..auth.routes import _is_safe_next
from . import activity
from .library import library
from .engine import (ALLERGEN_LABELS, ALLERGENS, MEAL_TYPES, MOODS, Filters, Profile, evaluate_recipe,
                     format_amount, render_steps, suggest)
from ..extensions import limiter
from .profile import (ProfileMissing, ProfileUnreadable, current_profile, current_profile_data, save_current_profile)

bp = Blueprint("meals", __name__, url_prefix="/meals")

TIME_CHOICES = (15, 30, 60)
MOOD_LABELS = {
    "tired": ("😴", "Tired"), "stressed": ("😣", "Stressed"), "happy": ("😊", "Happy"),
    "celebrating": ("🎉", "Celebrating"), "low": ("😔", "Low or unwell"), "lazy": ("🛋️", "Lazy"),
    "energetic": ("⚡", "Energetic"),
}
CUISINE_LABELS = {
    "pakistani": "Pakistani", "indian": "Indian", "middle-eastern": "Middle Eastern",
    "western": "Western", "italian": "Italian", "chinese": "Chinese", "japanese": "Japanese",
    "korean": "Korean", "thai": "Thai", "mexican": "Mexican", "mediterranean": "Mediterranean",
    "french": "French",
}
SLUG = re.compile(r"^[a-z0-9-]{1,80}$")
MAX_SEEN = 1100  # recipes the page remembers having shown (about 30 KB), enough for a 1,000-recipe library


@bp.app_template_filter("duration")
def duration(minutes):
    """35 -> '35 min', 95 -> '1 h 35 min', 360 -> '6 h'."""
    minutes = int(minutes or 0)
    if minutes < 60:
        return f"{minutes} min"
    hours, rest = divmod(minutes, 60)
    return f"{hours} h" + (f" {rest} min" if rest else "")


def account_only(view):
    """Favourites and history are saved to an account, so guests are invited to make one."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Create a free account to save favourites and see what you've looked at.", "info")
            return redirect(url_for("auth.register", next=url_for("meals.home")))
        return view(*args, **kwargs)
    return wrapper


guests_limited = limiter.limit("120 per hour", methods=["POST"], exempt_when=lambda: current_user.is_authenticated)


def needs_profile(view):
    """Suggestions are only made once we know the person's dietary needs (even if they are 'none').
    This holds for guests too: they answer the question for this visit."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        try:
            current_profile_data()
        except ProfileMissing:
            flash("Before we suggest meals, tell us about any dietary needs. You can choose none.", "info")
            back = url_for("meals.home") if request.method == "POST" else request.full_path.rstrip("?")
            return redirect(url_for("meals.profile", next=back))
        except ProfileUnreadable:
            flash("We couldn't read your saved dietary needs, so please set them again. "
                  "We won't guess when allergies are involved.", "error")
            return redirect(url_for("meals.profile"))
        return view(*args, **kwargs)
    return wrapper


def _filters_from_form(form) -> Filters:
    meal = form.get("meal", "")
    mood = form.get("mood", "")
    cuisine = form.get("cuisine", "")
    try:
        minutes = int(form.get("minutes", ""))
    except ValueError:
        minutes = None
    return Filters(
        meal_type=meal if meal in MEAL_TYPES else None,
        max_minutes=minutes if minutes in TIME_CHOICES else None,
        cuisine=cuisine if cuisine in CUISINE_LABELS else None,
        mood=mood if mood in MOODS else None,
    )


def _seen_from_form(form) -> list:
    return [s for s in form.get("seen", "").split(",") if SLUG.match(s)][:MAX_SEEN]


# Time may stretch a little (about 50%) when too few meals fit, never more.
TIME_STRETCH = {15: 25, 30: 45, 60: 90}


MAX_PANTRY = 120


def _pantry_ingredients() -> list:
    """Every non-staple ingredient used by a recipe, as (slug, name), sorted by name.
    Staples (salt, oil, common spices) are assumed to be at home, so they are not asked about."""
    seen = {}
    for recipe in library().recipes():
        for line in recipe.ingredients:
            ing = line.ingredient
            if not ing.is_staple and ing.slug not in seen:
                seen[ing.slug] = ing.name
    return sorted(seen.items(), key=lambda kv: kv[1].lower())


def _have_from_form(form) -> list:
    known = {slug for slug, _ in _pantry_ingredients()}
    out = []
    for value in form.getlist("have"):
        if value in known and value not in out:
            out.append(value)
    return out[:MAX_PANTRY]


def _relaxed_levels(filters: Filters) -> list:
    """The exact request first, then the same request with a slightly longer time limit.
    Cuisine, meal type and dietary needs are never loosened."""
    levels = [filters]
    if filters.max_minutes in TIME_STRETCH:
        levels.append(replace(filters, max_minutes=TIME_STRETCH[filters.max_minutes]))
    return levels


def suggest_with_fallback(candidates, profile, filters: Filters, count: int = 3, **kwargs) -> list:
    """Best exact matches first, then slightly longer ones, until we have `count` meals."""
    chosen, taken = [], set()
    for level in _relaxed_levels(filters):
        remaining = [r for r in candidates if r.slug not in taken]
        for s in suggest(remaining, profile, level, count=count - len(chosen), **kwargs):
            chosen.append(s)
            taken.add(s.recipe.slug)
        if len(chosen) >= count:
            break
    return chosen


def _mismatches(recipe, filters: Filters) -> list:
    """How a close match differs from what the person asked for (only the time can differ)."""
    if filters.max_minutes and recipe.total_minutes > filters.max_minutes:
        return [f"Takes {duration(recipe.total_minutes)}"]
    return []


def _upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def _describe_changes(evaluation) -> list:
    out = []
    for c in evaluation.changes:
        if c.action == "swap":
            out.append(f"{_upper_first(c.reasons[0])}. Use {c.replacement.name} instead.")
        else:
            out.append(f"{_upper_first(c.reasons[0])}. Leave it out.")
    return out


# --------------------------------------------------------------- screens ----
@bp.route("", strict_slashes=False)
def home():
    try:
        current_profile_data()
        profile_state = "ok"
    except ProfileMissing:
        profile_state = "missing"
    except ProfileUnreadable:
        profile_state = "unreadable"
    return render_template(
        "meals/home.html", active_page="meals", profile_state=profile_state,
        meal_options=[(m, m.capitalize()) for m in MEAL_TYPES],
        time_options=[(t, "1 hour" if t == 60 else f"{t} min") for t in TIME_CHOICES],
        mood_options=[(m, f"{MOOD_LABELS[m][0]} {MOOD_LABELS[m][1]}") for m in MOODS],
        cuisines=sorted(CUISINE_LABELS.items(), key=lambda kv: kv[1]),
    )


@bp.route("/pick", methods=["POST"])
@guests_limited
@needs_profile
def pick():
    filters = _filters_from_form(request.form)
    seen = _seen_from_form(request.form)
    have = _have_from_form(request.form)
    profile = current_profile()

    all_recipes = library().recipes()
    candidates = [r for r in all_recipes if r.slug not in seen]
    member = current_user.is_authenticated
    extra = {"favorites": frozenset(activity.favorite_slugs(current_user)) if member else frozenset(),
             "recent": frozenset(activity.recent_slugs(current_user)) if member else frozenset()}
    if have:
        extra.update(pantry=set(have), max_missing=2)
    suggestions = suggest_with_fallback(candidates, profile, filters, count=3, **extra)
    shown = seen + [s.recipe.slug for s in suggestions]

    cards = [{
        "recipe": s.recipe,
        "status": s.evaluation.status,
        "changes": _describe_changes(s.evaluation),
        "notices": s.evaluation.notices,
        "close": _mismatches(s.recipe, filters),
        "missing": list(s.missing) if have else None,
        "favorite": s.recipe.slug in extra["favorites"],
    } for s in suggestions]
    exact = sum(1 for c in cards if not c["close"])
    return render_template(
        "meals/result.html", active_page="meals", cards=cards, filters=filters, seen=",".join(shown[-MAX_SEEN:]),
        cuisine_labels=CUISINE_LABELS, exact=exact, library_empty=not all_recipes,
        mood_label=MOOD_LABELS.get(filters.mood), cuisine_label=CUISINE_LABELS.get(filters.cuisine),
        ran_out=bool(seen) and not cards, have=have,
    )


@bp.route("/pantry")
@needs_profile
def pantry():
    return render_template(
        "meals/pantry.html", active_page="meals", ingredients=_pantry_ingredients(),
        meal_options=[(m, m.capitalize()) for m in MEAL_TYPES],
        time_options=[(t, "1 hour" if t == 60 else f"{t} min") for t in TIME_CHOICES],
        max_pantry=MAX_PANTRY,
    )


def _back_target(default_endpoint, **values):
    target = request.form.get("next", "")
    return target if _is_safe_next(target) else url_for(default_endpoint, **values)


@bp.route("/favorite/<slug>", methods=["POST"])
@account_only
@needs_profile
def favorite(slug):
    if not SLUG.match(slug) or library().get(slug) is None:
        abort(404)
    now_saved = activity.toggle_favorite(current_user, slug)
    flash("Saved to your favourites." if now_saved else "Removed from your favourites.", "success")
    return redirect(_back_target("meals.recipe", slug=slug))


def _recipe_cards(slugs, profile):
    cards = []
    for slug in slugs:
        recipe = library().get(slug)
        if recipe is None:
            continue
        evaluation = evaluate_recipe(recipe, profile)
        cards.append({"recipe": recipe, "usable": evaluation.usable,
                      "status": evaluation.status if evaluation.usable else "blocked"})
    return cards


@bp.route("/favorites")
@account_only
@needs_profile
def favorites():
    profile = current_profile()
    return render_template("meals/saved.html", active_page="meals", mode="favorites",
                           cards=_recipe_cards(activity.favorite_slugs(current_user), profile),
                           cuisine_labels=CUISINE_LABELS)


@bp.route("/history")
@account_only
@needs_profile
def history():
    profile = current_profile()
    return render_template("meals/saved.html", active_page="meals", mode="history",
                           cards=_recipe_cards(activity.recent_slugs(current_user, 50), profile),
                           cuisine_labels=CUISINE_LABELS)


@bp.route("/history/clear", methods=["POST"])
@account_only
@needs_profile
def clear_history():
    activity.clear_views(current_user)
    flash("Your recently viewed list is cleared.", "success")
    return redirect(url_for("meals.history"))


@bp.route("/recipe/<slug>")
@needs_profile
def recipe(slug):
    if not SLUG.match(slug):
        abort(404)
    recipe = library().get(slug)
    if recipe is None:
        abort(404)
    profile = current_profile()
    evaluation = evaluate_recipe(recipe, profile)
    if current_user.is_authenticated:
        if evaluation.usable:
            activity.record_view(current_user, slug)
        is_favorite = slug in set(activity.favorite_slugs(current_user))
    else:
        is_favorite = False  # guests keep nothing, so nothing is recorded or saved

    try:
        servings = int(request.args.get("servings", recipe.servings))
    except ValueError:
        servings = recipe.servings
    servings = max(1, min(servings, 12))
    factor = servings / recipe.servings

    lines = []
    for ln in evaluation.lines:
        lines.append({
            "amount": format_amount(ln.quantity, ln.unit, factor),
            "name": ln.name, "prep": ln.prep, "optional": ln.role == "optional",
            "swapped": ln.status == "swapped", "original": ln.original_name, "note": ln.note,
        })
    return render_template(
        "meals/recipe.html", active_page="meals", recipe=recipe, evaluation=evaluation,
        changes=_describe_changes(evaluation), change_notes=[c.note for c in evaluation.changes],
        lines=lines, steps=render_steps(recipe, evaluation) if evaluation.usable else [],
        servings=servings, cuisine_label=CUISINE_LABELS.get(recipe.cuisine, recipe.cuisine),
        blocked_reason=_upper_first(evaluation.blocked_reason), is_favorite=is_favorite,
    )


@bp.route("/profile", methods=["GET", "POST"])
def profile():
    unreadable = False
    try:
        current = current_profile_data()
        exists = True
    except ProfileMissing:
        current, exists = {"halal": False, "vegetarian": False, "strict_allergies": False, "allergies": []}, False
    except ProfileUnreadable:
        current, exists, unreadable = {"halal": False, "vegetarian": False, "strict_allergies": False,
                                       "allergies": []}, True, True

    if request.method == "POST":
        save_current_profile(
            halal=request.form.get("halal") == "on",
            vegetarian=request.form.get("vegetarian") == "on",
            strict_allergies=request.form.get("strict_allergies") == "on",
            allergies=[a for a in request.form.getlist("allergies") if a in ALLERGENS],
        )
        flash("Saved. We'll use this for every suggestion." if current_user.is_authenticated
              else "Saved for this visit. Create a free account and we'll remember it.", "success")
        target = request.args.get("next", "")
        return redirect(target if _is_safe_next(target) else url_for("meals.home"))

    return render_template(
        "meals/profile.html", active_page="meals", current=current, exists=exists, unreadable=unreadable,
        allergens=[(a, ALLERGEN_LABELS[a]) for a in ALLERGENS],
    )
