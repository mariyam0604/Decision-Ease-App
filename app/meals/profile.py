"""Loading and saving a person's dietary profile (stored encrypted)."""
from ..crypto import UnreadableData, decrypt_json, encrypt_json
from ..extensions import db
from .engine import ALLERGENS, Profile
from .models import DietProfile


class ProfileMissing(Exception):
    """The person has not told us their dietary needs yet."""


class ProfileUnreadable(Exception):
    """A profile is saved but cannot be decrypted, so we must not guess."""


def profile_data(user) -> dict:
    """The saved settings as a plain dict. Raises ProfileMissing / ProfileUnreadable."""
    row = user.diet_profile
    if row is None:
        raise ProfileMissing()
    try:
        data = decrypt_json(row.data_enc)
    except UnreadableData as exc:
        raise ProfileUnreadable() from exc
    return {
        "halal": bool(data.get("halal")),
        "vegetarian": bool(data.get("vegetarian")),
        "strict_allergies": bool(data.get("strict_allergies")),
        "allergies": sorted(a for a in data.get("allergies", []) if a in ALLERGENS),
    }


def load_profile(user) -> Profile:
    data = profile_data(user)
    return Profile(halal=data["halal"], vegetarian=data["vegetarian"],
                   allergies=frozenset(data["allergies"]), strict_allergies=data["strict_allergies"])


def save_profile(user, *, halal, vegetarian, strict_allergies, allergies) -> None:
    payload = {
        "halal": bool(halal),
        "vegetarian": bool(vegetarian),
        "strict_allergies": bool(strict_allergies),
        "allergies": sorted(a for a in allergies if a in ALLERGENS),
    }
    token = encrypt_json(payload)
    if user.diet_profile is None:
        db.session.add(DietProfile(user_id=user.id, data_enc=token))
    else:
        user.diet_profile.data_enc = token
    db.session.commit()


# ---- who is asking? A logged-in person's needs come from the database, a guest's from their session ----
def current_profile_data() -> dict:
    """Dietary needs for whoever is using the app. Raises ProfileMissing / ProfileUnreadable."""
    from flask_login import current_user

    from .. import guest

    if current_user.is_authenticated:
        return profile_data(current_user)
    saved = guest.get_diet()
    if saved is None:
        raise ProfileMissing()
    return saved


def current_profile() -> Profile:
    data = current_profile_data()
    return Profile(halal=data["halal"], vegetarian=data["vegetarian"],
                   allergies=frozenset(data["allergies"]), strict_allergies=data["strict_allergies"])


def save_current_profile(*, halal, vegetarian, strict_allergies, allergies) -> None:
    from flask_login import current_user

    from .. import guest

    if current_user.is_authenticated:
        save_profile(current_user, halal=halal, vegetarian=vegetarian,
                     strict_allergies=strict_allergies, allergies=allergies)
    else:
        guest.set_diet(halal=halal, vegetarian=vegetarian, strict_allergies=strict_allergies, allergies=allergies)
