from datetime import date, datetime, timezone

from flask import (Blueprint, Response, abort, flash, redirect, render_template, request, url_for)
from flask_login import current_user, login_required
from sqlalchemy import func

from .. import guest
from ..extensions import db, limiter
from ..meals.routes import MOOD_LABELS  # noqa: F401  (kept for a shared look)
from . import engine, images, weather
from .catalog import (colours_for_kind, SHOP_CHOICES, CATEGORIES, CATEGORY_LABELS, COLOURS, CULTURES, KINDS, OCCASIONS, PATTERNS, VIBES,
                      WEATHER_CHOICES)
from .engine import Context, Piece
from .models import WardrobeItem, WardrobePhoto
from .profile import load_style, save_style

bp = Blueprint("wardrobe", __name__, url_prefix="/wardrobe")

MAX_ITEMS = 150
MAX_PHOTO_BYTES_PER_PERSON = 30 * 1024 * 1024


# ------------------------------------------------------------- helpers ----
def _style() -> dict:
    """Style choices: saved (encrypted) for members, this-visit-only for guests."""
    return load_style(current_user) if current_user.is_authenticated else guest.get_style()


guests_limited = limiter.limit("60 per hour", methods=["POST"], exempt_when=lambda: current_user.is_authenticated)


def _items() -> list:
    if not current_user.is_authenticated:
        return []  # guests have no saved clothes
    return WardrobeItem.query.filter_by(user_id=current_user.id).order_by(WardrobeItem.id).all()


def _own(item_id: int) -> WardrobeItem:
    item = WardrobeItem.query.filter_by(id=item_id, user_id=current_user.id).first()
    if item is None:
        abort(404)
    return item


def _piece(item: WardrobeItem) -> Piece:
    worn = item.last_worn_at.date() if item.last_worn_at else None
    return Piece(id=item.id, kind=item.kind, colour=item.colour, pattern=item.pattern, last_worn=worn)


def _status(piece: Piece) -> str:
    """own: saved in the wardrobe. suggested: we're suggesting it. yours: the piece being styled."""
    if piece.id is None:
        return "yours"
    return "own" if piece.id > 0 else "suggested"


def _card(piece: Piece, photo_ids: set, modest: bool = False) -> dict:
    status = _status(piece)
    return {"status": status, "link": _search_link(COLOURS[piece.colour][0], piece.info.label, modest) if status == "suggested" else None,
            "id": piece.id if status == "own" else None, "label": piece.label, "kind": piece.info.label, "colour": piece.colour,
            "colour_label": COLOURS[piece.colour][0], "pattern": piece.pattern,
            "has_photo": status == "own" and piece.id in photo_ids, "category": piece.info.category}


def _photo_ids() -> set:
    if not current_user.is_authenticated:
        return set()
    return {row[0] for row in db.session.query(WardrobePhoto.item_id).filter_by(user_id=current_user.id)}


def _context(style: dict, occasion: str, temp: float, rain: bool) -> Context:
    return Context(temp=temp, rain=rain, occasion=occasion, cultures=frozenset(style["cultures"]),
                   vibes=frozenset(style["vibes"]), modest=style["modest"], shop=style["shop"], today=datetime.now(timezone.utc).date())


def _clean(value, allowed, default=None):
    return value if value in allowed else default


def _search_link(colour_label: str, kind_label: str, modest: bool) -> str:
    from urllib.parse import quote_plus
    return "https://www.google.com/search?tbm=shop&q=" + quote_plus(engine.shopping_query(colour_label, kind_label, modest))


def _outfit_view(outfit, photo_ids: set, style: dict) -> dict:
    return {
        "key": outfit.key, "ids": outfit.ids,
        "pieces": [{"slot": slot, **_card(p, photo_ids, style["modest"])} for slot, p in outfit.ordered()],
        "owned_count": sum(1 for p in outfit.pieces.values() if _status(p) == "own"),
        "notes": outfit.notes, "reasons": outfit.reasons[:3],
        "gaps": [{"slot": g.slot, "note": g.note, "colours": g.colours, "kinds": g.kinds,
                  "link": _search_link(g.colours[0], g.kinds[0], style["modest"]) if g.colours and g.kinds else None}
                 for g in outfit.gaps],
    }


def _options() -> dict:
    return {
        "occasion_options": [(k, f"{v[1]} {v[0]}") for k, v in OCCASIONS.items()],
        "weather_options": [(k, v[0]) for k, v in WEATHER_CHOICES.items()],
        "category_labels": CATEGORY_LABELS,
        "kind_groups": [(CATEGORY_LABELS[c], [k for k in KINDS.values() if k.category == c]) for c in CATEGORIES],
        "colours": [(k, v[0], v[1]) for k, v in COLOURS.items()],
        "patterns": list(PATTERNS.items()),
    }


