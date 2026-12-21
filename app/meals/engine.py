"""The Meals engine.

It answers three questions for a person's dietary profile:
  1. Can this recipe be made safely for them, and what has to change?
  2. How should the recipe read after those changes?
  3. Which recipes should we suggest right now?

Safety rules live in code (not in an AI model) and work on ingredients, so a recipe can
never claim to be "halal" or "nut free" by mistake.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field

ALLERGENS = ("milk", "egg", "peanut", "tree_nut", "gluten", "soy", "fish", "shellfish", "sesame")
ALLERGEN_LABELS = {
    "milk": "milk",
    "egg": "egg",
    "peanut": "peanuts",
    "tree_nut": "tree nuts",
    "gluten": "gluten (wheat, barley or rye)",
    "soy": "soy",
    "fish": "fish",
    "shellfish": "shellfish",
    "sesame": "sesame",
}
MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack", "dessert")
MOODS = ("tired", "stressed", "happy", "celebrating", "low", "lazy", "energetic")
NON_VEGETARIAN_KINDS = {"meat", "fish", "shellfish"}

MAX_SWAPS = 2      # more real swaps than this and it is a different dish (minor swaps are free)
MAX_CHANGES = 5    # every swap and omission together


@dataclass(frozen=True)
class Profile:
    halal: bool = False
    vegetarian: bool = False
    allergies: frozenset = frozenset()
    dislikes: frozenset = frozenset()  # ingredient slugs the person wants to avoid
    strict_allergies: bool = False     # hide every recipe that needs an allergy-related change


@dataclass(frozen=True)
class Filters:
    meal_type: str | None = None
    max_minutes: int | None = None
    cuisine: str | None = None
    mood: str | None = None


@dataclass
class Change:
    action: str                  # "swap" or "omit"
    original: object             # Ingredient
    replacement: object | None   # Ingredient (swap only)
    reasons: list
    big: bool                    # True when a core ingredient is swapped
    minor: bool = False          # a swap that barely changes the dish
    note: str = ""
    quantity: float | None = None
    unit: str | None = None


@dataclass
class Notice:
    kind: str       # "halal_check"
    ingredient: str
    text: str


@dataclass
class Line:
    slug: str
    name: str
    quantity: float | None
    unit: str
    prep: str
    role: str
    staple: bool
    status: str          # "ok" or "swapped"
    original_name: str | None = None
    note: str = ""


@dataclass
class Evaluation:
    recipe: object
    status: str                   # "fine", "adjusted" or "blocked"
    changes: list = field(default_factory=list)
    notices: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    blocked_reason: str = ""
    omitted: set = field(default_factory=set)       # recipe-ingredient slugs left out
    replaced: dict = field(default_factory=dict)    # original slug -> replacement name

    @property
    def usable(self) -> bool:
        return self.status != "blocked"


# ------------------------------------------------------------------ rules ----
def conflicts(ingredient, profile: Profile) -> list:
    """Hard conflicts between one ingredient and a profile, as (kind, text) pairs."""
    found = []
    for allergen in ingredient.allergens or []:
        if allergen in profile.allergies:
            label = ALLERGEN_LABELS.get(allergen, allergen)
            found.append(("allergy", f"is {label}" if ingredient.name == label else f"contains {label}"))
    if profile.halal and ingredient.halal_status == "haram":
        found.append(("halal", "is not halal"))
    if profile.vegetarian and ingredient.kind in NON_VEGETARIAN_KINDS:
        found.append(("vegetarian", "is not vegetarian"))
    if ingredient.slug in profile.dislikes:
        found.append(("dislike", "is on your avoid list"))
    return found


def _add_notice(ingredient, profile: Profile, notices: list) -> None:
    if profile.halal and ingredient.halal_status == "check":
        if all(n.ingredient != ingredient.name for n in notices):
            notices.append(Notice("halal_check", ingredient.name, ingredient.note))


def _pick_substitute(recipe_ingredient, profile: Profile):
    for sub in recipe_ingredient.substitutions:
        if not conflicts(sub.substitute, profile):
            return sub
    return None


def _blocked(recipe, reason: str) -> Evaluation:
    return Evaluation(recipe=recipe, status="blocked", blocked_reason=reason)


def evaluate_recipe(recipe, profile: Profile) -> Evaluation:
    changes, notices, lines = [], [], []
    omitted, replaced = set(), {}

    for ri in sorted(recipe.ingredients, key=lambda r: r.position):
        ing = ri.ingredient
        found = conflicts(ing, profile)

        if not found:
            _add_notice(ing, profile, notices)
            lines.append(Line(ing.slug, ing.name, ri.quantity, ri.unit, ri.prep, ri.role,
                              bool(ing.is_staple), "ok", note=ri.note))
            continue

        if profile.strict_allergies and any(kind == "allergy" for kind, _ in found):
            return _blocked(recipe, f"{ing.name} {found[0][1]}, and strict allergy mode is on")

        reasons = [f"{ing.name} {text}" for _, text in found]
        sub = _pick_substitute(ri, profile)  # swapping is always preferred to leaving out

        if sub is not None:
            quantity = sub.quantity if sub.quantity is not None else ri.quantity
            unit = sub.unit or ri.unit
            changes.append(Change("swap", ing, sub.substitute, reasons, ri.role == "core",
                                  bool(sub.minor), sub.note, quantity, unit))
            replaced[ing.slug] = sub.substitute.name
            _add_notice(sub.substitute, profile, notices)
            lines.append(Line(sub.substitute.slug, sub.substitute.name, quantity, unit, ri.prep,
                              ri.role, bool(sub.substitute.is_staple), "swapped",
                              original_name=ing.name, note=sub.note))
        elif ri.role == "optional":
            changes.append(Change("omit", ing, None, reasons, False, False, ri.note))
            omitted.add(ing.slug)
        else:
            return _blocked(recipe, f"{ing.name} {found[0][1]} and can't be replaced in this recipe")

    real_swaps = sum(1 for c in changes if c.action == "swap" and not c.minor)
    if real_swaps > MAX_SWAPS or len(changes) > MAX_CHANGES:
        return _blocked(recipe, "it would need too many changes to stay the same dish")

    return Evaluation(recipe=recipe, status="adjusted" if changes else "fine", changes=changes,
                      notices=notices, lines=lines, omitted=omitted, replaced=replaced)


# ------------------------------------------------------------- rendering ----
_TOKEN = re.compile(r"\[\[([a-z0-9-]+)\]\]")


def render_steps(recipe, evaluation: Evaluation) -> list:
    """Steps with ingredient names filled in for the person's version of the recipe."""
    names = {ri.ingredient.slug: ri.ingredient.name for ri in recipe.ingredients}
    names.update(evaluation.replaced)
    out = []
    for step in recipe.steps:
        only_if = step.get("only_if")
        if only_if:
            if only_if.startswith("!"):          # "!x": only when ingredient x has been left out
                if only_if[1:] not in evaluation.omitted:
                    continue
            elif only_if in evaluation.omitted:  # "x": skipped when ingredient x has been left out
                continue
        text = _TOKEN.sub(lambda m: names.get(m.group(1), m.group(1)), step["text"])
        out.append({"text": text[:1].upper() + text[1:], "timer": step.get("timer")})
    return out


