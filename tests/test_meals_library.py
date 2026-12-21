"""The in-memory recipe library must behave exactly like reading from the database."""
import itertools

import pytest
from sqlalchemy import event

from app.extensions import db
from app.meals import seed
from app.meals.engine import ALLERGENS, Profile, evaluate_recipe, render_steps
from app.meals.library import library
from app.meals.models import Recipe


@pytest.fixture()
def loaded(app):
    seed.seed_database()
    return app


PROFILES = [Profile(), Profile(halal=True), Profile(vegetarian=True), Profile(halal=True, strict_allergies=True)] + [
    Profile(allergies=frozenset(c)) for c in itertools.combinations(ALLERGENS, 1)
] + [Profile(halal=True, allergies=frozenset({"milk", "gluten", "peanut"}))]


def test_snapshots_give_exactly_the_same_answers_as_database_objects(loaded):
    orm = {r.slug: r for r in Recipe.query.all()}
    snaps = library().recipes()
    assert len(snaps) == len(orm)
    for snap in snaps:
        for profile in PROFILES:
            a, b = evaluate_recipe(orm[snap.slug], profile), evaluate_recipe(snap, profile)
            assert (a.status, [c.action for c in a.changes], [ln.slug for ln in a.lines]) == \
                   (b.status, [c.action for c in b.changes], [ln.slug for ln in b.lines]), (snap.slug, profile)
            if a.usable:
                assert render_steps(orm[snap.slug], a) == render_steps(snap, b)


def test_second_read_uses_no_database_queries_until_cleared(loaded):
    queries = []
    event.listen(db.engine, "before_cursor_execute", lambda *a, **k: queries.append(1))
    lib = library()
    lib.clear()
    lib.recipes()
    first = len(queries)
    lib.recipes(); lib.get("kheer"); lib.recipes()
    assert first > 0 and len(queries) == first
    lib.clear(); lib.recipes()
    assert len(queries) > first


def test_snapshots_cannot_be_changed_by_accident(loaded):
    snap = library().get("kheer")
    with pytest.raises(Exception):
        snap.title = "hacked"
    assert isinstance(snap.ingredients, tuple)


def test_seeding_new_data_refreshes_the_library(loaded, monkeypatch):
    assert library().get("kheer").title.startswith("Kheer")
    edited = [dict(r, title="Kheer (edited)") if r["slug"] == "kheer" else r for r in seed.load_recipes()]
    monkeypatch.setattr(seed, "load_recipes", lambda: edited)
    seed.seed_database()
    assert library().get("kheer").title == "Kheer (edited)"


def test_unknown_recipe_is_none_not_an_error(loaded):
    assert library().get("no-such-recipe") is None