# --------------------------------------------------------------- screens ----
@bp.route("", strict_slashes=False)
def home():
    items = _items()
    style = _style()
    return render_template("wardrobe/home.html", active_page="wardrobe", count=len(items), style=style,
                           has_place=bool(style["place"]), **_options())


@bp.route("/pick", methods=["POST"])
@guests_limited
def pick():
    style = _style()
    occasion = _clean(request.form.get("occasion"), OCCASIONS, "everyday")
    choice = _clean(request.form.get("weather"), set(WEATHER_CHOICES) | {"auto"}, "auto")
    rain = request.form.get("rain") == "on"
    summary, temp = None, 18.0
    if choice == "auto":
        forecast = weather.forecast(style["place"]["lat"], style["place"]["lon"]) if style["place"] else None
        if forecast is not None:
            temp, rain = forecast.temp, rain or forecast.rain
            summary = f"{forecast.low}° to {forecast.high}° in {style['place']['name'].split(',')[0]}" + (", rain likely" if forecast.rain else "")
        else:
            summary = "We couldn't check the weather, so we assumed a mild day." if style["place"] else None
            choice = "mild"
    if choice in WEATHER_CHOICES:
        temp = WEATHER_CHOICES[choice][1]
        summary = f"{WEATHER_CHOICES[choice][0]} weather" + (" with rain" if rain else "")
    items = _items()
    skipped = [s for s in request.form.get("skipped", "").split(",") if s][:200]
    ctx = _context(style, occasion, temp, rain)
    outfits = engine.suggest_outfits([_piece(i) for i in items], ctx, skipped=skipped, count=3, fill=True)
    photo_ids = _photo_ids()
    return render_template(
        "wardrobe/result.html", active_page="wardrobe", outfits=[_outfit_view(o, photo_ids, style) for o in outfits],
        occasion=occasion, occasion_label=OCCASIONS[occasion][0], weather_choice=request.form.get("weather", "auto"),
        rain=rain, summary=summary, skipped=",".join(skipped), ran_out=bool(skipped) and not outfits, style=style,
        have_items=bool(items),
    )


@bp.route("/items")
@login_required
def items():
    photo_ids = _photo_ids()
    groups = []
    pieces = [_piece(i) for i in _items()]
    for cat in CATEGORIES:
        cards = [_card(p, photo_ids) for p in pieces if p.info.category == cat]
        if cards:
            groups.append({"label": CATEGORY_LABELS[cat], "cards": cards})
    return render_template("wardrobe/items.html", active_page="wardrobe", groups=groups, count=len(pieces), max_items=MAX_ITEMS)


def _read_form(form):
    kind = _clean(form.get("kind"), KINDS)
    colour = _clean(form.get("colour"), COLOURS)
    pattern = _clean(form.get("pattern"), PATTERNS, "solid")
    if kind is None:
        return None, "Choose what kind of clothing it is."
    if colour is None:
        return None, "Choose its main colour."
    return {"kind": kind, "colour": colour, "pattern": pattern}, None


def _store_photo(item: WardrobeItem, upload) -> str | None:
    """Saves an uploaded photo. Returns an error message, or None when fine or nothing was uploaded."""
    if upload is None or not upload.filename:
        return None
    used = db.session.query(func.coalesce(func.sum(func.length(WardrobePhoto.display) + func.length(WardrobePhoto.thumb)), 0)) \
        .filter(WardrobePhoto.user_id == current_user.id, WardrobePhoto.item_id != (item.id or 0)).scalar()
    if used >= MAX_PHOTO_BYTES_PER_PERSON:
        return "You've used up the photo space. Remove a few photos, or add clothes without one."
    try:
        display, thumb = images.process_photo(upload.stream.read(images.MAX_UPLOAD_BYTES + 1))
    except images.BadImage as exc:
        return str(exc)
    if item.photo is None:
        item.photo = WardrobePhoto(user_id=current_user.id, display=display, thumb=thumb)
    else:
        item.photo.display, item.photo.thumb, item.photo.created_at = display, thumb, datetime.now(timezone.utc)
    return None


