from datetime import date

import pytest

from app.wardrobe import catalog as c
from app.wardrobe import engine as e
from app.wardrobe.engine import Context, Piece


def P(id, kind, colour, pattern="solid", last=None):
    return Piece(id, kind, colour, pattern, last)


WARDROBE = [
    P(1, "shirt", "navy"), P(2, "tshirt", "white"), P(3, "jeans", "denim"), P(4, "chinos", "beige"),
    P(5, "sneakers", "white"), P(6, "loafers", "brown"), P(7, "denim-jacket", "denim"), P(8, "sweater", "grey"), P(15, "coat", "black"),
    P(9, "kurta", "teal"), P(10, "shalwar", "white"), P(11, "khussa", "brown"), P(12, "dupatta", "maroon"),
    P(13, "tank", "pink"), P(14, "shorts", "khaki"),
]


def ctx(**kw):
    return Context(today=date(2026, 6, 1), **kw)


def test_catalog_is_consistent():
    assert all(slug in c.COLOURS for slug in c.COLOUR_TIPS)
    assert set(c.PATTERNS) >= {"solid"}
    for k in c.KINDS.values():
        assert k.category in c.CATEGORIES
        assert k.modest in ("y", "o", "n")
        assert all(x in c.CULTURES for x in k.cultures)
    for slug, (_label, _colours, kinds, _tip) in c.CULTURES.items():
        assert all(k in c.KINDS for k in kinds.split()), slug


def test_colour_scores_are_sensible():
    assert c.colour_score("navy", "beige") > c.colour_score("red", "green")
    assert c.colour_score("black", "white") >= 80
    assert 0 <= c.colour_score("blue", "orange") <= 100


def test_every_outfit_is_wearable():
    for temp in (35, 22, 10, 0):
        for o in e.suggest_outfits(WARDROBE, ctx(temp=temp)):
            slots = set(o.pieces)
            assert ("top" in slots and "bottom" in slots) or "onepiece" in slots


def test_hot_weather_avoids_heavy_layers():
    for o in e.suggest_outfits(WARDROBE, ctx(temp=36), count=3):
        assert "outer" not in o.pieces


def test_cold_weather_adds_a_layer_or_says_so():
    for o in e.suggest_outfits(WARDROBE, ctx(temp=2), count=3):
        assert "outer" in o.pieces or any(g.slot == "outer" for g in o.gaps) or any(
            p.info.warmth >= 2 for p in o.pieces.values())


def test_modest_never_shows_uncovered_pieces():
    for temp in (35, 20, 8):
        for o in e.suggest_outfits(WARDROBE, ctx(temp=temp, modest=True), count=3):
            for p in o.pieces.values():
                assert p.info.modest != "n", p.kind


def test_modest_with_an_uncovered_anchor_returns_nothing():
    anchor = P(None, "tank", "pink")
    assert not e.modest_allowed(anchor)
    assert e.suggest_outfits(WARDROBE, ctx(modest=True), anchor=anchor) == []


def test_dupatta_only_with_south_asian_pieces():
    for o in e.suggest_outfits(WARDROBE, ctx(temp=22), count=3):
        kinds = {p.kind for p in o.pieces.values()}
        if "dupatta" in kinds:
            assert kinds & {"kurta", "kurti", "shalwar", "shalwar-set", "palazzo"}


def test_anchor_is_always_in_the_outfit():
    anchor = P(1, "shirt", "navy")
    outs = e.suggest_outfits(WARDROBE, ctx(temp=20), anchor=anchor)
    assert outs
    assert all(1 in o.ids for o in outs)


def test_unsaved_anchor_is_used_and_missing_pieces_become_gaps():
    anchor = P(None, "shirt", "navy")
    outs = e.suggest_outfits([P(1, "jeans", "denim")], ctx(), anchor=anchor)
    assert outs and any(p.id is None for p in outs[0].pieces.values())
    assert any(g.slot == "shoes" for g in outs[0].gaps)


def test_gaps_name_something_to_look_for():
    outs = e.suggest_outfits([P(1, "shirt", "navy")], ctx())
    gap = next(g for o in outs for g in o.gaps if g.slot == "bottom")
    assert gap.colours and gap.kinds


