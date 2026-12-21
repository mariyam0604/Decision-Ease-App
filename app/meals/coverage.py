"""Where is the recipe library thin? Compares it with a plan for a library of 1,000 recipes.

A big library is only useful if it is spread well. The plan says how many recipes of each kind
a 1,000-recipe library needs so people rarely hit an empty result, even with strict diets.
"""
from .engine import ALLERGENS, MEAL_TYPES, Profile, evaluate_recipe

PLAN_SIZE = 1000

MEAL_TARGETS = {"breakfast": 130, "lunch": 300, "dinner": 380, "snack": 150, "dessert": 110}
CUISINE_TARGETS = {
    "pakistani": 170, "indian": 120, "middle-eastern": 100, "western": 110, "italian": 80, "chinese": 80,
    "japanese": 55, "korean": 50, "thai": 70, "mexican": 60, "mediterranean": 60, "french": 45,
}
# Share of recipes that should take at most this many minutes in total.
TIME_SHARE = {15: 0.15, 30: 0.45, 60: 0.80}
# Recipes needed per meal type at <=15 / <=30 / <=60 minutes (in a 1,000-recipe library).
GRID_TARGETS = {
    "breakfast": (25, 55, 100), "lunch": (35, 100, 220), "dinner": (25, 100, 280),
    "snack": (50, 100, 140), "dessert": (15, 40, 80),
}
# Minimum share of the library still usable for people with these needs.
DIET_MIN_SHARE = [
    ("halal", Profile(halal=True), 0.95),
    ("nut-free", Profile(allergies=frozenset({"peanut", "tree_nut"})), 0.90),
    ("dairy-free", Profile(allergies=frozenset({"milk"})), 0.80),
    ("gluten-free", Profile(allergies=frozenset({"gluten"})), 0.75),
    ("egg-free", Profile(allergies=frozenset({"egg"})), 0.75),
    ("vegetarian", Profile(vegetarian=True), 0.35),
    ("vegetarian + dairy-free", Profile(vegetarian=True, allergies=frozenset({"milk"})), 0.28),
    ("halal + dairy-free + gluten-free", Profile(halal=True, allergies=frozenset({"milk", "gluten"})), 0.65),
]


def analyse(recipes) -> dict:
    """Numbers only. `recipes` can be database objects or library snapshots."""
    recipes = list(recipes)
    n = len(recipes)
    scale = n / PLAN_SIZE if n else 0

    meals = {m: sum(1 for r in recipes if m in r.meal_types) for m in MEAL_TARGETS}
    cuisines = {c: sum(1 for r in recipes if r.cuisine == c) for c in CUISINE_TARGETS}
    time_share = {t: (sum(1 for r in recipes if r.total_minutes <= t) / n if n else 0) for t in TIME_SHARE}
    grid = {m: tuple(sum(1 for r in recipes if m in r.meal_types and r.total_minutes <= t) for t in (15, 30, 60))
            for m in GRID_TARGETS}
    diets = {}
    for name, profile, minimum in DIET_MIN_SHARE:
        usable = sum(1 for r in recipes if evaluate_recipe(r, profile).usable)
        diets[name] = (usable, usable / n if n else 0, minimum)
    return {"n": n, "scale": scale, "meals": meals, "cuisines": cuisines, "time_share": time_share,
            "grid": grid, "diets": diets}


def gaps(data: dict) -> list:
    """The biggest shortfalls against the plan, as (how_many_short_at_plan_size, what)."""
    out = []
    for m, target in MEAL_TARGETS.items():
        out.append((target - data["meals"][m], f"{m} recipes"))
    for c, target in CUISINE_TARGETS.items():
        out.append((target - data["cuisines"][c], f"{c} recipes"))
    for m, cells in GRID_TARGETS.items():
        for have, want, label in zip(data["grid"][m], cells, ("15 min or less", "30 min or less", "60 min or less")):
            out.append((round(want - have), f"{m}, {label}"))
    return sorted((g for g in out if g[0] > 0), reverse=True)


def render(data: dict) -> str:
    n, scale = data["n"], data["scale"]
    lines = [f"Library: {n} recipes. Plan: {PLAN_SIZE}. (Targets below are scaled to your current size.)", ""]

    def flag(have, target):
        return "ok " if have >= target * scale else "LOW"

    lines.append("Meal type            have  want(now)  to write for plan")
    for m, t in MEAL_TARGETS.items():
        lines.append(f"  {m:<16} {data['meals'][m]:>5}  {t * scale:>8.0f}  {flag(data['meals'][m], t)}  {max(0, t - data['meals'][m]):>5}")
    lines += ["", "Cuisine              have  want(now)  to write for plan"]
    for c, t in CUISINE_TARGETS.items():
        lines.append(f"  {c:<16} {data['cuisines'][c]:>5}  {t * scale:>8.0f}  {flag(data['cuisines'][c], t)}  {max(0, t - data['cuisines'][c]):>5}")
    lines += ["", "Quick recipes (share of library)    have   want"]
    for t, want in TIME_SHARE.items():
        have = data["time_share"][t]
        lines.append(f"  {t} min or less                  {have * 100:>5.0f}%  {want * 100:>4.0f}%  {'ok ' if have >= want else 'LOW'}")
    lines += ["", "Meal x time (recipes)      <=15m   <=30m   <=60m     (want now)"]
    for m, cells in GRID_TARGETS.items():
        have = data["grid"][m]
        wants = "/".join(f"{c * scale:.0f}" for c in cells)
        marks = " ".join("ok " if h >= c * scale else "LOW" for h, c in zip(have, cells))
        lines.append(f"  {m:<16} {have[0]:>7} {have[1]:>7} {have[2]:>7}     {wants}   {marks}")
    lines += ["", "Recipes still usable with a diet      have   share   want"]
    for name, (usable, share, minimum) in data["diets"].items():
        lines.append(f"  {name:<32} {usable:>5}  {share * 100:>5.0f}%  {minimum * 100:>4.0f}%  {'ok ' if share >= minimum else 'LOW'}")
    lines += ["", "Biggest gaps to write next (short of the 1,000 plan):"]
    for short, what in gaps(data)[:12]:
        lines.append(f"  {short:>4} more  {what}")
    return "\n".join(lines)
