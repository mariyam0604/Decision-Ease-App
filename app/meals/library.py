"""An in-memory copy of the recipe library.

Reading every recipe (and its ingredients and substitutions) from the database on each click is fine for
50 recipes but slow for 1,000. The library keeps one immutable snapshot per server process and refreshes it
every few minutes. The recipes only change when we deploy, and a deploy restarts the server anyway.
"""
import threading
import time
from dataclasses import dataclass

from sqlalchemy.orm import joinedload, selectinload

from .models import Recipe, RecipeIngredient, Substitution


@dataclass(frozen=True)
class SIngredient:
    slug: str
    name: str
    kind: str
    halal_status: str
    note: str
    allergens: tuple
    is_staple: bool


@dataclass(frozen=True)
class SSubstitution:
    substitute: SIngredient
    quantity: object
    unit: object
    note: str
    minor: bool
    position: int


@dataclass(frozen=True)
class SRecipeIngredient:
    ingredient: SIngredient
    quantity: object
    unit: str
    prep: str
    role: str
    note: str
    position: int
    substitutions: tuple


@dataclass(frozen=True)
class SRecipe:
    slug: str
    title: str
    cuisine: str
    meal_types: tuple
    description: str
    servings: int
    prep_minutes: int
    cook_minutes: int
    wait_minutes: int
    effort: int
    spice: int
    budget: int
    moods: tuple
    steps: tuple
    tips: str
    tested_status: str
    is_active: bool
    ingredients: tuple

    @property
    def total_minutes(self) -> int:
        return self.prep_minutes + self.cook_minutes + self.wait_minutes


def _snapshot_ingredient(obj, memo: dict) -> SIngredient:
    if obj.slug not in memo:
        memo[obj.slug] = SIngredient(obj.slug, obj.name, obj.kind, obj.halal_status, obj.note or "",
                                     tuple(obj.allergens or ()), bool(obj.is_staple))
    return memo[obj.slug]


def build_snapshot() -> tuple:
    """Read all active recipes from the database into immutable objects."""
    rows = Recipe.query.filter_by(is_active=True).options(
        selectinload(Recipe.ingredients).options(
            joinedload(RecipeIngredient.ingredient),
            selectinload(RecipeIngredient.substitutions).joinedload(Substitution.substitute),
        )
    ).order_by(Recipe.slug).all()
    memo: dict = {}
    out = []
    for r in rows:
        lines = tuple(
            SRecipeIngredient(
                _snapshot_ingredient(ri.ingredient, memo), ri.quantity, ri.unit, ri.prep or "", ri.role,
                ri.note or "", ri.position,
                tuple(SSubstitution(_snapshot_ingredient(s.substitute, memo), s.quantity, s.unit,
                                    s.note or "", bool(s.minor), s.position)
                      for s in ri.substitutions))
            for ri in r.ingredients)
        out.append(SRecipe(
            r.slug, r.title, r.cuisine, tuple(r.meal_types or ()), r.description, r.servings,
            r.prep_minutes, r.cook_minutes, r.wait_minutes, r.effort, r.spice, r.budget,
            tuple(r.moods or ()), tuple(dict(s) for s in (r.steps or ())), r.tips or "",
            r.tested_status, True, lines))
    return tuple(out)


class Library:
    def __init__(self, ttl_seconds: int = 300):
        self.ttl = ttl_seconds
        self._lock = threading.Lock()
        self._loaded_at = 0.0
        self._recipes: tuple = ()
        self._by_slug: dict = {}

    def clear(self) -> None:
        with self._lock:
            self._loaded_at = 0.0

    def _fresh(self) -> bool:
        return self._loaded_at and (time.monotonic() - self._loaded_at) < self.ttl

    def recipes(self) -> tuple:
        if not self._fresh():
            with self._lock:
                if not self._fresh():
                    self._recipes = build_snapshot()
                    self._by_slug = {r.slug: r for r in self._recipes}
                    self._loaded_at = time.monotonic()
        return self._recipes

    def get(self, slug: str):
        self.recipes()
        return self._by_slug.get(slug)


def init_app(app) -> None:
    app.extensions["meal_library"] = Library(app.config.get("MEAL_LIBRARY_TTL", 300))


def library() -> Library:
    from flask import current_app
    return current_app.extensions["meal_library"]