def test_skipped_outfits_are_not_repeated():
    first = e.suggest_outfits(WARDROBE, ctx(temp=20), count=1)[0]
    again = e.suggest_outfits(WARDROBE, ctx(temp=20), skipped=[first.key], count=3)
    assert all(o.key != first.key for o in again)


def test_alternatives_differ():
    outs = e.suggest_outfits(WARDROBE, ctx(temp=20), count=3)
    assert len({o.key for o in outs}) == len(outs)


def test_suggestions_are_steady_within_a_day():
    a = [o.key for o in e.suggest_outfits(WARDROBE, ctx(temp=20))]
    b = [o.key for o in e.suggest_outfits(WARDROBE, ctx(temp=20))]
    assert a == b


def test_festive_culture_prefers_traditional_pieces():
    outs = e.suggest_outfits(WARDROBE, ctx(temp=22, occasion="festive", cultures=frozenset({"pakistani"})))
    assert {p.kind for p in outs[0].pieces.values()} & {"kurta", "shalwar", "khussa", "dupatta"}


def test_nothing_to_wear_gives_no_outfits():
    assert e.suggest_outfits([], ctx()) == []
    assert e.suggest_outfits([P(1, "sneakers", "white")], ctx()) == []


def test_pairing_ideas_list_every_needed_slot():
    anchor = P(None, "shirt", "navy")
    ideas = e.pairing_ideas(anchor, WARDROBE, ctx())
    slots = {i["slot"] for i in ideas}
    assert {"bottom", "shoes"} <= slots
    assert "top" not in slots
    bottom = next(i for i in ideas if i["slot"] == "bottom")
    assert bottom["colours"] and bottom["kinds"]
    assert all(p.slot == "bottom" for p in bottom["owned"])


def test_pairing_ideas_say_when_you_own_nothing_suitable():
    ideas = e.pairing_ideas(P(None, "shirt", "navy"), [], ctx())
    assert all(i["have_none"] and not i["owned"] for i in ideas)


def test_style_tips_exist_for_every_kind_and_colour():
    for k in c.KINDS:
        for col in ("navy", "red"):
            assert e.style_tip(P(None, k, col))


def test_weather_choices():
    assert e.weather_from_choice("hot") > e.weather_from_choice("cold")
    assert e.weather_from_choice("nope") is None


@pytest.mark.parametrize("modest", [True, False])
def test_shopping_query(modest):
    q = e.shopping_query("Navy", "Shirt", modest)
    assert "navy" in q and "shirt" in q and (("modest" in q) == modest)


# ----------------------------------------------- suggestions with no clothes ----
def test_empty_wardrobe_still_gets_complete_outfits():
    for occasion in c.OCCASIONS:
        for temp in (34, 22, 8, 0):
            outs = e.suggest_outfits([], ctx(temp=temp, occasion=occasion), fill=True)
            assert len(outs) == 3, (occasion, temp)
            for o in outs:
                assert ("top" in o.pieces and "bottom" in o.pieces) or "onepiece" in o.pieces
                assert "shoes" in o.pieces
                assert all(p.id < 0 for p in o.pieces.values())
                assert o.ids == []


def test_without_fill_an_empty_wardrobe_gives_nothing():
    assert e.suggest_outfits([], ctx()) == []


def test_filled_suggestions_respect_modest():
    for temp in (34, 20, 6):
        for o in e.suggest_outfits([], ctx(temp=temp, modest=True), fill=True):
            assert all(p.info.modest != "n" for p in o.pieces.values())


def test_filled_suggestions_follow_the_chosen_culture():
    outs = e.suggest_outfits([], ctx(temp=24, occasion="festive", cultures=frozenset({"pakistani"})), fill=True)
    assert any({p.kind for p in o.pieces.values()} & {"kurta", "shalwar", "shalwar-set", "khussa"} for o in outs)


