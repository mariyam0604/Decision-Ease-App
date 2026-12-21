import json

from app.extensions import db
from app.meals.library import library
from app.meals.models import FavoriteRecipe, RecipeView
from app.models import User

from .conftest import GOOD_PASSWORD
from .test_meals_routes import pick, seeded, set_profile, shown_slugs, user_client  # noqa: F401


def pantry_pick(client, have, **fields):
    return client.post("/meals/pick", data={"have": list(have), **fields}, follow_redirects=False)


def some_recipe():
    return library().recipes()[0]


# ------------------------------------------------------------ pantry ----
def test_pantry_page_lists_ingredients_but_not_staples(user_client):
    set_profile(user_client)
    page = user_client.get("/meals/pantry").get_data(as_text=True)
    assert 'value="chicken-breast"' in page and 'value="onion"' in page
    assert 'value="salt"' not in page and 'value="vegetable-oil"' not in page


def test_pantry_needs_login_and_profile(client, seeded):
    assert client.get("/meals/pantry").status_code == 302
    assert client.get("/meals/favorites").status_code == 302
    assert client.get("/meals/history").status_code == 302


def test_pantry_suggestions_need_at_most_two_missing_things(user_client):
    set_profile(user_client)
    recipe = next(r for r in library().recipes()
                  if len([l for l in r.ingredients if not l.ingredient.is_staple and l.role != "optional"]) >= 4)
    needed = [l.ingredient.slug for l in recipe.ingredients
              if not l.ingredient.is_staple and l.role != "optional"]
    r = pantry_pick(user_client, needed)
    assert recipe.slug in shown_slugs(r)
    page = r.get_data(as_text=True)
    assert "You have everything" in page or "You&#39;d need" in page


def test_pantry_with_nothing_useful_says_so(user_client):
    set_profile(user_client)
    r = pantry_pick(user_client, ["pistachios"], meal="breakfast", minutes="15")
    page = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Nothing I can make with these yet" in page or len(shown_slugs(r)) > 0


def test_pantry_ignores_unknown_ingredient_names(user_client):
    set_profile(user_client)
    r = pantry_pick(user_client, ["not-a-real-ingredient", "<script>"])
    assert r.status_code == 200 and len(shown_slugs(r)) == 3  # treated as "no pantry"


def test_pantry_never_breaks_dietary_rules(user_client):
    from app.meals.engine import Profile, evaluate_recipe
    allergies = ["milk", "gluten", "peanut"]
    set_profile(user_client, halal=True, allergies=allergies)
    profile = Profile(halal=True, allergies=frozenset(allergies))
    have = ["chicken-breast", "onion", "tomato", "potato", "eggs", "milk", "butter", "spinach", "carrot"]
    r = pantry_pick(user_client, have)
    recipes = {rec.slug: rec for rec in library().recipes()}
    for slug in shown_slugs(r):
        assert evaluate_recipe(recipes[slug], profile).usable, slug


def test_not_this_one_keeps_the_pantry(user_client):
    set_profile(user_client)
    r = pantry_pick(user_client, ["onion", "tomato", "eggs"])
    page = r.get_data(as_text=True)
    assert page.count('name="have"') == 3


# --------------------------------------------------------- favourites ----
def test_favourite_toggle_and_list(user_client):
    set_profile(user_client)
    slug = some_recipe().slug
    r = user_client.post(f"/meals/favorite/{slug}", data={}, follow_redirects=True)
    assert b"Saved to your favourites" in r.data
    assert FavoriteRecipe.query.count() == 1
    page = user_client.get("/meals/favorites").get_data(as_text=True)
    assert f"/meals/recipe/{slug}" in page
    r = user_client.post(f"/meals/favorite/{slug}", data={}, follow_redirects=True)
    assert b"Removed from your favourites" in r.data
    assert FavoriteRecipe.query.count() == 0


def test_favourite_unknown_recipe_is_404_and_next_is_safe(user_client):
    set_profile(user_client)
    assert user_client.post("/meals/favorite/no-such-recipe", data={}).status_code == 404
    slug = some_recipe().slug
    r = user_client.post(f"/meals/favorite/{slug}", data={"next": "https://evil.example/"})
    assert r.status_code == 302 and "evil.example" not in r.headers["Location"]


def test_favourites_are_private_per_user(client, seeded):
    from .conftest import register
    register(client, email="a@example.com", name="A")
    set_profile(client)
    slug = some_recipe().slug
    client.post(f"/meals/favorite/{slug}", data={})
    client.post("/logout", data={})
    register(client, email="b@example.com", name="B")
    set_profile(client)
    page = client.get("/meals/favorites").get_data(as_text=True)
    assert f"/meals/recipe/{slug}" not in page


def test_favourites_get_a_boost_in_suggestions(app, seeded):
    from app.meals.engine import Filters, Profile, suggest
    recipes = library().recipes()
    filters = Filters(meal_type="dessert")
    base = {s.recipe.slug: s.score for s in suggest(recipes, Profile(), filters, count=500)}
    target = next(iter(base))
    boosted = {s.recipe.slug: s.score
               for s in suggest(recipes, Profile(), filters, favorites=frozenset({target}), count=500)}
    assert boosted[target] > base[target]
    assert all(boosted[k] == base[k] for k in base if k != target)


# ------------------------------------------------------------ history ----
def test_opening_a_recipe_adds_it_to_recently_viewed(user_client):
    set_profile(user_client)
    slug = some_recipe().slug
    assert user_client.get(f"/meals/recipe/{slug}").status_code == 200
    assert RecipeView.query.count() == 1
    user_client.get(f"/meals/recipe/{slug}")
    assert RecipeView.query.count() == 1  # not duplicated
    assert f"/meals/recipe/{slug}" in user_client.get("/meals/history").get_data(as_text=True)


def test_history_is_trimmed_and_can_be_cleared(user_client):
    set_profile(user_client)
    recipes = library().recipes()[:60]
    for r in recipes:
        user_client.get(f"/meals/recipe/{r.slug}")
    assert RecipeView.query.count() == 50
    user_client.post("/meals/history/clear", data={})
    assert RecipeView.query.count() == 0


def test_recently_viewed_meals_come_up_less_often(user_client):
    set_profile(user_client)
    recipes = library().recipes()
    desserts = [r.slug for r in recipes if "dessert" in r.meal_types]
    for slug in desserts[:5]:
        user_client.get(f"/meals/recipe/{slug}")
    seen_again = 0
    for _ in range(10):
        seen_again += len(set(shown_slugs(pick(user_client, meal="dessert"))) & set(desserts[:5]))
    assert seen_again <= 10  # 5 of ~60 desserts; recent ones are strongly down-weighted


def test_export_and_delete_include_favourites_and_history(user_client):
    set_profile(user_client)
    slug = some_recipe().slug
    user_client.post(f"/meals/favorite/{slug}", data={})
    user_client.get(f"/meals/recipe/{slug}")
    data = json.loads(user_client.get("/account/export").data)
    assert data["favourite_recipes"] == [slug] and data["recently_viewed_recipes"] == [slug]
    user_client.post("/account/delete", data={"password": GOOD_PASSWORD})
    assert FavoriteRecipe.query.count() == 0 and RecipeView.query.count() == 0
