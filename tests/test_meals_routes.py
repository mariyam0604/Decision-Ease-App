import re

import pytest

from app.crypto import UnreadableData, decrypt_json, encrypt_json
from app.extensions import db
from app.meals import seed
from app.meals.engine import ALLERGENS, MEAL_TYPES, Profile, evaluate_recipe
from app.meals.library import library
from app.meals.models import DietProfile, Recipe
from app.models import User

from .conftest import GOOD_PASSWORD, login, register

SLUG = re.compile(r"/meals/recipe/([a-z0-9-]+)")


@pytest.fixture()
def seeded(app):
    seed.seed_database()


@pytest.fixture()
def user_client(client, seeded):
    register(client)
    return client


def set_profile(client, halal=False, vegetarian=False, strict=False, allergies=()):
    data = {"allergies": list(allergies)}
    if halal:
        data["halal"] = "on"
    if vegetarian:
        data["vegetarian"] = "on"
    if strict:
        data["strict_allergies"] = "on"
    return client.post("/meals/profile", data=data, follow_redirects=False)


def pick(client, **fields):
    return client.post("/meals/pick", data=fields, follow_redirects=False)


def shown_slugs(response):
    return list(dict.fromkeys(SLUG.findall(response.get_data(as_text=True))))


def find_combo(low, high):
    """A (meal, minutes, cuisine) request that has between `low` and `high` exact matches in the library."""
    recipes = library().recipes()
    for meal in MEAL_TYPES:
        for minutes in (15, 30, 60):
            for cuisine in sorted(seed.CUISINES):
                exact = [r.slug for r in recipes if meal in r.meal_types and r.total_minutes <= minutes
                         and r.cuisine == cuisine]
                if low <= len(exact) <= high:
                    return meal, minutes, cuisine, exact
    raise AssertionError("no suitable combination in the library")


# ------------------------------------------------------------ access ----
def test_saving_things_needs_an_account(client, seeded):
    for method, url in (("get", "/meals/favorites"), ("get", "/meals/history"),
                        ("post", "/meals/favorite/kheer"), ("post", "/meals/history/clear")):
        r = getattr(client, method)(url)
        assert r.status_code == 302 and "/register" in r.headers["Location"], url


def test_home_loads_and_asks_for_dietary_needs_first(user_client):
    r = user_client.get("/meals")
    assert r.status_code == 200
    assert b"Just pick for me" in r.data
    assert b"First, your dietary needs" in r.data


def test_picking_without_a_profile_sends_you_to_set_one(user_client):
    r = pick(user_client)
    assert r.status_code == 302 and "/meals/profile" in r.headers["Location"]
    r = user_client.get("/meals/recipe/kheer")
    assert r.status_code == 302 and "/meals/profile" in r.headers["Location"]


# ----------------------------------------------------------- profile ----
def test_profile_is_saved_encrypted(user_client, app):
    r = set_profile(user_client, halal=True, allergies=["peanut", "milk"], strict=True)
    assert r.status_code == 302
    row = DietProfile.query.one()
    assert row.data_enc.startswith("gAAAA")
    for secret in ("peanut", "milk", "halal", "true"):
        assert secret not in row.data_enc.lower()
    assert decrypt_json(row.data_enc) == {"halal": True, "vegetarian": False, "strict_allergies": True,
                                          "allergies": ["milk", "peanut"]}
    page = user_client.get("/meals/profile").get_data(as_text=True)
    assert re.search(r'name="allergies" value="peanut"\s+checked', page)
    assert re.search(r'name="halal"\s+checked', page)


def test_saving_again_updates_the_same_row(user_client):
    set_profile(user_client, allergies=["egg"])
    set_profile(user_client, allergies=["soy"])
    assert DietProfile.query.count() == 1
    assert decrypt_json(DietProfile.query.one().data_enc)["allergies"] == ["soy"]


def test_unknown_allergy_values_are_ignored(user_client):
    set_profile(user_client, allergies=["peanut", "<script>", "dragons"])
    assert decrypt_json(DietProfile.query.one().data_enc)["allergies"] == ["peanut"]


