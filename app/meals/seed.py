"""Loads the recipe data, checks it for mistakes, and saves it to the database."""
import hashlib
import json
import re

from ..extensions import db
from .data.dsl import UNITS
from .data.ingredients import CATALOGUE
from .engine import ALLERGENS, MEAL_TYPES, MOODS
from .models import Ingredient, Recipe, RecipeIngredient, Substitution

KINDS = {"plant", "dairy", "egg", "meat", "fish", "shellfish", "other"}
HALAL = {"halal", "haram", "check"}
ROLES = {"core", "flexible", "optional"}
CUISINES = {"pakistani", "indian", "middle-eastern", "western", "italian", "chinese", "japanese",
            "korean", "thai", "mexican", "mediterranean", "french"}
RAW_MEAT = {"chicken-bone-in", "chicken-thigh", "chicken-breast", "chicken-mince", "beef-mince",
            "pork-mince", "lamb-chunks", "lamb-mince"}
TOKEN = re.compile(r"\[\[([a-z0-9-]+)\]\]")


def parse_ingredients(text: str = CATALOGUE) -> list:
    rows = []
    for raw in text.strip().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = (line.split("|") + [""] * 7)[:7]
        slug, name, kind, halal, allergens, staple, note = [p.strip() for p in parts]
        if staple not in ("", "S"):
            raise ValueError(f"ingredient '{slug}': the 6th column must be empty or S (is the note in the wrong column?)")
        rows.append({
            "slug": slug, "name": name, "kind": kind, "halal_status": halal,
            "allergens": [a for a in allergens.split(",") if a], "is_staple": staple == "S",
            "note": note,
        })
    return rows


def load_recipes() -> list:
    from .data import (recipes_americas, recipes_asia, recipes_batch2_a, recipes_batch2_b, recipes_europe,
                       recipes_middle_east_west, recipes_south_asia, recipes_batch3_a, recipes_batch3_b, recipes_batch3_c, recipes_batch3_d,
                       recipes_batch4_a, recipes_batch4_b, recipes_batch4_c, recipes_batch4_d,
                       recipes_batch5_a, recipes_batch5_b, recipes_batch5_c, recipes_batch5_d,
                       recipes_batch6_a, recipes_batch6_b, recipes_batch6_c, recipes_batch6_d)
    out = []
    for module in (recipes_south_asia, recipes_middle_east_west, recipes_europe, recipes_asia,
                   recipes_americas, recipes_batch2_a, recipes_batch2_b, recipes_batch3_a, recipes_batch3_b,
                   recipes_batch3_c, recipes_batch3_d, recipes_batch4_a, recipes_batch4_b,
                   recipes_batch4_c, recipes_batch4_d, recipes_batch5_a, recipes_batch5_b,
                   recipes_batch5_c, recipes_batch5_d, recipes_batch6_a, recipes_batch6_b,
                   recipes_batch6_c, recipes_batch6_d):
        out.extend(module.RECIPES)
    return out


