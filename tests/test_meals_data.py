"""Tests that run against the real recipe data, loaded into a test database."""
import itertools

import pytest

from app.extensions import db
from app.meals import seed
from app.meals.engine import ALLERGENS, Profile, conflicts, evaluate_recipe, render_steps
from app.meals.models import Ingredient, Recipe


@pytest.fixture()
def loaded(app):
    seed.seed_database()
    return {
        "recipes": Recipe.query.order_by(Recipe.slug).all(),
        "ingredients": {i.slug: i for i in Ingredient.query.all()},
    }


def test_the_recipe_data_has_no_mistakes():
    assert seed.validate(seed.parse_ingredients(), seed.load_recipes()) == []


def test_library_loads_every_recipe_and_covers_all_cuisines(loaded):
    expected = len(seed.load_recipes())
    assert len(loaded["recipes"]) == expected >= 90
    assert {r.cuisine for r in loaded["recipes"]} == seed.CUISINES - {"japanese", "korean"} | {"japanese", "korean"}


def test_seeding_twice_changes_nothing(app):
    total = len(seed.load_recipes())
    first = seed.seed_database()
    second = seed.seed_database()
    assert first["added"] == total and second["added"] == 0 and second["updated"] == 0
    assert Recipe.query.count() == total


def test_changed_recipe_data_is_updated_not_duplicated(app, monkeypatch):
    seed.seed_database()
    original = seed.load_recipes()
    edited = [dict(r) for r in original]
    edited[0] = dict(edited[0], title="Renamed on purpose")
    monkeypatch.setattr(seed, "load_recipes", lambda: edited)
    result = seed.seed_database()
    assert result["updated"] == 1 and Recipe.query.count() == len(original)
    assert Recipe.query.filter_by(slug=edited[0]["slug"]).one().title == "Renamed on purpose"


def test_every_recipe_is_fine_as_written_with_no_restrictions(loaded):
    for r in loaded["recipes"]:
        assert evaluate_recipe(r, Profile()).status == "fine", r.slug


# ----------------------------------------------------------- the safety net
PROFILES = (
    [Profile(allergies=frozenset({a})) for a in ALLERGENS]
    + [Profile(halal=True), Profile(vegetarian=True), Profile(halal=True, vegetarian=True)]
    + [Profile(allergies=frozenset(pair)) for pair in itertools.combinations(ALLERGENS, 2)]
    + [Profile(halal=True, allergies=frozenset({a})) for a in ALLERGENS]
    + [Profile(allergies=frozenset(ALLERGENS))]
)


def test_no_recipe_ever_contains_something_the_person_must_avoid(loaded):
    """The most important test. For every recipe and many profiles, whatever the engine
    says is usable must contain no ingredient that conflicts with the profile."""
    by_slug = loaded["ingredients"]
    checked = 0
    for recipe in loaded["recipes"]:
        for profile in PROFILES:
            ev = evaluate_recipe(recipe, profile)
            if not ev.usable:
                continue
            checked += 1
            for ln in ev.lines:
                assert not conflicts(by_slug[ln.slug], profile), (recipe.slug, ln.slug, profile)
            # Original ingredients that were swapped or dropped must not still be in the list.
            gone = {c.original.slug for c in ev.changes}
            assert not gone & {ln.slug for ln in ev.lines if ln.status == "ok"}
    assert checked > 2000


def test_steps_always_render_cleanly(loaded):
    for recipe in loaded["recipes"]:
        for profile in (Profile(), Profile(halal=True), Profile(allergies=frozenset({"milk", "peanut", "sesame"}))):
            ev = evaluate_recipe(recipe, profile)
            if not ev.usable:
                continue
            steps = render_steps(recipe, ev)
            assert len(steps) >= 3, recipe.slug
            for s in steps:
                assert "[[" not in s["text"] and s["text"].strip(), (recipe.slug, s)
            text = " ".join(s["text"] for s in steps).lower()
            for slug in ev.omitted:
                assert loaded["ingredients"][slug].name.lower() not in text, (recipe.slug, slug)