def test_profile_redirect_only_goes_to_this_site(user_client):
    r = user_client.post("/meals/profile?next=https://evil.example.com/", data={})
    assert r.status_code == 302 and "evil.example.com" not in r.headers["Location"]
    r = user_client.post("/meals/profile?next=/meals/recipe/kheer", data={})
    assert r.headers["Location"].endswith("/meals/recipe/kheer")


def test_unreadable_profile_blocks_suggestions_instead_of_guessing(user_client):
    set_profile(user_client, allergies=["peanut"])
    DietProfile.query.one().data_enc = "this-is-not-a-valid-token"
    db.session.commit()
    r = pick(user_client)
    assert r.status_code == 302 and "/meals/profile" in r.headers["Location"]
    page = user_client.get("/meals/profile").get_data(as_text=True)
    assert "couldn&#39;t read" in page or "couldn't read" in page
    assert b"Just pick for me" in user_client.get("/meals").data  # home still opens, with a warning


# ------------------------------------------------------- suggestions ----
def test_pick_returns_a_main_meal_and_two_alternatives(user_client):
    set_profile(user_client)
    r = pick(user_client)
    assert r.status_code == 200
    assert len(shown_slugs(r)) == 3
    assert b"Cook this" in r.data and b"Not this one" in r.data


def test_every_suggestion_is_safe_for_the_saved_profile(user_client, app):
    """Walk through EVERY suggestion the app would ever make for a demanding profile."""
    allergies = ["milk", "gluten", "peanut"]
    set_profile(user_client, halal=True, allergies=allergies)
    profile = Profile(halal=True, allergies=frozenset(allergies))
    recipes = {r.slug: r for r in Recipe.query.all()}
    seen, collected = [], []
    for _ in range(400):
        r = pick(user_client, seen=",".join(seen))
        slugs = shown_slugs(r)
        if not slugs:
            break
        collected += slugs
        seen += slugs
    assert collected, "expected some suggestions"
    assert len(collected) == len(set(collected)), "a recipe was suggested twice"
    for slug in collected:
        assert evaluate_recipe(recipes[slug], profile).usable, slug
    expected = {s for s, rec in recipes.items() if evaluate_recipe(rec, profile).usable}
    assert set(collected) == expected  # nothing safe was lost either


def test_cuisine_and_meal_type_are_never_swapped(user_client):
    set_profile(user_client)
    for meal, cuisine in (("snack", "french"), ("dessert", "korean"), ("breakfast", "thai"), ("dinner", "mexican")):
        r = pick(user_client, meal=meal, cuisine=cuisine, minutes="15")
        for slug in shown_slugs(r):
            rec = Recipe.query.filter_by(slug=slug).one()
            assert rec.cuisine == cuisine and meal in rec.meal_types, (meal, cuisine, slug)
            assert rec.total_minutes <= 25, (slug, rec.total_minutes)


def test_time_stretches_only_by_half_and_exact_fits_come_first(user_client):
    set_profile(user_client)
    for minutes, cap in ((15, 25), (30, 45), (60, 90)):
        r = pick(user_client, minutes=str(minutes))
        times = [Recipe.query.filter_by(slug=s).one().total_minutes for s in shown_slugs(r)]
        assert all(t <= cap for t in times)
        within = [t <= minutes for t in times]
        assert within == sorted(within, reverse=True)  # all exact fits before any stretched one


def test_few_matches_offer_broaden_buttons_instead_of_swapping(user_client):
    from app.meals.routes import TIME_STRETCH
    set_profile(user_client)
    recipes = library().recipes()
    found = None
    for meal in MEAL_TYPES:
        for minutes in (15, 30, 60):
            for cuisine in sorted(seed.CUISINES):
                n = sum(1 for r in recipes if meal in r.meal_types and r.cuisine == cuisine
                        and r.total_minutes <= TIME_STRETCH[minutes])
                if 1 <= n <= 2:
                    found = (meal, minutes, cuisine)
                    break
            if found:
                break
        if found:
            break
    assert found, "no thin combination in the library"
    meal, minutes, cuisine = found
    r = pick(user_client, meal=meal, minutes=str(minutes), cuisine=cuisine)
    page = r.get_data(as_text=True)
    assert len(shown_slugs(r)) < 3
    assert "Any cuisine" in page and "Any time" in page and "Any meal type" in page


