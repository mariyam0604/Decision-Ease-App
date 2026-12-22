"""Style choices and place, saved encrypted."""
from ..extensions import db
from .catalog import CULTURES, SHOP_CHOICES, VIBES
from .models import WardrobeProfile
from .weather import valid_coordinates

EMPTY = {"cultures": [], "vibes": [], "modest": False, "shop": "any", "place": None}


def load_style(user) -> dict:
    """The saved settings, or empty ones. An unreadable profile counts as empty (it holds no safety rules)."""
    row = user.wardrobe_profile
    data = row.data() if row is not None else None
    if not data:
        return dict(EMPTY)
    place = data.get("place")
    if not (isinstance(place, dict) and valid_coordinates(place.get("lat"), place.get("lon"))):
        place = None
    return {
        "cultures": sorted(c for c in data.get("cultures", []) if c in CULTURES),
        "vibes": sorted(v for v in data.get("vibes", []) if v in VIBES),
        "modest": bool(data.get("modest")),
        "shop": data.get("shop") if data.get("shop") in SHOP_CHOICES else "any",
        "place": {"name": str(place["name"])[:120], "lat": float(place["lat"]), "lon": float(place["lon"])} if place else None,
    }


def save_style(user, *, cultures, vibes, modest, place, shop="any") -> None:
    payload = {
        "cultures": sorted(c for c in cultures if c in CULTURES),
        "vibes": sorted(v for v in vibes if v in VIBES),
        "modest": bool(modest),
        "shop": shop if shop in SHOP_CHOICES else "any",
        "place": place,
    }
    if user.wardrobe_profile is None:
        row = WardrobeProfile(user_id=user.id, data_enc="")
        row.set_data(payload)
        db.session.add(row)
    else:
        user.wardrobe_profile.set_data(payload)
    db.session.commit()