@bp.route("/add", methods=["GET", "POST"])
@login_required
@limiter.limit("60 per hour", methods=["POST"])
def add():
    if request.method == "POST":
        values, error = _read_form(request.form)
        if error is None and WardrobeItem.query.filter_by(user_id=current_user.id).count() >= MAX_ITEMS:
            error = f"You've reached {MAX_ITEMS} pieces, which is plenty. Remove some before adding more."
        if error is None:
            item = WardrobeItem(user_id=current_user.id, **values)
            db.session.add(item)
            db.session.flush()
            error = _store_photo(item, request.files.get("photo"))
        if error:
            db.session.rollback()
            flash(error, "error")
        else:
            db.session.commit()
            flash("Added. Here's what goes with it.", "success")
            return redirect(url_for("wardrobe.ideas", item_id=item.id))
    return render_template("wardrobe/add.html", active_page="wardrobe", item=None, form=request.form, **_options())


@bp.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
@limiter.limit("60 per hour", methods=["POST"])
def edit(item_id):
    item = _own(item_id)
    if request.method == "POST":
        values, error = _read_form(request.form)
        if error is None:
            error = _store_photo(item, request.files.get("photo"))
        if error:
            db.session.rollback()
            flash(error, "error")
        else:
            for key, value in values.items():
                setattr(item, key, value)
            if request.form.get("remove_photo") == "on" and item.photo is not None and not request.files.get("photo", None).filename:
                db.session.delete(item.photo)
            db.session.commit()
            flash("Saved.", "success")
            return redirect(url_for("wardrobe.items"))
    return render_template("wardrobe/add.html", active_page="wardrobe", item=item, has_photo=item.photo is not None,
                           form={"kind": item.kind, "colour": item.colour, "pattern": item.pattern}, **_options())