def test_exact_filters_still_work_when_enough_recipes_match(user_client):
    set_profile(user_client)
    r = pick(user_client, meal="lunch", minutes="30")
    for slug in shown_slugs(r):
        rec = Recipe.query.filter_by(slug=slug).one()
        assert "lunch" in rec.meal_types and rec.total_minutes <= 30
    assert "Close match" not in r.get_data(as_text=True)


def test_just_pick_for_me_always_returns_three_meals(user_client):
    set_profile(user_client)
    for _ in range(5):
        assert len(shown_slugs(pick(user_client))) == 3


def test_loosening_filters_never_loosens_dietary_needs(user_client):
    allergies = ["milk", "gluten", "peanut", "egg"]
    set_profile(user_client, halal=True, allergies=allergies, strict=True)
    profile = Profile(halal=True, allergies=frozenset(allergies), strict_allergies=True)
    recipes = {r.slug: r for r in Recipe.query.all()}
    for fields in ({"meal": "dessert", "minutes": "15", "cuisine": "korean"},
                   {"meal": "breakfast", "minutes": "15"}, {"cuisine": "thai"}, {}):
        seen = []
        for _ in range(20):
            slugs = shown_slugs(pick(user_client, seen=",".join(seen), **fields))
            if not slugs:
                break
            seen += slugs
            for slug in slugs:
                assert evaluate_recipe(recipes[slug], profile).usable, (fields, slug)


def test_only_the_time_can_loosen():
    from app.meals.engine import Filters
    from app.meals.routes import _relaxed_levels

    levels = _relaxed_levels(Filters(meal_type="dinner", max_minutes=15, cuisine="thai"))
    assert [(l.cuisine, l.max_minutes, l.meal_type) for l in levels] == [
        ("thai", 15, "dinner"), ("thai", 25, "dinner")]
    assert len(_relaxed_levels(Filters())) == 1


def test_empty_recipe_library_gets_an_honest_message(user_client, app):
    set_profile(user_client)
    Recipe.query.delete()
    db.session.commit()
    app.extensions["meal_library"].clear()
    r = pick(user_client)
    assert r.status_code == 200 and b"recipe library is empty" in r.data


def test_nonsense_filters_are_ignored_not_crashed_on(user_client):
    set_profile(user_client)
    for bad in ({"meal": "'; DROP TABLE recipes;--"}, {"minutes": "abc"}, {"cuisine": "atlantis"},
                {"mood": "<b>x</b>"}, {"seen": "../../etc/passwd,ok-slug"}):
        assert pick(user_client, **bad).status_code == 200
    assert Recipe.query.count() == len(seed.load_recipes())


def test_running_out_of_options_says_so(user_client):
    set_profile(user_client, allergies=["milk", "egg", "gluten", "soy"], strict=True)
    seen, last = [], None
    for _ in range(40):
        last = pick(user_client, seen=",".join(seen), meal="dessert")
        slugs = shown_slugs(last)
        if not slugs:
            break
        assert not set(slugs) & set(seen)
        seen += slugs
    assert b"everything I have" in last.data


# ------------------------------------------------------- recipe page ----
def test_recipe_page_shows_swaps_notes_and_rewritten_steps(user_client):
    set_profile(user_client, halal=True)
    page = user_client.get("/meals/recipe/pad-kra-pao").get_data(as_text=True)
    assert "Small changes for your dietary needs" in page
    assert "Pork mince is not halal" in page
    assert "chicken mince" in page and "instead of pork mince" in page
    assert "Check the label:" in page and "soy sauce" in page
    steps = page.split("Method")[1]
    assert "pork" not in steps.lower()


def test_hidden_recipe_explains_why(user_client):
    set_profile(user_client, allergies=["milk"])
    r = user_client.get("/meals/recipe/kheer")
    assert r.status_code == 200
    assert b"doesn&#39;t suit your dietary needs" in r.data or b"doesn't suit your dietary needs" in r.data
    assert b"Ingredients" not in r.data


