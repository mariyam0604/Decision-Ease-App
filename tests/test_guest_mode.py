"""Trying the app without an account: it works, nothing is stored, and saving things asks for an account."""
import re

import pytest

from app import guest
from app.extensions import db
from app.meals import seed
from app.meals.models import DietProfile, FavoriteRecipe, RecipeView
from app.models import User
from app.tasks.models import Task
from app.wardrobe.models import WardrobeItem, WardrobePhoto, WardrobeProfile

from .conftest import GOOD_PASSWORD, login, register

SLUG = re.compile(r"/meals/recipe/([a-z0-9-]+)")


@pytest.fixture()
def seeded(app):
    seed.seed_database()


def counts():
    return {m.__name__: db.session.query(m).count()
            for m in (WardrobeItem, WardrobePhoto, WardrobeProfile, DietProfile, RecipeView, FavoriteRecipe, Task)}


def guest_diet(client, **extra):
    data = {"allergies": extra.pop("allergies", [])}
    data.update({k: "on" for k, v in extra.items() if v})
    return client.post("/meals/profile", data=data)


# ------------------------------------------------------------ wardrobe ----
def test_guest_can_get_an_outfit_without_an_account(client):
    assert client.get("/wardrobe").status_code == 200
    r = client.post("/wardrobe/pick", data={"occasion": "date", "weather": "warm"})
    assert r.status_code == 200 and b"wear this" in r.data
    assert b"Create a free account" in r.data


def test_guest_can_style_one_piece(client):
    assert client.get("/wardrobe/style").status_code == 200
    r = client.post("/wardrobe/style", data={"kind": "shirt", "colour": "navy", "pattern": "solid"}, follow_redirects=True)
    assert r.status_code == 200


def test_guest_style_is_session_only_and_used(client):
    r = client.post("/wardrobe/settings", data={"action": "save", "cultures": ["pakistani"], "vibes": ["classic"],
                                                 "modest": "on", "shop": "womens"}, follow_redirects=False)
    assert r.status_code == 302 and r.headers["Location"].endswith("/wardrobe")
    page = client.get("/wardrobe")
    assert b"pakistani" in page.data.lower() and b"modest" in page.data.lower()
    assert counts()["WardrobeProfile"] == 0


def test_guest_home_hides_account_only_links_and_shows_prompt(client):
    page = client.get("/wardrobe").data
    assert b"Add a piece" not in page and b"My clothes" not in page
    assert b"Create a free account" in page
    settings = client.get("/wardrobe/settings").data
    assert b"Weather location" not in settings


def test_guest_cannot_search_for_a_city(client):
    r = client.post("/wardrobe/settings", data={"action": "search", "city": "Lahore"}, follow_redirects=True)
    assert b"Create a free account to check the weather" in r.data


def test_guest_wardrobe_routes_that_save_need_an_account(client):
    for path in ("/wardrobe/items", "/wardrobe/add", "/wardrobe/items/1/edit", "/wardrobe/items/1/style",
                 "/wardrobe/photo/1/thumb"):
        r = client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path


def test_guest_wearing_an_outfit_saves_nothing(client):
    r = client.post("/wardrobe/worn", data={"ids": "1,2"}, follow_redirects=True)
    assert r.status_code == 200 and counts()["WardrobeItem"] == 0


# --------------------------------------------------------------- meals ----
def test_guest_must_answer_the_dietary_question_first(client, seeded):
    r = client.post("/meals/pick", data={})
    assert r.status_code == 302 and "/meals/profile" in r.headers["Location"]
    assert b"First, your dietary needs" in client.get("/meals").data


def test_guest_gets_meals_after_answering_and_nothing_is_stored(client, seeded):
    assert guest_diet(client).status_code == 302
    r = client.post("/meals/pick", data={})
    assert r.status_code == 200 and SLUG.search(r.get_data(as_text=True))
    slug = SLUG.search(r.get_data(as_text=True)).group(1)
    assert client.get(f"/meals/recipe/{slug}").status_code == 200
    assert client.get("/meals/pantry").status_code == 200
    assert all(v == 0 for v in counts().values()), counts()


def test_guest_allergies_are_respected(client, seeded):
    from app.meals.engine import Profile, evaluate_recipe
    from app.meals.library import library
    guest_diet(client, halal=True, allergies=["milk"])
    seen = set()
    for _ in range(6):
        body = client.post("/meals/pick", data={}).get_data(as_text=True)
        seen.update(SLUG.findall(body))
    assert seen
    profile = Profile(halal=True, allergies=frozenset({"milk"}))
    for slug in seen:
        assert evaluate_recipe(library().get(slug), profile).usable, slug