@bp.route("/items/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    db.session.delete(_own(item_id))
    db.session.commit()
    flash("Removed.", "success")
    return redirect(url_for("wardrobe.items"))


@bp.route("/photo/<int:item_id>/<size>")
@login_required
def photo(item_id, size):
    if size not in ("thumb", "display"):
        abort(404)
    column = WardrobePhoto.thumb if size == "thumb" else WardrobePhoto.display
    meta = (db.session.query(WardrobePhoto.created_at, func.length(column))
            .filter(WardrobePhoto.item_id == item_id, WardrobePhoto.user_id == current_user.id).first())
    if meta is None:
        abort(404)
    created, length = meta
    etag = f'"{item_id}-{size}-{int(created.timestamp()) if created else 0}-{length}"'
    if request.headers.get("If-None-Match") == etag:  # the browser already has it: no image bytes leave the database
        response = Response(status=304)
    else:
        data = db.session.query(column).filter(WardrobePhoto.item_id == item_id, WardrobePhoto.user_id == current_user.id).scalar()
        response = Response(bytes(data), mimetype="image/webp")
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "private, max-age=3600"
    return response


# ----------------------------------------------------------- one piece ----
_BY_LABEL = {v[0]: k for k, v in COLOURS.items()}


def _ideas_page(anchor: Piece, saved_item=None):
    style = _style()
    occasion = _clean(request.values.get("occasion"), OCCASIONS, "everyday")
    choice = _clean(request.values.get("weather"), WEATHER_CHOICES, "mild")
    ctx = _context(style, occasion, WEATHER_CHOICES[choice][1], request.values.get("rain") == "on")
    owned = [_piece(i) for i in _items()]
    photo_ids = _photo_ids()
    if style["modest"] and not engine.modest_allowed(anchor):
        modest_note = "This piece isn't a covered style, so it's left out while Modest is on in your style settings."
        outfits, ideas = [], []
    else:
        modest_note = None
        outfits = engine.suggest_outfits(owned, ctx, anchor=anchor, count=3, fill=True)
        # Only show outfits that are actually complete. What's missing is covered by the pairing ideas below.
        outfits = [o for o in outfits if not any(g.slot in ("top", "bottom") for g in o.gaps)]
        ideas = engine.pairing_ideas(anchor, owned, ctx)
    idea_views = []
    for idea in ideas:
        cols, kinds = idea["colours"], idea["kinds"]
        by_label = _BY_LABEL
        pairs = []
        for kind_label in kinds[:2]:
            slug = next((k.slug for k in KINDS.values() if k.label == kind_label), None)
            slugs = [by_label[c] for c in cols if c in by_label]
            fitting = colours_for_kind(slug, slugs)[:2] if slug else []
            pairs += [(COLOURS[c][0], kind_label) for c in fitting]
        pairs = pairs[:3]
        searches = [{"colour": c, "kind": k, "url": _search_link(c, k, style["modest"])} for c, k in pairs]
        idea_views.append({"slot": idea["slot"], "colours": idea["colours"], "kinds": idea["kinds"],
                           "owned": [_card(p, photo_ids) for p in idea["owned"]], "have_none": idea["have_none"],
                           "searches": searches})
    anchor_card = _card(anchor, photo_ids)
    return render_template(
        "wardrobe/ideas.html", active_page="wardrobe", anchor=anchor_card, tips=engine.style_tip(anchor),
        outfits=[_outfit_view(o, photo_ids, style) for o in outfits], ideas=idea_views, saved=saved_item is not None,
        occasion=occasion, weather_choice=choice, rain=ctx.rain, style=style, modest_note=modest_note,
        slot_labels={"top": "Top", "bottom": "Bottom", "shoes": "Shoes", "outer": "Layer on top", "wrap": "Scarf or wrap",
                     "extra": "Accessory", "onepiece": "Dress or set"},
        **_options(),
    )


@bp.route("/items/<int:item_id>/style")
@login_required
def ideas(item_id):
    item = _own(item_id)
    return _ideas_page(_piece(item), saved_item=item)


@bp.route("/style", methods=["GET", "POST"])
@guests_limited
def style_piece():
    """Ideas for a piece the person doesn't want to save, or doesn't own yet."""
    if request.method == "POST":
        values, error = _read_form(request.form)
        if error:
            flash(error, "error")
        else:
            return _ideas_page(Piece(id=None, kind=values["kind"], colour=values["colour"], pattern=values["pattern"]))
    return render_template("wardrobe/style_piece.html", active_page="wardrobe", form=request.form, **_options())


@bp.route("/worn", methods=["POST"])
def worn():
    if not current_user.is_authenticated:  # nothing is remembered for guests
        flash("Enjoy your day. Create a free account and we'll remember what you wore.", "success")
        return redirect(url_for("wardrobe.home"))
    ids = []
    for raw in request.form.get("ids", "").split(",")[:12]:
        try:
            ids.append(int(raw))
        except ValueError:
            pass
    now = datetime.now(timezone.utc)
    for item in WardrobeItem.query.filter(WardrobeItem.user_id == current_user.id, WardrobeItem.id.in_(ids)):
        item.last_worn_at = now
    db.session.commit()
    flash("Enjoy your day. We'll suggest something different next time.", "success")
    return redirect(url_for("wardrobe.home"))


# -------------------------------------------------------------- settings ----
@bp.route("/settings", methods=["GET", "POST"])
@limiter.limit("40 per hour", methods=["POST"])
def settings():
    style = _style()
    places = []
    searched = ""
    if request.method == "POST":
        action = request.form.get("action", "save")
        cultures = [c for c in request.form.getlist("cultures") if c in CULTURES]
        vibes = [v for v in request.form.getlist("vibes") if v in VIBES]
        modest = request.form.get("modest") == "on"
        shop = _clean(request.form.get("shop"), SHOP_CHOICES, "any")
        place = style["place"]
        if not current_user.is_authenticated:
            # Guests choose a look for this visit only. City search and weather need an account, because
            # they call outside services and keep a place.
            if action != "save":
                flash("Create a free account to check the weather for your city.", "info")
                return redirect(url_for("wardrobe.settings"))
            guest.set_style(cultures=cultures, vibes=vibes, modest=modest, shop=shop)
            flash("Saved for this visit. Create a free account and we'll remember it.", "success")
            return redirect(url_for("wardrobe.home"))
        if action == "search":
            searched = " ".join(request.form.get("city", "").split())[:80]
            places = weather.search_places(searched)
            if not places:
                flash("We couldn't find that place. Check the spelling, or try a bigger nearby city.", "error")
            style = {"cultures": cultures, "vibes": vibes, "modest": modest, "shop": shop, "place": place}
        else:
            if action == "clear_place":
                place = None
            elif action == "choose_place":
                try:
                    lat_s, lon_s, name = request.form.get("place", "").split("|", 2)
                    if weather.valid_coordinates(lat_s, lon_s):
                        place = {"name": name.strip()[:120], "lat": round(float(lat_s), 2), "lon": round(float(lon_s), 2)}
                except ValueError:
                    pass
            elif action == "use_location" and weather.valid_coordinates(request.form.get("lat"), request.form.get("lon")):
                place = {"name": "Your location", "lat": round(float(request.form["lat"]), 2), "lon": round(float(request.form["lon"]), 2)}
            save_style(current_user, cultures=cultures, vibes=vibes, modest=modest, place=place, shop=shop)
            if action == "save":
                flash("Your style is saved. We'll use it for every outfit.", "success")
                return redirect(url_for("wardrobe.home"))
            flash("Saved.", "success")
            return redirect(url_for("wardrobe.settings"))
    return render_template("wardrobe/settings.html", active_page="wardrobe", style=style, places=places, searched=searched,
                           cultures=[(k, v[0], v[3]) for k, v in CULTURES.items()], vibes=list(VIBES.items()),
                           shop_options=list(SHOP_CHOICES.items()), is_guest=not current_user.is_authenticated)