def test_filled_suggestions_fit_the_weather():
    hot = e.suggest_outfits([], ctx(temp=36), fill=True)
    cold = e.suggest_outfits([], ctx(temp=1), fill=True)
    assert all(not {"coat", "puffer"} & {p.kind for p in o.pieces.values()} for o in hot)
    assert all("outer" in o.pieces or any(p.info.warmth >= 3 for p in o.pieces.values()) for o in cold)


def test_owned_pieces_are_preferred_over_suggestions():
    outs = e.suggest_outfits(WARDROBE, ctx(temp=20), fill=True)
    assert all(len(o.ids) >= 2 for o in outs[:1])


def test_a_suggestion_never_duplicates_an_owned_piece():
    owned = [P(1, "shirt", "white")]
    virtual = e.virtual_pieces(ctx(), owned)
    assert all((p.kind, p.colour) != ("shirt", "white") for p in virtual)
    assert all(p.id < 0 for p in virtual)
    assert len({p.id for p in virtual}) == len(virtual)


def test_suggestions_are_fast():
    import time
    start = time.perf_counter()
    for temp in (34, 8):
        e.suggest_outfits(WARDROBE, ctx(temp=temp, cultures=frozenset({"pakistani"})), fill=True)
    assert time.perf_counter() - start < 3.0


def test_anchor_with_fill_gives_complete_outfits():
    anchor = P(None, "shirt", "navy")
    outs = e.suggest_outfits([], ctx(temp=20), anchor=anchor, fill=True)
    assert outs and all("bottom" in o.pieces and "shoes" in o.pieces for o in outs)


# ------------------------------------------------ sensible suggestions ----
def _kinds(outfits):
    return {p.kind for o in outfits for p in o.pieces.values()}


def test_traditional_pieces_are_not_suggested_with_a_polo_shirt():
    anchor = P(None, "polo", "maroon")
    for temp in (28, 18, 5):
        c0 = ctx(temp=temp)
        assert not _kinds(e.suggest_outfits([], c0, anchor=anchor, fill=True)) & {"shalwar", "khussa", "dupatta", "waistcoat"}
        for idea in e.pairing_ideas(anchor, [], c0):
            assert not {"Shalwar or churidar", "Khussa or kolhapuri", "Dupatta"} & set(idea["kinds"])


def test_traditional_pieces_still_come_with_a_traditional_anchor_or_style():
    outs = e.suggest_outfits([], ctx(temp=24), anchor=P(None, "kurta", "teal"), fill=True)
    assert outs and all("kurta" in {p.kind for p in o.pieces.values()} and "bottom" in o.pieces for o in outs)
    outs = e.suggest_outfits([], ctx(temp=24, cultures=frozenset({"pakistani"})), fill=True)
    assert _kinds(outs) & {"kurta", "shalwar"}


def test_owned_traditional_pieces_are_not_paired_with_a_polo():
    owned = [P(1, "shalwar", "white"), P(2, "khussa", "brown"), P(3, "chinos", "beige")]
    outs = e.suggest_outfits(owned, ctx(temp=22), anchor=P(None, "polo", "maroon"), fill=True)
    assert not _kinds(outs) & {"shalwar", "khussa"}


def test_workout_outfits_have_no_coats_and_only_exercise_clothes():
    for temp in (30, 15, 3):
        for rain in (False, True):
            for o in e.suggest_outfits([], ctx(temp=temp, rain=rain, occasion="workout"), fill=True):
                assert "outer" not in o.pieces
                assert all(p.info.sport for p in o.pieces.values()), [p.kind for p in o.pieces.values()]


def test_owned_coats_are_not_used_for_a_workout():
    owned = [P(1, "puffer", "black"), P(2, "hoodie", "grey"), P(3, "joggers", "black"), P(4, "sports-shoes", "white")]
    for o in e.suggest_outfits(owned, ctx(temp=2, occasion="workout"), fill=True):
        assert "puffer" not in {p.kind for p in o.pieces.values()}


def test_a_layer_is_not_added_when_it_would_be_too_warm():
    for o in e.suggest_outfits([], ctx(temp=24), fill=True):
        assert not {"puffer", "coat"} & {p.kind for p in o.pieces.values()}