_PLURALS = {"clove": "cloves", "slice": "slices", "stalk": "stalks", "sprig": "sprigs", "can": "cans",
            "bunch": "bunches", "handful": "handfuls", "pinch": "pinches"}


def format_amount(quantity, unit: str, factor: float = 1.0) -> str:
    """'5 cloves', '1.5 tsp', '2' (for whole items) or 'to taste'."""
    if quantity is None:
        return unit
    value = quantity * factor
    if abs(value - round(value)) < 0.05:
        shown = str(int(round(value)))
    else:
        shown = f"{value:.2f}".rstrip("0").rstrip(".")
    if unit == "pcs":
        return shown
    if unit in _PLURALS and value > 1.05:
        unit = _PLURALS[unit]
    return f"{shown} {unit}"


# ------------------------------------------------------------ suggesting ----
@dataclass
class Suggestion:
    recipe: object
    evaluation: Evaluation
    score: float
    missing: list = field(default_factory=list)


def suggest(recipes, profile: Profile, filters: Filters, *, pantry=None, assume_staples=True,
            max_missing=2, favorites=frozenset(), recent=frozenset(), count=3, rng=None) -> list:
    """Return up to `count` suggestions: the first is the main pick, the rest are alternatives."""
    rng = rng or random
    candidates = []
    for recipe in recipes:
        if recipe.is_active is False:
            continue
        if filters.meal_type and filters.meal_type not in (recipe.meal_types or []):
            continue
        if filters.cuisine and recipe.cuisine != filters.cuisine:
            continue
        if filters.max_minutes is not None and recipe.total_minutes > filters.max_minutes:
            continue

        evaluation = evaluate_recipe(recipe, profile)
        if not evaluation.usable:
            continue

        missing, ratio = [], 1.0
        if pantry is not None:
            have = set(pantry)
            needed = [ln for ln in evaluation.lines
                      if ln.role != "optional" and not (assume_staples and ln.staple)]
            missing = [ln.name for ln in needed if ln.slug not in have]
            if len(missing) > max_missing:
                continue
            ratio = 1 - len(missing) / len(needed) if needed else 1.0

        score = 2.0 if evaluation.status == "fine" else 0.5
        score -= sum(1.0 for c in evaluation.changes if c.big)
        if filters.mood and filters.mood in (recipe.moods or []):
            score += 3.0
        if pantry is not None:
            score += 6.0 * ratio
        if recipe.slug in favorites:
            score += 2.0
        if recipe.slug in recent:
            score -= 6.0
        candidates.append(Suggestion(recipe, evaluation, score, missing))

    if not candidates:
        return []

    candidates.sort(key=lambda s: s.score, reverse=True)
    pool = candidates[: max(count * 3, 8)]
    top = pool[0].score
    # Normally keep some variety. In pantry mode the person wants what they can cook now.
    spread = 0.5 if pantry is not None else 1.5
    chosen = []
    while pool and len(chosen) < count:
        weights = [math.exp((s.score - top) / spread) for s in pool]
        pick = rng.choices(pool, weights=weights, k=1)[0]
        chosen.append(pick)
        pool.remove(pick)
    return chosen
