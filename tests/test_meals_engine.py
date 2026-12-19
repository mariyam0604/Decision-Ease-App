"""Unit tests for the Meals engine. These use small in-memory recipes, no database."""
import random

from app.meals.engine import (Filters, Profile, evaluate_recipe, format_amount, render_steps,
                              suggest)
from app.meals.models import Ingredient, Recipe, RecipeIngredient, Substitution


def ing(slug, kind="plant", halal="halal", allergens=(), staple=False, note=""):
    return Ingredient(slug=slug, name=slug.replace("-", " "), kind=kind, halal_status=halal,
                      note=note, allergens=list(allergens), is_staple=staple)


def line(ingredient, role="core", subs=(), qty=100, unit="g"):
    """subs = [(ingredient, minor), ...]"""
    r = RecipeIngredient(ingredient=ingredient, quantity=qty, unit=unit, role=role, prep="", note="")
    r.substitutions = [Substitution(substitute=s, quantity=None, unit=None, note="note", minor=minor,
                                    position=i) for i, (s, minor) in enumerate(subs)]
    return r


def recipe(slug, lines, steps=None, meals=("dinner",), cuisine="thai", minutes=30, moods=()):
    for i, ln in enumerate(lines):
        ln.position = i
    rec = Recipe(slug=slug, title=slug, cuisine=cuisine, meal_types=list(meals), description="d",
                 servings=2, prep_minutes=minutes, cook_minutes=0, wait_minutes=0, effort=1,
                 spice=0, budget=1, moods=list(moods), steps=steps or [], tips="", is_active=True)
    rec.ingredients = lines
    return rec


PORK = ing("pork-mince", "meat", "haram")
CHICKEN = ing("chicken-mince", "meat")
BEEF = ing("beef-mince", "meat")
RICE = ing("rice")
MILK = ing("milk", "dairy", allergens=["milk"])
OAT_MILK = ing("oat-milk", allergens=["gluten"])
ALMOND_MILK = ing("almond-milk", allergens=["tree_nut"])
SOY_MILK = ing("soy-milk", allergens=["soy"])


def test_fine_when_nothing_conflicts():
    ev = evaluate_recipe(recipe("r", [line(RICE)]), Profile(halal=True))
    assert ev.status == "fine" and not ev.changes


def test_haram_core_ingredient_is_swapped_and_steps_follow():
    r = recipe("pad", [line(PORK, "flexible", [(CHICKEN, False), (BEEF, False)]), line(RICE)],
               steps=[{"text": "Fry the [[pork-mince]] until cooked through.", "timer": None, "only_if": None}])
    ev = evaluate_recipe(r, Profile(halal=True))
    assert ev.status == "adjusted"
    assert ev.changes[0].replacement.slug == "chicken-mince"
    assert [ln.name for ln in ev.lines][0] == "chicken mince"
    assert render_steps(r, ev)[0]["text"] == "Fry the chicken mince until cooked through."
    # Without halal the recipe is untouched.
    assert evaluate_recipe(r, Profile()).status == "fine"


def test_optional_ingredient_is_left_out_and_its_step_disappears():
    sesame = ing("sesame-seeds", allergens=["sesame"])
    r = recipe("r", [line(RICE), line(sesame, "optional")],
               steps=[{"text": "Cook.", "timer": None, "only_if": None},
                      {"text": "Add [[sesame-seeds]].", "timer": None, "only_if": "sesame-seeds"}])
    ev = evaluate_recipe(r, Profile(allergies=frozenset({"sesame"})))
    assert ev.status == "adjusted" and ev.changes[0].action == "omit"
    assert [s["text"] for s in render_steps(r, ev)] == ["Cook."]


def test_optional_ingredient_prefers_a_swap_over_leaving_out():
    peanuts, cashews = ing("peanuts", allergens=["peanut"]), ing("cashews", allergens=["tree_nut"])
    r = recipe("r", [line(RICE), line(peanuts, "optional", [(cashews, False)])])
    ev = evaluate_recipe(r, Profile(allergies=frozenset({"peanut"})))
    assert ev.changes[0].action == "swap" and ev.changes[0].replacement.slug == "cashews"
    # With both allergies the swap is unsafe, so it is left out instead.
    ev = evaluate_recipe(r, Profile(allergies=frozenset({"peanut", "tree_nut"})))
    assert ev.changes[0].action == "omit"


def test_core_ingredient_without_a_safe_substitute_hides_the_recipe():
    ev = evaluate_recipe(recipe("kheer", [line(MILK)]), Profile(allergies=frozenset({"milk"})))
    assert ev.status == "blocked" and "can't be replaced" in ev.blocked_reason


def test_substitute_must_pass_the_filters_too():
    r = recipe("pancakes", [line(MILK, "flexible", [(ALMOND_MILK, True), (OAT_MILK, True), (SOY_MILK, True)])])
    p = Profile(allergies=frozenset({"milk", "tree_nut", "gluten"}))
    assert evaluate_recipe(r, p).changes[0].replacement.slug == "soy-milk"
    p2 = Profile(allergies=frozenset({"milk", "tree_nut", "gluten", "soy"}))
    assert evaluate_recipe(r, p2).status == "blocked"


def test_too_many_real_swaps_hides_the_recipe_but_minor_swaps_are_free():
    def swappable(name, minor):
        bad = ing(name + "-bad", allergens=["milk"])
        good = ing(name + "-ok")
        return line(bad, "flexible", [(good, minor)])
    p = Profile(allergies=frozenset({"milk"}))
    three_real = recipe("a", [swappable("a", False), swappable("b", False), swappable("c", False)])
    assert evaluate_recipe(three_real, p).status == "blocked"
    two_real_one_minor = recipe("b", [swappable("a", False), swappable("b", False), swappable("c", True)])
    assert evaluate_recipe(two_real_one_minor, p).status == "adjusted"
    six_minor = recipe("c", [swappable(str(i), True) for i in range(6)])
    assert evaluate_recipe(six_minor, p).status == "blocked"