def test_enough_recipes_survive_for_common_diets(loaded):
    """The library must stay usable for people with common dietary needs (see coverage.py)."""
    from app.meals.coverage import DIET_MIN_SHARE
    total = len(loaded["recipes"])
    for name, profile, minimum in DIET_MIN_SHARE:
        usable = sum(1 for r in loaded["recipes"] if evaluate_recipe(r, profile).usable)
        assert usable / total >= minimum, (name, usable, total)


def test_pad_kra_pao_is_the_showcase_for_halal_swaps(loaded):
    recipe = next(r for r in loaded["recipes"] if r.slug == "pad-kra-pao")
    ev = evaluate_recipe(recipe, Profile(halal=True))
    assert ev.status == "adjusted"
    swap = next(c for c in ev.changes if c.original.slug == "pork-mince")
    assert swap.replacement.slug in {"chicken-mince", "beef-mince"}
    assert any("soy sauce" in n.ingredient for n in ev.notices)


def test_recipes_with_a_core_allergen_are_hidden_not_half_fixed(loaded):
    kheer = next(r for r in loaded["recipes"] if r.slug == "kheer")
    assert not evaluate_recipe(kheer, Profile(allergies=frozenset({"milk"}))).usable
    hummus = next(r for r in loaded["recipes"] if r.slug == "hummus")
    assert not evaluate_recipe(hummus, Profile(allergies=frozenset({"sesame"}))).usable


# ------------------------------------------------------ the data checker itself
def _good_ing():
    return seed.parse_ingredients("""
rice|rice|plant|halal||
chicken-breast|chicken breast|meat|halal||
pork-mince|pork mince|meat|haram|||Not halal.
salt|salt|plant|halal||S|
""")


def _recipe(**over):
    from app.meals.data.dsl import I, R, S
    base = dict(desc="d", serves=2, prep=5, cook=10, effort=1, spice=0, budget=1, moods=["lazy"],
                ing=[I("rice", 100, "g"), I("chicken-breast", 200, "g"), I("salt", 1, "tsp")],
                steps=[S("Cook the [[rice]]."), S("Add the [[chicken-breast]] until cooked through."), S("Serve.")])
    base.update(over)
    return R("r", "R", "thai", ["dinner"], **base)


def test_checker_accepts_good_data():
    assert seed.validate(_good_ing(), [_recipe()]) == []


def test_checker_catches_common_mistakes():
    from app.meals.data.dsl import I, S
    ings = _good_ing()
    cases = {
        "unknown ingredient": _recipe(ing=[I("rice", 1, "g"), I("nope", 1, "g"), I("chicken-breast", 1, "g")]),
        "never used in the steps": _recipe(steps=[S("Cook the [[rice]]."), S("Serve."), S("Eat.")]),
        "cooked through": _recipe(steps=[S("Cook the [[rice]]."), S("Add the [[chicken-breast]]."), S("Serve.")]),
        "not in the ingredient list": _recipe(steps=[S("Cook the [[rice]] and [[chicken-breast]] until cooked through, add [[ghost]]."), S("Serve."), S("Eat.")]),
        "unknown unit": _recipe(ing=[I("rice", 1, "bucket"), I("chicken-breast", 1, "g"), I("salt", 1, "tsp")]),
        "no substitute": _recipe(ing=[I("rice", 1, "g"), I("chicken-breast", 1, "g"), I("pork-mince", 1, "g")],
                                 steps=[S("[[rice]] [[chicken-breast]] [[pork-mince]] cooked through."), S("a"), S("b")]),
        "timer": _recipe(steps=[S("Cook the [[rice]].", 99), S("Add the [[chicken-breast]] until cooked through."), S("Serve.")]),
        "fewer than 3 steps": _recipe(steps=[S("Cook the [[rice]] and [[chicken-breast]] until cooked through.")]),
        "waiting time": _recipe(wait=30),
    }
    for expected, bad in cases.items():
        problems = " | ".join(seed.validate(ings, [bad]))
        assert expected in problems, (expected, problems)


def test_catalogue_parser_rejects_a_note_in_the_wrong_column():
    with pytest.raises(ValueError):
        seed.parse_ingredients("gf-flour|gluten-free flour|plant|halal||Some note that landed in the staple column")
