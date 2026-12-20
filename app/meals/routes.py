import re
from dataclasses import replace
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload, selectinload

from ..auth.routes import _is_safe_next
from .engine import (ALLERGEN_LABELS, ALLERGENS, MEAL_TYPES, MOODS, Filters, Profile, evaluate_recipe,
                     format_amount, render_steps, suggest)
from .models import Recipe, RecipeIngredient, Substitution
from .profile import (ProfileMissing, ProfileUnreadable, load_profile, profile_data, save_profile)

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


@bp.app_template_filter("duration")
def duration(minutes):
    """35 -> '35 min', 95 -> '1 h 35 min', 360 -> '6 h'."""
    minutes = int(minutes or 0)
    if minutes < 60:
        return f"{minutes} min"
    hours, rest = divmod(minutes, 60)
    return f"{hours} h" + (f" {rest} min" if rest else "")


def needs_profile(view):
    """Suggestions are only made once we know the person's dietary needs (even if they are 'none')."""
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        try:
            profile_data(current_user)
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


def _recipe_query():
    return Recipe.query.options(
        selectinload(Recipe.ingredients).options(
            joinedload(RecipeIngredient.ingredient),
            selectinload(RecipeIngredient.substitutions).joinedload(Substitution.substitute),
        )
    )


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
    return [s for s in form.get("seen", "").split(",") if SLUG.match(s)][:60]


def _relaxed_levels(filters: Filters) -> list:
    """The exact request first, then progressively looser versions of it.
    Order: drop the cuisine, widen the time, then drop the meal type.
    Dietary needs are never loosened."""
    levels = [filters]
    current = filters
    if current.cuisine:
        current = replace(current, cuisine=None)
        levels.append(current)
    if current.max_minutes:
        for wider in [t for t in TIME_CHOICES if t > current.max_minutes] + [None]:
            current = replace(current, max_minutes=wider)
            levels.append(current)
    if current.meal_type:
        current = replace(current, meal_type=None)
        levels.append(current)
    return levels


def suggest_with_fallback(candidates, profile, filters: Filters, count: int = 3) -> list:
    """Best exact matches first, then close matches, until we have `count` meals."""
    chosen, taken = [], set()
    for level in _relaxed_levels(filters):
        remaining = [r for r in candidates if r.slug not in taken]
        for s in suggest(remaining, profile, level, count=count - len(chosen)):
            chosen.append(s)
            taken.add(s.recipe.slug)
        if len(chosen) >= count:
            break
    return chosen


def _mismatches(recipe, filters: Filters) -> list:
    """How a close match differs from what the person asked for."""
    notes = []
    if filters.cuisine and recipe.cuisine != filters.cuisine:
        notes.append(f"Not {CUISINE_LABELS[filters.cuisine]}")
    if filters.max_minutes and recipe.total_minutes > filters.max_minutes:
        notes.append(f"Takes {duration(recipe.total_minutes)}")
    if filters.meal_type and filters.meal_type not in (recipe.meal_types or []):
        notes.append(f"Not usually a {filters.meal_type}")
    return notes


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
@login_required
def home():
    try:
        profile_data(current_user)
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
@needs_profile
def pick():
    filters = _filters_from_form(request.form)
    seen = _seen_from_form(request.form)
    profile = load_profile(current_user)

    all_recipes = _recipe_query().all()
    candidates = [r for r in all_recipes if r.slug not in seen]
    suggestions = suggest_with_fallback(candidates, profile, filters, count=3)
    shown = seen + [s.recipe.slug for s in suggestions]

    cards = [{
        "recipe": s.recipe,
        "status": s.evaluation.status,
        "changes": _describe_changes(s.evaluation),
        "notices": s.evaluation.notices,
        "close": _mismatches(s.recipe, filters),
    } for s in suggestions]
    exact = sum(1 for c in cards if not c["close"])
    return render_template(
        "meals/result.html", active_page="meals", cards=cards, filters=filters, seen=",".join(shown[-60:]),
        cuisine_labels=CUISINE_LABELS, exact=exact, library_empty=not all_recipes,
        mood_label=MOOD_LABELS.get(filters.mood), cuisine_label=CUISINE_LABELS.get(filters.cuisine),
        ran_out=bool(seen) and not cards,
    )


@bp.route("/recipe/<slug>")
@needs_profile
def recipe(slug):
    if not SLUG.match(slug):
        abort(404)
    recipe = _recipe_query().filter_by(slug=slug, is_active=True).first_or_404()
    profile = load_profile(current_user)
    evaluation = evaluate_recipe(recipe, profile)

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
        blocked_reason=_upper_first(evaluation.blocked_reason),
    )


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    unreadable = False
    try:
        current = profile_data(current_user)
        exists = True
    except ProfileMissing:
        current, exists = {"halal": False, "vegetarian": False, "strict_allergies": False, "allergies": []}, False
    except ProfileUnreadable:
        current, exists, unreadable = {"halal": False, "vegetarian": False, "strict_allergies": False,
                                       "allergies": []}, True, True

    if request.method == "POST":
        save_profile(
            current_user,
            halal=request.form.get("halal") == "on",
            vegetarian=request.form.get("vegetarian") == "on",
            strict_allergies=request.form.get("strict_allergies") == "on",
            allergies=[a for a in request.form.getlist("allergies") if a in ALLERGENS],
        )
        flash("Saved. We'll use this for every suggestion.", "success")
        target = request.args.get("next", "")
        return redirect(target if _is_safe_next(target) else url_for("meals.home"))

    return render_template(
        "meals/profile.html", active_page="meals", current=current, exists=exists, unreadable=unreadable,
        allergens=[(a, ALLERGEN_LABELS[a]) for a in ALLERGENS],
    )