# --------------------------------------------------------------- checking ----
def validate(ingredients: list, recipes: list) -> list:
    """Return a list of problems. An empty list means the data is clean."""
    problems = []
    by_slug = {}
    for ing in ingredients:
        s = ing["slug"]
        if s in by_slug:
            problems.append(f"ingredient '{s}' is listed twice")
        by_slug[s] = ing
        if ing["kind"] not in KINDS:
            problems.append(f"ingredient '{s}': unknown kind '{ing['kind']}'")
        if ing["halal_status"] not in HALAL:
            problems.append(f"ingredient '{s}': unknown halal status '{ing['halal_status']}'")
        for a in ing["allergens"]:
            if a not in ALLERGENS:
                problems.append(f"ingredient '{s}': unknown allergen '{a}'")
        if ing["halal_status"] != "halal" and not ing["note"]:
            problems.append(f"ingredient '{s}': needs a halal note because it is '{ing['halal_status']}'")

    seen = set()
    for r in recipes:
        p = r["slug"]

        def bad(msg):
            problems.append(f"recipe '{p}': {msg}")

        if p in seen:
            bad("is listed twice")
        seen.add(p)
        if r["cuisine"] not in CUISINES:
            bad(f"unknown cuisine '{r['cuisine']}'")
        if not r["meal_types"] or any(m not in MEAL_TYPES for m in r["meal_types"]):
            bad("bad meal types")
        if any(m not in MOODS for m in r["moods"]) or not r["moods"]:
            bad("bad moods")
        if not r["description"].strip():
            bad("no description")
        if not 1 <= r["servings"] <= 12:
            bad("servings out of range")
        if not (1 <= r["effort"] <= 3 and 0 <= r["spice"] <= 3 and 1 <= r["budget"] <= 3):
            bad("effort, spice or budget out of range")
        total = r["prep_minutes"] + r["cook_minutes"] + r["wait_minutes"]
        if not 5 <= total <= 600 or r["prep_minutes"] < 1:
            bad(f"unrealistic total time ({total} min)")
        if len(r["steps"]) < 3:
            bad("fewer than 3 steps")
        if len(r["ingredients"]) < 3:
            bad("fewer than 3 ingredients")

        used = set()
        recipe_slugs = set()
        for line in r["ingredients"]:
            s = line["slug"]
            if s not in by_slug:
                bad(f"unknown ingredient '{s}'")
                continue
            if s in recipe_slugs:
                bad(f"ingredient '{s}' appears twice")
            recipe_slugs.add(s)
            if line["unit"] not in UNITS:
                bad(f"'{s}': unknown unit '{line['unit']}'")
            if line["unit"] == "to taste":
                if line["qty"] is not None:
                    bad(f"'{s}': 'to taste' should have no quantity")
            elif not line["qty"] or line["qty"] <= 0:
                bad(f"'{s}': needs a positive quantity")
            if line["role"] not in ROLES:
                bad(f"'{s}': unknown role")
            ing = by_slug[s]
            if ing["halal_status"] == "haram" and line["role"] != "optional" and not line["subs"]:
                bad(f"'{s}' is not halal, is not optional, and has no substitute")
            for sub in line["subs"]:
                if sub["slug"] not in by_slug:
                    bad(f"'{s}': unknown substitute '{sub['slug']}'")
                elif sub["slug"] == s:
                    bad(f"'{s}': substitutes itself")
                if sub["qty"] is not None and sub["qty"] <= 0:
                    bad(f"'{s}': bad substitute quantity")
                if sub["unit"] is not None and sub["unit"] not in UNITS:
                    bad(f"'{s}': bad substitute unit")
                if not sub["note"].strip():
                    bad(f"'{s}': substitute '{sub['slug']}' needs a note on how the dish changes")

        step_text = " ".join(st["text"] for st in r["steps"])
        for st in r["steps"]:
            if len(st["text"]) > 450:
                bad("a step is too long")
            if st["timer"] is not None and not 1 <= st["timer"] <= total:
                bad(f"timer of {st['timer']} min is longer than the whole recipe")
            if st["only_if"] and st["only_if"].lstrip("!") not in recipe_slugs:
                bad(f"step depends on '{st['only_if']}', which is not in the recipe")
        roles = {line["slug"]: line["role"] for line in r["ingredients"]}
        for st in r["steps"]:
            optional_here = {t for t in TOKEN.findall(st["text"]) if roles.get(t) == "optional"}
            guard = (st["only_if"] or "").lstrip("!")
            if optional_here and optional_here != {guard}:
                bad(f"a step mentions optional {sorted(optional_here)} but depends on '{guard}': "
                    f"each optional ingredient needs its own step, or the step could name a missing ingredient")
        # A step skipped because an optional ingredient is left out must not be the only place
        # another ingredient is used, or the dish would silently lose that ingredient.
        for st in r["steps"]:
            guard = st["only_if"]
            if guard and not guard.startswith("!"):
                for t in set(TOKEN.findall(st["text"])) - {guard}:
                    elsewhere = any(t in TOKEN.findall(o["text"]) for o in r["steps"] if o is not st)
                    if not elsewhere and t in by_slug and not by_slug[t]["is_staple"]:
                        bad(f"'{t}' is only used in a step that is skipped when '{guard}' is left out")
        for token in TOKEN.findall(step_text):
            used.add(token)
            if token not in recipe_slugs:
                bad(f"steps mention [[{token}]], which is not in the ingredient list")
        for s in recipe_slugs:
            if s in by_slug and not by_slug[s]["is_staple"] and s not in used:
                bad(f"ingredient '{s}' is listed but never used in the steps")

        if recipe_slugs & RAW_MEAT and "cooked through" not in step_text.lower():
            bad("contains raw meat but never says it must be cooked through")
        if r["wait_minutes"] and not re.search(r"marinat|soak|rest|chill|cool|fridge|leave", step_text, re.I):
            bad("has waiting time but no step explains it")
    return problems