def test_suggested_colours_suit_the_item():
    for occasion in ("everyday", "work", "party"):
        for o in e.suggest_outfits([], ctx(temp=15, occasion=occasion), fill=True):
            for p in o.pieces.values():
                allowed = c.KIND_COLOURS.get(p.kind)
                assert allowed is None or p.colour in allowed.split(), (p.kind, p.colour)


def test_alternatives_are_different_ideas_not_colour_swaps():
    for occasion in ("everyday", "work", "party"):
        outs = e.suggest_outfits([], ctx(temp=20, occasion=occasion), fill=True)
        shapes = {tuple(sorted(p.kind for p in o.pieces.values())) for o in outs}
        palettes = {frozenset(p.colour for p in o.pieces.values()) for o in outs}
        assert len(shapes) == len(outs) and len(palettes) == len(outs)


def test_shopping_preference_filters_suggestions_but_never_owned_clothes():
    for shop, banned in (("men", {"blouse", "skirt-midi", "skirt-mini", "dress-midi", "dress-maxi", "dress-mini", "heels"}),
                         ("women", {"sherwani", "waistcoat"})):
        for occasion in ("everyday", "party", "work"):
            outs = e.suggest_outfits([], ctx(temp=22, occasion=occasion, shop=shop), fill=True)
            assert not _kinds(outs) & banned
    mine = [P(1, "blouse", "pink"), P(2, "skirt-midi", "navy"), P(3, "flats", "white")]
    outs = e.suggest_outfits(mine, ctx(temp=22, shop="men"), fill=True)
    assert "blouse" in _kinds(outs)


def test_no_joggers_for_work_or_dates():
    for occasion in ("work", "date", "party", "formal"):
        for o in e.suggest_outfits([], ctx(temp=20, occasion=occasion), fill=True):
            assert not {"joggers", "leggings"} & {p.kind for p in o.pieces.values()}


def test_owned_matches_must_fit_weather_and_dressiness():
    anchor = P(None, "polo", "maroon")
    owned = [P(1, "puffer", "black"), P(2, "denim-jacket", "denim"), P(3, "blazer", "black")]
    hot = {p.kind for i in e.pairing_ideas(anchor, owned, ctx(temp=32)) for p in i["owned"]}
    assert not hot & {"puffer", "denim-jacket", "blazer"}
    cold = {p.kind for i in e.pairing_ideas(anchor, owned, ctx(temp=4)) for p in i["owned"]}
    assert "puffer" in cold


def test_colours_vary_across_not_this_one_clicks():
    for occasion, temp in (("date", 25), ("party", 25), ("everyday", 20), ("work", 20)):
        skipped, seen = [], set()
        for _ in range(5):
            outs = e.suggest_outfits([], ctx(temp=temp, occasion=occasion), skipped=skipped, fill=True)
            assert outs
            skipped.append(outs[0].key)
            seen |= {p.colour for o in outs for p in o.pieces.values()}
        assert len(seen) >= 7, (occasion, sorted(seen))
        assert seen - {"white", "black", "navy", "beige", "grey", "brown", "cream", "khaki", "denim"}, occasion


def test_one_signature_piece_does_not_take_over_every_outfit():
    for culture in ("japanese", "chinese", "korean", "thai"):
        count = total = 0
        for occasion in ("everyday", "work", "date", "party"):
            outs = e.suggest_outfits([], ctx(temp=22, occasion=occasion, cultures=frozenset({culture})), fill=True)
            count += sum("mandarin-shirt" in {p.kind for p in o.pieces.values()} for o in outs)
            total += len(outs)
            leads = [(o.pieces.get("onepiece") or o.pieces["top"]).kind for o in outs]
            assert len(set(leads)) == len(leads), (culture, occasion, leads)
        assert count <= total * 0.5, (culture, count, total)


def test_shorts_only_appear_for_everyday_or_exercise():
    for occasion in ("work", "date", "party", "formal", "festive"):
        for temp in (14, 22, 32):
            for o in e.suggest_outfits([], ctx(temp=temp, occasion=occasion), fill=True):
                assert "shorts" not in {p.kind for p in o.pieces.values()}, (occasion, temp)