def test_servings_scale_and_are_clamped(user_client):
    set_profile(user_client)
    assert "2 l" in user_client.get("/meals/recipe/kheer?servings=8").get_data(as_text=True)
    page = user_client.get("/meals/recipe/kheer?servings=999").get_data(as_text=True)
    assert "<strong>12</strong>" in page
    page = user_client.get("/meals/recipe/kheer?servings=banana").get_data(as_text=True)
    assert "<strong>4</strong>" in page


def test_timers_and_label_reminder_are_present(user_client):
    set_profile(user_client)
    page = user_client.get("/meals/recipe/chicken-karahi").get_data(as_text=True)
    assert "timer-btn" in page and 'data-minutes="10"' in page
    assert "read ingredient labels" in page


def test_unknown_or_malformed_recipe_is_a_404(user_client):
    set_profile(user_client)
    assert user_client.get("/meals/recipe/does-not-exist").status_code == 404
    assert user_client.get("/meals/recipe/..%2F..%2Fetc").status_code == 404


# ------------------------------------------------ privacy and account ----
def test_download_my_data_includes_dietary_needs(user_client):
    set_profile(user_client, halal=True, allergies=["sesame"])
    data = user_client.get("/account/export").get_json()
    assert data["dietary_needs"]["halal"] is True and data["dietary_needs"]["allergies"] == ["sesame"]


def test_deleting_the_account_deletes_the_profile(user_client):
    set_profile(user_client, allergies=["egg"])
    user_client.post("/account/delete", data={"password": GOOD_PASSWORD})
    assert User.query.count() == 0 and DietProfile.query.count() == 0


def test_forms_enforce_csrf_when_enabled(seeded):
    from app import create_app
    from app.config import TestingConfig

    class Strict(TestingConfig):
        WTF_CSRF_ENABLED = True

    strict_app = create_app(Strict)
    with strict_app.app_context():
        db.create_all()
        c = strict_app.test_client()
        assert c.post("/meals/pick", data={}).status_code in (400, 302)
        assert c.post("/meals/profile", data={"allergies": ["milk"]}).status_code in (400, 302)


# ---------------------------------------------------------- encryption ----
def test_encryption_round_trip_and_tamper_detection(app):
    token = encrypt_json({"allergies": ["milk"]})
    assert "milk" not in token
    assert decrypt_json(token) == {"allergies": ["milk"]}
    with pytest.raises(UnreadableData):
        decrypt_json(token[:-4] + "AAAA")
    with pytest.raises(UnreadableData):
        decrypt_json("nonsense")


def test_a_different_key_cannot_read_the_data():
    from app import create_app
    from app.config import TestingConfig

    class KeyA(TestingConfig):
        SECRET_KEY = "key-a"

    class KeyB(TestingConfig):
        SECRET_KEY = "key-b"

    with create_app(KeyA).app_context():
        token = encrypt_json({"x": 1})
    with create_app(KeyB).app_context():
        with pytest.raises(UnreadableData):
            decrypt_json(token)


def test_key_rotation_keeps_old_data_readable():
    from cryptography.fernet import Fernet

    from app import create_app
    from app.config import TestingConfig

    old, new = Fernet.generate_key().decode(), Fernet.generate_key().decode()

    class Old(TestingConfig):
        DATA_ENCRYPTION_KEY = old

    class Rotated(TestingConfig):
        DATA_ENCRYPTION_KEY = f"{new},{old}"

    with create_app(Old).app_context():
        token = encrypt_json({"a": 1})
    with create_app(Rotated).app_context():
        assert decrypt_json(token) == {"a": 1}
        assert decrypt_json(encrypt_json({"b": 2})) == {"b": 2}


def test_an_invalid_encryption_key_stops_the_app_from_starting():
    from app import create_app
    from app.config import TestingConfig

    class Bad(TestingConfig):
        DATA_ENCRYPTION_KEY = "not-a-real-key"

    with pytest.raises(RuntimeError):
        create_app(Bad)