# ----------------------------------------------------------------- saving ----
def _digest(recipe: dict) -> str:
    return hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()


def seed_database() -> dict:
    """Insert or update ingredients and recipes. Safe to run repeatedly and quick when nothing changed."""
    ingredients, recipes = parse_ingredients(), load_recipes()
    problems = validate(ingredients, recipes)
    if problems:
        raise ValueError("Recipe data has problems:\n- " + "\n- ".join(problems))

    existing = {i.slug: i for i in Ingredient.query.all()}
    for row in ingredients:
        obj = existing.get(row["slug"])
        if obj is None:
            obj = Ingredient(slug=row["slug"])
            db.session.add(obj)
            existing[row["slug"]] = obj
        for key, value in row.items():
            if getattr(obj, key) != value:
                setattr(obj, key, value)
    db.session.flush()

    hashes = {slug: h for slug, h in db.session.query(Recipe.slug, Recipe.data_hash).all()}
    added = updated = 0
    for r in recipes:
        digest = _digest(r)
        if hashes.get(r["slug"]) == digest:
            continue
        recipe = Recipe.query.filter_by(slug=r["slug"]).first()
        if recipe is None:
            recipe = Recipe(slug=r["slug"])
            db.session.add(recipe)
            added += 1
        else:
            recipe.ingredients.clear()
            db.session.flush()
            updated += 1
        recipe.title = r["title"]
        recipe.cuisine = r["cuisine"]
        recipe.meal_types = r["meal_types"]
        recipe.description = r["description"]
        recipe.servings = r["servings"]
        recipe.prep_minutes = r["prep_minutes"]
        recipe.cook_minutes = r["cook_minutes"]
        recipe.wait_minutes = r["wait_minutes"]
        recipe.effort = r["effort"]
        recipe.spice = r["spice"]
        recipe.budget = r["budget"]
        recipe.moods = r["moods"]
        recipe.steps = r["steps"]
        recipe.tips = r["tips"]
        recipe.is_active = True
        recipe.data_hash = digest
        for pos, line in enumerate(r["ingredients"]):
            ri = RecipeIngredient(
                ingredient=existing[line["slug"]], quantity=line["qty"], unit=line["unit"],
                prep=line["prep"], role=line["role"], note=line["note"], position=pos)
            for spos, sub in enumerate(line["subs"]):
                ri.substitutions.append(Substitution(
                    substitute=existing[sub["slug"]], quantity=sub["qty"], unit=sub["unit"],
                    note=sub["note"], minor=sub["minor"], position=spos))
            recipe.ingredients.append(ri)
    db.session.commit()
    try:
        from flask import current_app
        current_app.extensions["meal_library"].clear()
    except (RuntimeError, KeyError):
        pass
    return {"ingredients": len(ingredients), "recipes": len(recipes), "added": added, "updated": updated}