def test_guest_favourites_and_history_need_an_account(client, seeded):
    guest_diet(client)
    for method, url in (("get", "/meals/favorites"), ("get", "/meals/history"),
                        ("post", "/meals/favorite/kheer"), ("post", "/meals/history/clear")):
        r = getattr(client, method)(url)
        assert r.status_code == 302 and "/register" in r.headers["Location"], url
    page = client.get("/meals").data
    assert b"My favourites" not in page and b"Recently viewed" not in page


def test_guest_recipe_page_offers_sign_up_not_a_save_button(client, seeded):
    guest_diet(client)
    slug = SLUG.search(client.post("/meals/pick", data={}).get_data(as_text=True)).group(1)
    page = client.get(f"/meals/recipe/{slug}").data
    assert b"Save to favourites" not in page and b"Create a free account" in page


def test_a_tampered_guest_cookie_cannot_slip_in_bad_values(client, seeded):
    with client.session_transaction() as s:
        s["guest_diet"] = {"halal": "yes", "vegetarian": 1, "strict_allergies": None, "allergies": ["milk", "nonsense", 5]}
        s["guest_style"] = {"cultures": ["pakistani", "x"], "vibes": "classic", "modest": "no", "shop": "evil", "place": {"name": "x"}}
    with client:
        assert client.get("/meals").status_code == 200 and client.get("/wardrobe").status_code == 200
        d = guest.get_diet()
        assert d["allergies"] == ["milk"] and d["halal"] is True
        st = guest.get_style()
        assert st["place"] is None and st["cultures"] == ["pakistani"] and st["vibes"] == [] and st["shop"] == "any"


# --------------------------------------------------------------- tasks ----
def test_guest_sees_tasks_preview_only(client):
    r = client.get("/tasks")
    assert r.status_code == 200 and b"Tasks need a free account" in r.data
    for path in ("/tasks/all", "/tasks/done", "/tasks/calendar.ics"):
        assert client.get(path).status_code == 302
    for path in ("/tasks/add", "/tasks/pick"):
        assert client.post(path).status_code == 302
    assert counts()["Task"] == 0


# ----------------------------------------------------------- carry-over ----
def test_guest_choices_move_into_a_new_account(client, seeded):
    guest_diet(client, halal=True, allergies=["peanut"])
    client.post("/wardrobe/settings", data={"action": "save", "cultures": ["korean"], "modest": "on", "shop": "men"})
    register(client)
    user = User.query.filter_by(email="sara@example.com").one()
    assert DietProfile.query.filter_by(user_id=user.id).count() == 1
    assert WardrobeProfile.query.filter_by(user_id=user.id).count() == 1
    from app.meals.profile import profile_data
    from app.wardrobe.profile import load_style
    d = profile_data(user)
    assert d["halal"] and d["allergies"] == ["peanut"]
    s = load_style(user)
    assert s["cultures"] == ["korean"] and s["modest"] and s["shop"] == "men"
    with client.session_transaction() as sess:
        assert "guest_diet" not in sess and "guest_style" not in sess


def test_next_works_on_register_and_login(client):
    r = client.post("/register?next=/meals", data={"display_name": "Sara", "email": "sara@example.com",
                                                    "password": GOOD_PASSWORD, "confirm": GOOD_PASSWORD})
    assert r.status_code == 302 and r.headers["Location"].endswith("/meals")
    client.post("/logout")
    r = client.post("/login?next=/wardrobe", data={"email": "sara@example.com", "password": GOOD_PASSWORD})
    assert r.status_code == 302 and r.headers["Location"].endswith("/wardrobe")
    r = client.post("/login?next=https://evil.example", data={"email": "sara@example.com", "password": GOOD_PASSWORD})
    assert "evil.example" not in r.headers["Location"]


def test_members_are_unaffected(client, seeded):
    register(client)
    assert client.get("/meals").status_code == 200
    assert client.get("/meals/favorites").status_code == 302 and "/meals/profile" in client.get("/meals/favorites").headers["Location"]
    assert b"Add a piece" in client.get("/wardrobe").data
    assert b"Weather location" in client.get("/wardrobe/settings").data
    assert b"Tasks need a free account" not in client.get("/tasks").data
    assert b"Create a free account" not in client.get("/wardrobe").data
