"""Tiny helpers that keep the recipe files short and readable."""

UNITS = {"g", "kg", "ml", "l", "tsp", "tbsp", "cup", "pcs", "clove", "slice", "can", "bunch",
         "sprig", "stalk", "pinch", "handful", "cm", "to taste"}
ROLE_NAMES = {"core": "core", "flex": "flexible", "opt": "optional"}

# Swaps that barely change the dish. They do not count towards the "too many changes" limit.
MINOR_PAIRS = {
    ("butter", "vegetable-oil"), ("butter", "olive-oil"), ("ghee", "vegetable-oil"),
    ("milk", "oat-milk"), ("milk", "soy-milk"), ("milk", "almond-milk"), ("milk", "coconut-milk"),
    ("honey", "sugar"), ("lime", "lemon-juice"),
}


def I(slug, qty=None, unit="to taste", role="core", prep="", subs=(), note=""):
    """One ingredient line. subs = [(slug, qty, unit, note), ...]; qty/unit None = same as original."""
    subs_out = []
    for s in subs:
        s = tuple(s) + (None,) * (4 - len(s))
        subs_out.append({"slug": s[0], "qty": s[1], "unit": s[2], "note": s[3] or "",
                         "minor": (slug, s[0]) in MINOR_PAIRS})
    return {"slug": slug, "qty": qty, "unit": unit, "role": ROLE_NAMES[role],
            "prep": prep, "note": note, "subs": subs_out}


def S(text, timer=None, only_if=None):
    """One step. Write [[ingredient-slug]] where an ingredient name should appear."""
    return {"text": text, "timer": timer, "only_if": only_if}


def R(slug, title, cuisine, meals, *, desc, serves, prep, cook, wait=0, effort, spice, budget,
      moods, ing, steps, tips=""):
    return {"slug": slug, "title": title, "cuisine": cuisine, "meal_types": list(meals),
            "description": desc, "servings": serves, "prep_minutes": prep, "cook_minutes": cook,
            "wait_minutes": wait, "effort": effort, "spice": spice, "budget": budget,
            "moods": list(moods), "ingredients": ing, "steps": steps, "tips": tips}