def test_strict_allergy_mode_hides_allergy_changes_but_not_halal_ones():
    p_strict = Profile(allergies=frozenset({"milk"}), strict_allergies=True)
    butter = ing("butter", "dairy", allergens=["milk"])
    oil = ing("oil")
    r = recipe("r", [line(butter, "flexible", [(oil, True)])])
    assert evaluate_recipe(r, p_strict).status == "blocked"
    assert evaluate_recipe(r, Profile(allergies=frozenset({"milk"}))).status == "adjusted"
    r2 = recipe("r2", [line(PORK, "flexible", [(CHICKEN, False)])])
    assert evaluate_recipe(r2, Profile(halal=True, strict_allergies=True)).status == "adjusted"


def test_check_the_label_is_a_notice_not_a_change():
    cheese = ing("cheddar", "dairy", halal="check", allergens=["milk"], note="Check the rennet.")
    r = recipe("r", [line(cheese)])
    ev = evaluate_recipe(r, Profile(halal=True))
    assert ev.status == "fine" and ev.notices[0].text == "Check the rennet."
    assert evaluate_recipe(r, Profile()).notices == []


def test_vegetarian_and_dislikes():
    fish_sauce = ing("fish-sauce", "fish", allergens=["fish"])
    soy = ing("soy-sauce")
    r = recipe("r", [line(fish_sauce, "flexible", [(soy, False)])])
    assert evaluate_recipe(r, Profile(vegetarian=True)).changes[0].replacement.slug == "soy-sauce"
    assert evaluate_recipe(recipe("m", [line(CHICKEN)]), Profile(vegetarian=True)).status == "blocked"
    assert evaluate_recipe(recipe("d", [line(RICE)]), Profile(dislikes=frozenset({"rice"}))).status == "blocked"


def test_suggest_filters_by_meal_time_and_cuisine():
    quick = recipe("quick", [line(RICE)], meals=("breakfast",), minutes=10, cuisine="french")
    slow = recipe("slow", [line(RICE)], meals=("dinner",), minutes=90, cuisine="thai")
    rng = random.Random(1)
    assert [s.recipe.slug for s in suggest([quick, slow], Profile(), Filters(meal_type="breakfast"), rng=rng)] == ["quick"]
    assert [s.recipe.slug for s in suggest([quick, slow], Profile(), Filters(max_minutes=30), rng=rng)] == ["quick"]
    assert [s.recipe.slug for s in suggest([quick, slow], Profile(), Filters(cuisine="thai"), rng=rng)] == ["slow"]
    assert suggest([quick, slow], Profile(), Filters(max_minutes=5), rng=rng) == []


def test_suggest_never_returns_unsafe_recipes():
    unsafe = recipe("unsafe", [line(MILK)])
    safe = recipe("safe", [line(RICE)])
    picks = suggest([unsafe, safe], Profile(allergies=frozenset({"milk"})), Filters(), count=3, rng=random.Random(3))
    assert [s.recipe.slug for s in picks] == ["safe"]


def test_suggest_prefers_mood_and_avoids_recent():
    calm = recipe("calm", [line(RICE)], moods=("tired",))
    other = recipe("other", [line(RICE)], moods=("energetic",))
    first = suggest([calm, other], Profile(), Filters(mood="tired"), count=2, rng=random.Random(5))
    assert first[0].recipe.slug == "calm"
    again = suggest([calm, other], Profile(), Filters(mood="tired"), recent={"calm"}, count=2, rng=random.Random(5))
    assert again[0].recipe.slug == "other"


def test_pantry_mode_lists_what_is_missing_and_drops_far_misses():
    rice, egg, nori = ing("rice"), ing("eggs", "egg", allergens=["egg"]), ing("nori")
    salt = ing("salt", staple=True)
    near = recipe("near", [line(rice), line(egg), line(salt)])
    far = recipe("far", [line(nori), line(ing("a")), line(ing("b")), line(ing("c"))])
    picks = suggest([near, far], Profile(), Filters(), pantry={"rice"}, max_missing=2, rng=random.Random(1))
    assert [s.recipe.slug for s in picks] == ["near"]
    assert picks[0].missing == ["eggs"]  # salt is a staple, so it is assumed


def test_format_amount():
    assert format_amount(5, "clove") == "5 cloves"
    assert format_amount(1, "clove") == "1 clove"
    assert format_amount(1.5, "tsp") == "1.5 tsp"
    assert format_amount(4, "pcs") == "4"
    assert format_amount(None, "to taste") == "to taste"
    assert format_amount(2, "tbsp", factor=2) == "4 tbsp"


def test_pantry_mode_puts_what_you_can_cook_now_first():
    rice, egg, onion = ing("rice"), ing("eggs", "egg", allergens=["egg"]), ing("onion")
    chicken, ginger = ing("chicken-breast", "meat"), ing("ginger")
    ready = recipe("ready", [line(rice), line(egg), line(onion)])
    needs_shopping = recipe("shopping", [line(rice), line(chicken), line(ginger)])
    for seed in range(30):
        picks = suggest([needs_shopping, ready], Profile(), Filters(), pantry={"rice", "eggs", "onion"},
                        max_missing=2, count=2, rng=random.Random(seed))
        assert picks[0].recipe.slug == "ready"
