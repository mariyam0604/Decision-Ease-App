import io
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import User
from app.wardrobe import routes as wr
from app.wardrobe import weather
from app.wardrobe.catalog import COLOURS
from app.wardrobe.models import WardrobeItem, WardrobePhoto, WardrobeProfile

from .conftest import GOOD_PASSWORD, register


@pytest.fixture()
def me(client):
    register(client)
    return client


def jpeg(size=(600, 400), colour=(30, 60, 160)):
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, "JPEG")
    return buf.getvalue()


def add(client, kind="shirt", colour="navy", pattern="solid", photo=None, **extra):
    data = {"kind": kind, "colour": colour, "pattern": pattern, **extra}
    if photo is not None:
        data["photo"] = (io.BytesIO(photo), "shirt.jpg")
    return client.post("/wardrobe/add", data=data, content_type="multipart/form-data", follow_redirects=True)


def fill(client):
    for kind, colour in (("shirt", "navy"), ("tshirt", "white"), ("jeans", "denim"), ("chinos", "beige"),
                         ("sneakers", "white"), ("loafers", "brown"), ("sweater", "grey"), ("coat", "black")):
        add(client, kind, colour)


# --------------------------------------------------------------- access ----
def test_everything_needs_login(client):
    for path in ("/wardrobe", "/wardrobe/items", "/wardrobe/add", "/wardrobe/style", "/wardrobe/settings",
                 "/wardrobe/items/1/edit", "/wardrobe/items/1/style", "/wardrobe/photo/1/thumb"):
        r = client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path
    for path in ("/wardrobe/pick", "/wardrobe/add", "/wardrobe/worn", "/wardrobe/items/1/delete", "/wardrobe/settings"):
        r = client.post(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path


def test_navigation_points_to_the_real_wardrobe(me):
    page = me.get("/").get_data(as_text=True)
    assert 'href="/wardrobe"' in page and "Coming soon" not in me.get("/wardrobe").get_data(as_text=True)


def test_pages_render(me):
    fill(me)
    for path in ("/wardrobe", "/wardrobe/items", "/wardrobe/add", "/wardrobe/style", "/wardrobe/settings", "/wardrobe/items/1/edit"):
        assert me.get(path).status_code == 200, path
    assert me.get("/wardrobe/items/1/style").status_code == 200
    assert me.post("/wardrobe/pick", data={}).status_code == 200


def test_every_colour_has_a_swatch_style():
    css = (Path(wr.__file__).parents[1] / "static/css/wardrobe.css").read_text()
    for slug, (_label, hex_code, _hue) in COLOURS.items():
        assert re.search(rf"\.sw-{slug}\s*\{{\s*background:\s*{re.escape(hex_code)}", css, re.I), slug


def test_wardrobe_pages_use_no_inline_styles_or_scripts(me):
    fill(me)
    for path in ("/wardrobe", "/wardrobe/items", "/wardrobe/add", "/wardrobe/settings"):
        html = me.get(path).get_data(as_text=True)
        assert " style=" not in html and "<script>" not in html and " onclick=" not in html, path
    html = me.post("/wardrobe/pick", data={}).get_data(as_text=True)
    assert " style=" not in html


# ---------------------------------------------------------------- adding ----
def test_adding_a_piece_without_a_photo(me):
    r = add(me)
    assert r.status_code == 200 and "Styling your" in r.get_data(as_text=True)
    item = WardrobeItem.query.one()
    assert (item.kind, item.colour, item.pattern) == ("shirt", "navy", "solid") and item.photo is None


@pytest.mark.parametrize("data,message", [
    ({"kind": "", "colour": "navy"}, "what kind"),
    ({"kind": "shirt", "colour": ""}, "main colour"),
    ({"kind": "spaceship", "colour": "navy"}, "what kind"),
    ({"kind": "shirt", "colour": "ultraviolet"}, "main colour"),
])
def test_bad_choices_are_refused(me, data, message):
    r = me.post("/wardrobe/add", data=data, content_type="multipart/form-data", follow_redirects=True)
    assert message in r.get_data(as_text=True) and WardrobeItem.query.count() == 0


def test_unknown_pattern_falls_back_to_solid(me):
    add(me, pattern="<script>")
    assert WardrobeItem.query.one().pattern == "solid"


def test_photo_is_stored_small_and_served_only_to_its_owner(me):
    add(me, photo=jpeg(size=(3000, 2000)))
    photo = WardrobePhoto.query.one()
    assert Image.open(io.BytesIO(bytes(photo.display))).format == "WEBP"
    r = me.get(f"/wardrobe/photo/{photo.item_id}/thumb")
    assert r.status_code == 200 and r.mimetype == "image/webp"
    assert "private" in r.headers["Cache-Control"] and r.headers["ETag"]
    assert me.get(f"/wardrobe/photo/{photo.item_id}/huge").status_code == 404
    assert me.get("/wardrobe/photo/9999/thumb").status_code == 404


def test_photo_uses_etag_so_the_browser_keeps_its_copy(me):
    add(me, photo=jpeg())
    first = me.get("/wardrobe/photo/1/thumb")
    again = me.get("/wardrobe/photo/1/thumb", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304 and not again.get_data()


@pytest.mark.parametrize("junk", [b"not a photo", b"GIF89a" + b"0" * 100, b""])
def test_non_photos_are_refused_and_nothing_is_saved(me, junk):
    r = add(me, photo=junk)
    assert WardrobeItem.query.count() == 0 and WardrobePhoto.query.count() == 0
    assert "photo" in r.get_data(as_text=True).lower() or r.status_code == 200


def test_oversized_uploads_get_a_friendly_page(me):
    big = b"\xff\xd8" + b"0" * (11 * 1024 * 1024)
    r = me.post("/wardrobe/add", data={"kind": "shirt", "colour": "navy", "photo": (io.BytesIO(big), "x.jpg")},
                content_type="multipart/form-data")
    assert r.status_code == 413 and "too big" in r.get_data(as_text=True)


def test_item_cap(me, monkeypatch):
    monkeypatch.setattr(wr, "MAX_ITEMS", 2)
    for _ in range(3):
        add(me)
    assert WardrobeItem.query.count() == 2


def test_photo_space_cap(me, monkeypatch):
    add(me, photo=jpeg())
    monkeypatch.setattr(wr, "MAX_PHOTO_BYTES_PER_PERSON", 10)
    r = add(me, kind="jeans", colour="denim", photo=jpeg())
    assert "photo space" in r.get_data(as_text=True) and WardrobeItem.query.count() == 1


def test_edit_replace_and_remove_photo(me):
    add(me, photo=jpeg())
    me.post("/wardrobe/items/1/edit", data={"kind": "blouse", "colour": "pink", "pattern": "striped",
                                            "photo": (io.BytesIO(jpeg(colour=(250, 10, 10))), "n.jpg")},
            content_type="multipart/form-data")
    item = WardrobeItem.query.one()
    assert (item.kind, item.colour, item.pattern) == ("blouse", "pink", "striped") and item.photo is not None
    me.post("/wardrobe/items/1/edit", data={"kind": "blouse", "colour": "pink", "remove_photo": "on",
                                            "photo": (io.BytesIO(b""), "")}, content_type="multipart/form-data")
    assert WardrobePhoto.query.count() == 0


def test_delete_removes_item_and_photo(me):
    add(me, photo=jpeg())
    me.post("/wardrobe/items/1/delete")
    assert WardrobeItem.query.count() == 0 and WardrobePhoto.query.count() == 0


# ------------------------------------------------------------- outfits ----
def test_pick_gives_outfits_and_never_repeats_skipped_ones(me):
    fill(me)
    html = me.post("/wardrobe/pick", data={"occasion": "work", "weather": "mild"}).get_data(as_text=True)
    assert "Wear this today" in html
    key = re.search(r'name="skipped" value="([^"]+)"', html).group(1)
    again = me.post("/wardrobe/pick", data={"occasion": "work", "weather": "mild", "skipped": key}).get_data(as_text=True)
    assert key not in re.findall(r'name="skipped" value="([^"]+)"', again)[:1]


def test_new_person_with_no_clothes_still_gets_a_full_outfit(me):
    html = me.post("/wardrobe/pick", data={"occasion": "work", "weather": "mild"}).get_data(as_text=True)
    assert "Wear this today" in html and "Suggested" in html and "Built from what you picked" in html
    assert "couldn" not in html and "Not enough" not in html
    assert WardrobeItem.query.count() == 0


def test_just_pick_works_the_first_time_for_a_new_person(me):
    r = me.post("/wardrobe/pick", data={})
    assert r.status_code == 200 and "Wear this today" in r.get_data(as_text=True)


def test_suggested_pieces_are_marked_and_owned_ones_are_used_first(me):
    add(me, "shirt", "white")
    add(me, "chinos", "beige")
    add(me, "loafers", "brown")
    html = me.post("/wardrobe/pick", data={"occasion": "work", "weather": "mild"}).get_data(as_text=True)
    assert "In your wardrobe" in html and "We use your clothes first" in html


def test_not_this_one_works_without_any_clothes(me):
    html = me.post("/wardrobe/pick", data={"occasion": "party", "weather": "warm"}).get_data(as_text=True)
    key = re.search(r'name="skipped" value="([^"]+)"', html).group(1)
    again = me.post("/wardrobe/pick", data={"occasion": "party", "weather": "warm", "skipped": key}).get_data(as_text=True)
    assert key not in re.findall(r'name="skipped" value="([^"]+)"', again)[:1]


def test_wearing_a_suggested_outfit_saves_nothing_odd(me):
    html = me.post("/wardrobe/pick", data={}).get_data(as_text=True)
    ids = re.search(r'name="ids" value="([^"]*)"', html).group(1)
    assert "-" not in ids
    assert me.post("/wardrobe/worn", data={"ids": ids}, follow_redirects=True).status_code == 200


def test_saving_your_style_goes_back_to_wardrobe(me):
    r = me.post("/wardrobe/settings", data={"action": "save", "modest": "on"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/wardrobe")


def test_choosing_a_place_stays_on_settings(me):
    r = me.post("/wardrobe/settings", data={"action": "use_location", "lat": "10", "lon": "10"})
    assert r.headers["Location"].endswith("/wardrobe/settings")


def test_junk_filters_do_not_break_pick(me):
    fill(me)
    r = me.post("/wardrobe/pick", data={"occasion": "<b>", "weather": "volcano", "skipped": "x" * 5000})
    assert r.status_code == 200


def test_worn_updates_only_my_pieces_and_ignores_junk(me):
    add(me)
    r = me.post("/wardrobe/worn", data={"ids": "1,abc,999"}, follow_redirects=True)
    assert r.status_code == 200 and WardrobeItem.query.one().last_worn_at is not None


def test_style_one_unsaved_piece_saves_nothing(me):
    fill(me)
    before = WardrobeItem.query.count()
    r = me.post("/wardrobe/style", data={"kind": "scarf", "colour": "maroon", "pattern": "printed"})
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "Styling your" in html and "What to pair it with" in html
    assert WardrobeItem.query.count() == before


def test_modest_profile_blocks_an_uncovered_piece(me):
    me.post("/wardrobe/settings", data={"action": "save", "modest": "on"})
    html = me.post("/wardrobe/style", data={"kind": "tank", "colour": "pink"}).get_data(as_text=True)
    assert "isn&#39;t a covered style" in html or "isn't a covered style" in html


# -------------------------------------------------------------- settings ----
def test_style_settings_are_saved_encrypted(me):
    me.post("/wardrobe/settings", data={"action": "save", "cultures": ["pakistani", "nonsense"], "vibes": ["minimal"], "modest": "on"})
    row = WardrobeProfile.query.one()
    assert "pakistani" not in row.data_enc and "minimal" not in row.data_enc
    assert row.data()["cultures"] == ["pakistani"] and row.data()["modest"] is True
    html = me.get("/wardrobe/settings").get_data(as_text=True)
    assert re.search(r'value="pakistani"\s+checked', html) and "nonsense" not in html


def test_unreadable_profile_does_not_crash(me):
    me.post("/wardrobe/settings", data={"action": "save", "modest": "on"})
    WardrobeProfile.query.one().data_enc = "garbage"
    db.session.commit()
    assert me.get("/wardrobe/settings").status_code == 200 and me.get("/wardrobe").status_code == 200


def test_place_search_choose_and_clear(me, monkeypatch):
    monkeypatch.setattr(weather, "search_places", lambda name: [weather.Place("Lahore, Punjab, Pakistan", 31.55, 74.34)])
    html = me.post("/wardrobe/settings", data={"action": "search", "city": "lahore"}).get_data(as_text=True)
    assert "Lahore, Punjab, Pakistan" in html
    me.post("/wardrobe/settings", data={"action": "choose_place", "place": "31.55|74.34|Lahore, Punjab, Pakistan"})
    assert WardrobeProfile.query.one().data()["place"]["lat"] == 31.55
    me.post("/wardrobe/settings", data={"action": "clear_place"})
    assert WardrobeProfile.query.one().data()["place"] is None


@pytest.mark.parametrize("value", ["999|10|x", "abc|def|x", "10|10", ""])
def test_bad_places_are_ignored(me, value):
    me.post("/wardrobe/settings", data={"action": "choose_place", "place": value})
    assert WardrobeProfile.query.one().data()["place"] is None


def test_location_button_rounds_coordinates(me):
    me.post("/wardrobe/settings", data={"action": "use_location", "lat": "31.123456", "lon": "74.987654"})
    place = WardrobeProfile.query.one().data()["place"]
    assert (place["lat"], place["lon"]) == (31.12, 74.99)


def test_automatic_weather_is_used_and_failure_is_handled(me, monkeypatch):
    fill(me)
    me.post("/wardrobe/settings", data={"action": "use_location", "lat": "31.5", "lon": "74.3"})
    monkeypatch.setattr(weather, "forecast", lambda lat, lon: weather.Weather(temp=4.0, rain=True, low=1.0, high=7.0))
    html = me.post("/wardrobe/pick", data={"weather": ""}).get_data(as_text=True)
    assert "1.0° to 7.0°" in html or "1° to 7°" in html or "rain likely" in html
    monkeypatch.setattr(weather, "forecast", lambda lat, lon: None)
    assert me.post("/wardrobe/pick", data={"weather": ""}).status_code == 200


# -------------------------------------------------------------- weather ----
def test_forecast_parsing_and_failure(monkeypatch):
    weather.clear_cache()
    payload = {"daily": {"temperature_2m_max": [20.0], "temperature_2m_min": [10.0],
                         "apparent_temperature_max": [19.0], "apparent_temperature_min": [9.0],
                         "precipitation_probability_max": [80], "precipitation_sum": [2.0]}}
    monkeypatch.setattr(weather, "_get_json", lambda url, params: payload)
    w = weather.forecast(31.5, 74.3)
    assert w is not None and w.rain is True and 5 < w.temp < 25
    weather.clear_cache()
    monkeypatch.setattr(weather, "_get_json", lambda url, params: (_ for _ in ()).throw(OSError("down")))
    assert weather.forecast(31.5, 74.3) is None
    assert weather.forecast(999, 0) is None


def test_place_search_failure_gives_empty_list(monkeypatch):
    monkeypatch.setattr(weather, "_get_json", lambda url, params: (_ for _ in ()).throw(OSError("down")))
    assert weather.search_places("lahore") == [] and weather.search_places("a") == []


# -------------------------------------------------------------- privacy ----
def test_people_cannot_see_or_change_each_others_clothes():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
    mine, other = app.test_client(), app.test_client()
    register(mine)
    register(other, email="omar@example.com", name="Omar")
    add(mine, "kurta", "teal", photo=jpeg())
    for method, path in (("get", "/wardrobe/items/1/edit"), ("post", "/wardrobe/items/1/edit"),
                         ("post", "/wardrobe/items/1/delete"), ("get", "/wardrobe/items/1/style"),
                         ("get", "/wardrobe/photo/1/thumb"), ("get", "/wardrobe/photo/1/display")):
        r = getattr(other, method)(path) if method == "get" else other.post(path, data={"kind": "shirt", "colour": "red"})
        assert r.status_code == 404, path
    other.post("/wardrobe/worn", data={"ids": "1"})
    assert "Teal kurta" not in other.get("/wardrobe/items").get_data(as_text=True)
    assert other.get("/wardrobe/photo/1/thumb", headers={"If-None-Match": "*"}).status_code == 404
    with app.app_context():
        item = db.session.get(WardrobeItem, 1)
        assert item is not None and item.kind == "kurta" and item.last_worn_at is None and item.photo is not None
        db.drop_all()


def test_export_includes_wardrobe_and_deleting_the_account_removes_it(app, me):
    add(me, "kurta", "teal", photo=jpeg())
    me.post("/wardrobe/settings", data={"action": "save", "cultures": ["pakistani"], "modest": "on"})
    data = json.loads(me.get("/account/export").get_data(as_text=True))
    assert data["wardrobe_items"][0]["kind"] == "kurta"
    assert data["wardrobe_items"][0]["photo"].startswith("data:image/webp;base64,")
    assert data["wardrobe_style"]["cultures"] == ["pakistani"] and data["wardrobe_style"]["modest"] is True
    me.post("/account/delete", data={"password": GOOD_PASSWORD}, follow_redirects=True)
    assert User.query.count() == 0
    assert WardrobeItem.query.count() == 0 and WardrobePhoto.query.count() == 0 and WardrobeProfile.query.count() == 0


def test_shop_preference_is_saved_and_shown(me):
    me.post("/wardrobe/settings", data={"action": "save", "shop": "men"})
    assert WardrobeProfile.query.one().data()["shop"] == "men"
    assert re.search(r'value="men"\s+checked', me.get("/wardrobe/settings").get_data(as_text=True))
    me.post("/wardrobe/settings", data={"action": "save", "shop": "junk"})
    assert WardrobeProfile.query.one().data()["shop"] == "any"


def test_mens_preference_changes_suggestions_for_a_new_person(me):
    me.post("/wardrobe/settings", data={"action": "save", "shop": "men"})
    html = me.post("/wardrobe/pick", data={"occasion": "party", "weather": "warm"}).get_data(as_text=True).lower()
    assert "blouse" not in html and "skirt" not in html and "heels" not in html


def test_polo_ideas_page_has_no_traditional_pieces(me):
    html = me.post("/wardrobe/style", data={"kind": "polo", "colour": "maroon"}).get_data(as_text=True)
    assert "Shalwar" not in html and "Khussa" not in html and "Dupatta" not in html


def test_every_outfit_shown_can_be_chosen(me):
    html = me.post("/wardrobe/pick", data={"occasion": "date", "weather": "warm"}).get_data(as_text=True)
    assert html.count("wardrobe/worn") == 3  # the main outfit and both alternatives
    assert "I&#39;ll wear this one" in html or "I'll wear this one" in html
