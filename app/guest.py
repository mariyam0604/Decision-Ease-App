"""Choices made by someone who isn't logged in.

They live only in the signed session cookie in that person's browser. Nothing about a guest is ever written to
the database. The cookie disappears when the browser closes, so a guest answers the dietary question again on
their next visit. Everything read back from the cookie is re-checked, because a cookie is user-controlled data.
"""
from flask import session

DIET = "guest_diet"
STYLE = "guest_style"


def get_diet() -> dict | None:
    from .meals.engine import ALLERGENS

    raw = session.get(DIET)
    if not isinstance(raw, dict):
        return None
    allergies = raw.get("allergies")
    if not isinstance(allergies, list):
        allergies = []
    return {
        "halal": bool(raw.get("halal")),
        "vegetarian": bool(raw.get("vegetarian")),
        "strict_allergies": bool(raw.get("strict_allergies")),
        "allergies": sorted({a for a in allergies if a in ALLERGENS}),
    }


def set_diet(*, halal, vegetarian, strict_allergies, allergies) -> None:
    from .meals.engine import ALLERGENS

    session[DIET] = {
        "halal": bool(halal), "vegetarian": bool(vegetarian), "strict_allergies": bool(strict_allergies),
        "allergies": sorted({a for a in allergies if a in ALLERGENS}),
    }


def get_style() -> dict:
    from .wardrobe.catalog import CULTURES, SHOP_CHOICES, VIBES

    raw = session.get(STYLE)
    raw = raw if isinstance(raw, dict) else {}
    cultures = raw.get("cultures") if isinstance(raw.get("cultures"), list) else []
    vibes = raw.get("vibes") if isinstance(raw.get("vibes"), list) else []
    return {
        "cultures": sorted({c for c in cultures if c in CULTURES}),
        "vibes": sorted({v for v in vibes if v in VIBES}),
        "modest": bool(raw.get("modest")),
        "shop": raw.get("shop") if raw.get("shop") in SHOP_CHOICES else "any",
        "place": None,  # guests never get weather lookups, so there is no place to remember
    }


def set_style(*, cultures, vibes, modest, shop) -> None:
    session[STYLE] = {"cultures": list(cultures), "vibes": list(vibes), "modest": bool(modest), "shop": shop}


def take_all() -> dict:
    """Returns what the guest chose, so a new account can start with it. Registration then clears the session."""
    return {"diet": get_diet() if DIET in session else None,
            "style": get_style() if STYLE in session else None}


def apply_to(user, saved: dict) -> None:
    """Gives a brand new account the choices the person made as a guest."""
    from .meals.profile import save_profile
    from .wardrobe.profile import save_style

    if saved.get("diet"):
        save_profile(user, **saved["diet"])
    if saved.get("style"):
        style = saved["style"]
        save_style(user, cultures=style["cultures"], vibes=style["vibes"], modest=style["modest"],
                   place=None, shop=style["shop"])
