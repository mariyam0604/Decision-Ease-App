"""Choosing outfits. Pure functions: no database and no web, so every rule can be tested.

An outfit is a few pieces in slots:
  base:    a top and a bottom, or one dress / matching set
  outer:   a jacket, cardigan or coat (needed when it's cool)
  shoes
  wrap:    a scarf, dupatta or headscarf
  extra:   a belt, bag or hat

Each outfit is scored out of 100 on weather, colour harmony, how well it suits the occasion, the person's
style and how recently the pieces were worn. Nothing is hidden for being a poor match: the best outfit is
shown with a plain note about any weak point, and missing pieces are suggested.
"""
import random
from dataclasses import dataclass, field
from datetime import date

from .catalog import (CATEGORIES, COLOUR_TIPS, colours_for_kind, suits_shop, COLOURS, CULTURES, DEFAULT_TIPS, KINDS, NEUTRALS, OCCASIONS,
                      WEATHER_CHOICES, colour_score)

SLOTS = ("top", "bottom", "onepiece", "outer", "shoes", "wrap", "extra")
DISPLAY_ORDER = ("onepiece", "top", "bottom", "outer", "shoes", "wrap", "extra")
BASE_PARTS = ("top", "bottom", "onepiece")


@dataclass(frozen=True)
class Piece:
    id: int | None
    kind: str
    colour: str
    pattern: str = "solid"
    last_worn: date | None = None

    @property
    def info(self):
        return KINDS[self.kind]

    @property
    def slot(self) -> str:
        info = self.info
        if info.category == "accessory":
            return "wrap" if info.wrap else "extra"
        return info.category

    @property
    def label(self) -> str:
        return f"{COLOURS[self.colour][0]} {self.info.label.lower()}"


@dataclass(frozen=True)
class Context:
    temp: float = 18.0
    rain: bool = False
    occasion: str = "everyday"
    cultures: frozenset = frozenset()
    vibes: frozenset = frozenset()
    modest: bool = False
    shop: str = "any"
    today: date = field(default_factory=date.today)


@dataclass
class Gap:
    """Something the outfit would benefit from but the person doesn't own yet."""
    slot: str
    note: str
    colours: list = field(default_factory=list)
    kinds: list = field(default_factory=list)


@dataclass
class Outfit:
    pieces: dict
    score: float
    notes: list = field(default_factory=list)
    reasons: list = field(default_factory=list)
    gaps: list = field(default_factory=list)

    @property
    def key(self) -> str:
        return "-".join(f"{slot}{p.id if p.id is not None else 'x'}" for slot, p in sorted(self.pieces.items()))

    def ordered(self):
        return [(slot, self.pieces[slot]) for slot in DISPLAY_ORDER if slot in self.pieces]

    @property
    def ids(self):
        return [p.id for p in self.pieces.values() if p.id is not None and p.id > 0]


# --------------------------------------------------------------- weather ----
def warmth_target(temp: float) -> float:
    for limit, target in ((26, 1.0), (20, 1.5), (15, 2.5), (10, 3.5), (5, 5.0)):
        if temp >= limit:
            return target
    return 6.5


def describe_temp(temp: float) -> str:
    for limit, word in ((30, "hot"), (23, "warm"), (16, "mild"), (9, "cool")):
        if temp >= limit:
            return word
    return "cold"


# ----------------------------------------------------------------- rules ----
def modest_allowed(piece: Piece) -> bool:
    return piece.info.modest != "n"


def _needs_cover(pieces) -> bool:
    return any(p.info.modest == "o" for p in pieces if p)


def _colour_part(slots: dict) -> float:
    parts = [slots[s] for s in ("top", "bottom", "onepiece", "outer", "shoes") if s in slots]
    if len(parts) < 2:
        return 21.0
    total = weight = 0.0
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            w = 2.0 if {a.slot, b.slot} == {"top", "bottom"} else 1.0
            total += w * colour_score(a.colour, b.colour)
            weight += w
    avg = total / weight
    for extra in (slots.get("wrap"), slots.get("extra")):
        if extra is not None and extra.colour not in NEUTRALS:
            avg = (avg * 3 + colour_score(extra.colour, (slots.get("top") or slots.get("onepiece") or parts[0]).colour)) / 4
    return avg / 100 * 30


def score_outfit(slots: dict, ctx: Context):
    """Returns (score, notes, reasons)."""
    notes, reasons = [], []
    layers = [slots[s] for s in ("top", "onepiece", "outer") if s in slots]
    pieces = [p for p in slots.values()]

    # weather (30)
    warmth = sum(p.info.warmth for p in layers) + (0.5 if "wrap" in slots and ctx.temp < 12 else 0)
    gap = abs(warmth - warmth_target(ctx.temp))
    weather = max(0.0, 30 - 9 * max(0.0, gap - 0.75))
    if warmth > warmth_target(ctx.temp) + 1.5:
        notes.append("This might feel warm for today.")
    elif warmth < warmth_target(ctx.temp) - 1.5:
        notes.append("This might feel chilly. Add a layer if you can.")
    else:
        reasons.append(f"Right for a {describe_temp(ctx.temp)} day")
    bottom, shoes = slots.get("bottom"), slots.get("shoes")
    if bottom and bottom.info.slug == "shorts" and ctx.temp < 18:
        weather -= 6
        notes.append("Shorts may be chilly today.")
    if shoes and shoes.info.slug == "sandals" and ctx.temp < 12:
        weather -= 6
        notes.append("Sandals will be cold in this weather.")
    if shoes and shoes.info.slug == "boots" and ctx.temp >= 27:
        weather -= 5
    if ctx.rain:
        if any(p.info.rain_ok for p in (slots.get("outer"), shoes) if p):
            weather += 3
            reasons.append("Good for the rain")
        else:
            notes.append("Rain is likely, so take an umbrella.")
        if shoes and shoes.info.slug == "sandals":
            weather -= 3
    weather = max(0.0, min(30.0, weather))

    # colour (30)
    colour = _colour_part(slots)
    base = [slots[s] for s in ("top", "bottom") if s in slots]
    if len(base) == 2:
        pair = colour_score(base[0].colour, base[1].colour)
        if pair >= 80:
            reasons.append(f"{COLOURS[base[0].colour][0]} and {COLOURS[base[1].colour][0].lower()} go well together")
        elif pair < 55:
            notes.append(f"{COLOURS[base[0].colour][0]} and {COLOURS[base[1].colour][0].lower()} are a bold mix.")
    patterned = [p for p in (slots.get(s) for s in ("top", "bottom", "onepiece", "outer")) if p and p.pattern != "solid"]
    if len(patterned) >= 2:
        colour -= 8
        notes.append("Two patterns can compete. Plain pieces would calm it down.")

    # occasion (20)
    target = OCCASIONS[ctx.occasion][2]
    festive_day = ctx.occasion == "festive"
    dressing = [p.info.formality + (0.7 if festive_day and p.info.festive else 0)
                for p in (slots.get(s) for s in ("top", "bottom", "onepiece", "shoes")) if p]
    occasion = 20.0
    if dressing:
        avg = sum(dressing) / len(dressing)
        occasion = max(0.0, 20 - 8 * max(0.0, abs(avg - target) - 0.5))
        if abs(avg - target) <= 0.5:
            reasons.append(f"Suits {OCCASIONS[ctx.occasion][0].lower()}")
        elif avg < target:
            notes.append("A bit casual for this occasion.")
        else:
            notes.append("A bit dressy for this occasion.")
    if "top" in slots and "bottom" in slots:
        mismatch = abs(slots["top"].info.formality - slots["bottom"].info.formality)
        occasion -= 6 * max(0.0, mismatch - 0.5)
        if mismatch > 1.0:
            notes.append("One piece is dressy and the other casual.")
    if ctx.occasion == "workout":
        not_sport = [p for p in (slots.get(s) for s in ("top", "bottom", "shoes")) if p and not p.info.sport]
        if not_sport:
            occasion -= 6 * len(not_sport)
            notes.append("Not all of this is made for exercise.")
    if ctx.occasion == "festive":
        occasion += min(8, 4 * sum(1 for p in pieces if p.info.festive))
    occasion = max(0.0, min(28.0, occasion))

    # style (15)
    style = 7.5
    if ctx.cultures:
        fav, sig = set(), set()
        for c in ctx.cultures:
            fav |= set(CULTURES[c][1].split())
            sig |= set(CULTURES[c][2].split())
        hits = 0
        for p in pieces:
            if p.info.slug in sig:
                style += 2
                hits += 1
            if p.colour in fav:
                style += 1
            if p.info.cultures and not (p.info.cultures & ctx.cultures):
                style -= 3
        if hits:
            reasons.append("Fits your " + " and ".join(CULTURES[c][0] for c in sorted(ctx.cultures)) + " style")
    if ctx.vibes:
        matched = sum(1 for p in pieces if p.info.vibes & ctx.vibes)
        style += 1.5 * matched
        if matched >= 2:
            reasons.append("Matches your style")
    style = max(0.0, min(20.0, style))

    # freshness (5)
    fresh = 5.0
    for p in pieces:
        if p.last_worn is not None:
            days = (ctx.today - p.last_worn).days
            if days <= 1:
                fresh -= 2
            elif days <= 4:
                fresh -= 1
    fresh = max(0.0, fresh)

    total = weather + colour + occasion + style + fresh
    return total, notes, reasons


def _outfit(slots: dict, ctx: Context) -> Outfit:
    score, notes, reasons = score_outfit(slots, ctx)
    out = Outfit(pieces=dict(slots), score=score, notes=notes, reasons=reasons)
    if ctx.modest and _needs_cover(slots.values()) and "outer" not in slots:
        out.score -= 20
        out.notes.append("For a covered look this needs a light layer on top.")
        out.gaps.append(Gap("outer", "A cardigan or light jacket would cover the arms.",
                            *_suggest("outer", slots, ctx)))
    return out


# ------------------------------------------------------------ suggestions ----
def _kind_fit(kind, ctx: Context, anchor_formality: float | None, need_warmth: float | None = None) -> float:
    fit = 0.0
    if need_warmth is not None and kind.category == "outer":
        fit -= 0.7 * abs(kind.warmth - need_warmth)
    sig = set()
    for c in ctx.cultures:
        sig |= set(CULTURES[c][2].split())
    if kind.slug in sig:
        fit += 3
    if kind.vibes & ctx.vibes:
        fit += 2
    if ctx.cultures and kind.cultures and not (kind.cultures & ctx.cultures):
        fit -= 3
    occasion_target = OCCASIONS[ctx.occasion][2]
    target = occasion_target if anchor_formality is None else (anchor_formality + occasion_target) / 2
    fit -= abs(kind.formality - target)
    if ctx.occasion == "workout" and kind.sport:
        fit += 3
    if not ctx.cultures and not kind.cultures:
        fit += 1.5  # with no style chosen, the everyday, goes-with-anything pieces first
    if kind.slug in COMMON_KINDS:
        fit += 0.4  # the tie-breaker: familiar pieces before unusual ones
    return fit


def _suggest(slot: str, slots: dict, ctx: Context, limit: int = 3):
    """Colours and kinds to look for in a slot, given what is already in the outfit."""
    anchors = [p for s, p in slots.items() if s in ("top", "bottom", "onepiece", "outer") and p is not None]
    fav = set()
    for c in ctx.cultures:
        fav |= set(CULTURES[c][1].split())

    def colour_rank(name):
        base = sum(colour_score(name, a.colour) for a in anchors) / len(anchors) if anchors else 70
        return base + (4 if name in fav else 0)

    seed = f"{ctx.today.isoformat()}-{slot}-{'-'.join(sorted(a.colour for a in anchors))}"

    def varied(name):  # same day, same advice; a different mix of good colours on other days
        return -(colour_rank(name) + random.Random(f"{seed}-{name}").uniform(-6, 6)), list(COLOURS).index(name)

    colours = [n for n in sorted(COLOURS, key=varied)][:limit + 1]
    colours = [n for n in colours if not anchors or n not in {a.colour for a in anchors} or n in NEUTRALS][:limit]
    cat = "accessory" if slot in ("wrap", "extra") else slot
    formal = None
    if anchors:
        formal = sum(a.info.formality for a in anchors) / len(anchors)
    kinds = [k for k in KINDS.values() if k.category == cat and (slot not in ("wrap", "extra") or k.wrap == (slot == "wrap"))]
    if ctx.modest:
        kinds = [k for k in kinds if k.modest != "n"]
    kinds = [k for k in kinds if _culture_ok(k, ctx, anchors) and suits_shop(k.slug, ctx.shop)]
    if ctx.occasion == "workout":
        kinds = [k for k in kinds if k.sport or slot in ("wrap", "extra")] if slot != "outer" else []
    need = None
    if slot == "outer":
        need = max(0.0, warmth_target(ctx.temp) - sum(a.info.warmth for a in anchors if a.slot != "outer"))
    kinds = sorted(kinds, key=lambda k: (-_kind_fit(k, ctx, formal, need), k.label))[:limit]
    return [COLOURS[n][0] for n in colours], [k.label for k in kinds]


# Traditional pieces that only make sense with other traditional pieces: no shalwar under a polo shirt,
# no khussa with a plain tee and jeans. They can still appear when the person chose that cultural style.
COMMON_KINDS = frozenset({"sneakers", "jeans", "chinos", "tshirt", "shirt", "loafers", "trousers", "cardigan", "blazer"})
STRICT_CULTURE = frozenset({"shalwar", "khussa", "dupatta", "waistcoat"})


def _culture_ok(kind, ctx: Context, others) -> bool:
    """True if this kind may be suggested next to `others` (the pieces already in the outfit)."""
    if kind.slug not in STRICT_CULTURE:
        return True
    return bool(kind.cultures & ctx.cultures) or any(o.info.cultures & kind.cultures for o in others)


def _fits_base(piece: Piece, slots: dict, ctx: Context) -> bool:
    if piece.info.slug not in STRICT_CULTURE:
        return True
    others = [slots[s] for s in BASE_PARTS if s in slots and slots[s] is not piece]
    return _culture_ok(piece.info, ctx, others)


def _candidates(pieces, ctx: Context):
    by = {s: [] for s in SLOTS}
    for p in pieces:
        if ctx.modest and not modest_allowed(p):
            continue
        if ctx.occasion == "workout" and p.slot == "outer":
            continue
        by[p.slot].append(p)
    return by


def _force(by: dict, anchor: Piece | None) -> dict:
    if anchor is not None:
        by = dict(by)
        by[anchor.slot] = [anchor]
    return by


def _bases(by: dict, anchor: Piece | None, ctx: Context):
    """Possible base layers: (top, bottom) pairs and one-piece outfits. A part the person owns none of
    is left empty so we can say what's missing rather than show nothing."""
    tops, bottoms, ones = by["top"], by["bottom"], by["onepiece"]
    anchor_slot = anchor.slot if anchor else None
    out = []
    if anchor_slot in (None, "top", "bottom", "outer", "shoes", "wrap", "extra"):
        for t in tops or [None]:
            for b in bottoms or [None]:
                if t is None and b is None:
                    continue
                if b is not None and t is not None and not _culture_ok(b.info, ctx, [t]) and b is not anchor:
                    continue
                out.append({k: v for k, v in (("top", t), ("bottom", b)) if v is not None})
    if anchor_slot in (None, "onepiece", "outer", "shoes", "wrap", "extra"):
        for o in ones:
            out.append({"onepiece": o})
    return out


def _complete(base: dict, by: dict, ctx: Context, anchor: Piece | None, must=()) -> Outfit:
    slots = dict(base)
    for slot in ("outer", "shoes", "wrap", "extra"):
        options = by[slot]
        if anchor is not None and anchor.slot == slot:
            options = [anchor]
        best, best_score = None, None
        none_score = _outfit(slots, ctx).score
        if (anchor is None or anchor.slot != slot) and not (slot in must and options):
            best_score = none_score
        base_warmth = sum(slots[x].info.warmth for x in ("top", "onepiece") if x in slots)
        for opt in options[:40]:
            if (slot == "outer" and not ctx.modest and not (anchor is not None and opt is anchor)
                    and base_warmth + opt.info.warmth > warmth_target(ctx.temp) + 1.0):
                continue  # this layer would make the outfit too warm for the day
            if not _fits_base(opt, slots, ctx) and not (anchor is not None and opt is anchor):
                continue
            trial = dict(slots)
            trial[slot] = opt
            sc = _outfit(trial, ctx).score
            if best_score is None or sc > best_score + (0.0 if slot in ("outer", "shoes") else 0.5):
                best, best_score = opt, sc
        if best is not None:
            slots[slot] = best
    outfit = _outfit(slots, ctx)
    # say what is missing
    if "bottom" not in slots and "onepiece" not in slots and "top" in slots:
        outfit.gaps.append(Gap("bottom", "You don't have a bottom to go with this yet.", *_suggest("bottom", slots, ctx)))
    if "top" not in slots and "onepiece" not in slots and "bottom" in slots:
        outfit.gaps.append(Gap("top", "You don't have a top to go with this yet.", *_suggest("top", slots, ctx)))
    if "shoes" not in slots:
        outfit.gaps.append(Gap("shoes", "Shoes would finish this.", *_suggest("shoes", slots, ctx)))
        outfit.score -= 4
    if "outer" not in slots and warmth_target(ctx.temp) >= 3.5 and not any(g.slot == "outer" for g in outfit.gaps):
        outfit.gaps.append(Gap("outer", "A warm layer would help today.", *_suggest("outer", slots, ctx)))
    return outfit


def _virtual_colours(ctx: Context) -> list:
    base = ["black", "white", "grey", "beige", "navy", "brown", "denim", "cream", "khaki"]
    fav = []
    for c in sorted(ctx.cultures):
        fav += [n for n in CULTURES[c][1].split() if n in COLOURS]
    accents = ["olive", "maroon", "teal", "mustard", "blue", "pink", "green", "lavender"]
    random.Random(f"{ctx.today.isoformat()}-accents-{ctx.occasion}").shuffle(accents)  # a different mix each day
    out = []
    for n in base[:6] + fav[:4] + accents[:4] + base[6:]:
        if n not in out:
            out.append(n)
    return out[:14]


def virtual_pieces(ctx: Context, owned, anchor: Piece | None = None) -> list:
    """Pieces we could suggest that the person may not own: the best-fitting kinds for the day, in colours that
    go together. They get negative ids so they never clash with saved pieces, and the order is fixed so
    "Not this one" keeps working."""
    target = warmth_target(ctx.temp)
    colours = _virtual_colours(ctx)
    have = {(p.kind, p.colour) for p in owned}
    formal_target = None
    picked = []
    for cat, limit in (("top", 8), ("bottom", 8), ("onepiece", 5), ("outer", 4), ("shoes", 5)):
        kinds = [k for k in KINDS.values() if k.category == cat and (not ctx.modest or k.modest != "n")]
        # traditional pieces only when that style was chosen (or the piece being styled is one)
        kinds = [k for k in kinds if not k.cultures or k.cultures & ctx.cultures or (anchor is not None and anchor.info.cultures & k.cultures)]
        kinds = [k for k in kinds if suits_shop(k.slug, ctx.shop)]
        if cat == "bottom" and ctx.occasion not in ("everyday", "workout"):
            kinds = [k for k in kinds if not k.sport]  # no joggers or leggings for work, dates or parties
        if ctx.occasion == "workout":  # exercise clothes only, and no coats over them
            kinds = [] if cat == "outer" else [k for k in kinds if k.sport]
        if cat == "top" and ctx.cultures and ctx.temp >= 8:
            # with a cultural style chosen, warmth comes from a layer on top, not from a jumper under a kurta
            kinds = [k for k in kinds if k.warmth < 3]
        need = max(0.0, target - 1.0) if cat == "outer" else None

        def rank(k, cat=cat, need=need):
            fit = _kind_fit(k, ctx, formal_target, need)
            if cat in ("top", "onepiece"):
                fit -= 1.0 * max(0.0, k.warmth - max(target - 0.5, 1.0))
            if cat == "bottom" and k.warmth < 1 and ctx.temp < 18:
                fit -= 2
            return -fit, k.label

        for k in sorted(kinds, key=rank)[:limit]:
            picked += [(k, c) for c in colours_for_kind(k.slug, colours)[:10]]
    if ctx.cultures & {"pakistani", "indian"} and ctx.occasion != "workout":
        picked += [(KINDS["dupatta"], c) for c in colours[:6]]
    if ctx.temp < 10 and ctx.occasion != "workout":
        picked += [(KINDS["scarf"], c) for c in colours[:5]]
    out = []
    for n, (k, c) in enumerate(picked, start=1):
        if (k.slug, c) in have:
            continue
        out.append(Piece(-n, k.slug, c))
    return out


def _fill_bonus(pieces: dict, ctx: Context) -> float:
    """Extra points when suggesting from a wide pool: pieces the person owns come first, and a chosen cultural
    style should clearly show in the outfit."""
    bonus = 6.0 * sum(1 for p in pieces.values() if p.id is not None and p.id > 0)
    if ctx.occasion not in ("workout", "formal"):
        # one colour that stands out, with calm pieces around it, looks put together. All plain neutrals is
        # safe but dull, and every day starting to look the same is what people noticed.
        accents = [p for s_, p in pieces.items() if s_ in ("top", "bottom", "onepiece", "outer") and p.colour not in NEUTRALS]
        if len(accents) == 1:
            bonus += 6.0
        elif len(accents) >= 2:
            bonus -= 3.0
    if ctx.cultures:
        signature = set()
        for culture in ctx.cultures:
            signature |= set(CULTURES[culture][2].split())
        # Traditional dress (kurta, shalwar...) should clearly show. For styles that are more a look than a
        # costume (Japanese, Korean, Thai...) one signature piece must not take over every outfit.
        strong = bool(ctx.cultures & {"pakistani", "indian"})
        top_weight, other_weight, cap = (5.0, 2.0, 10.0) if strong else (1.5, 1.0, 3.0)
        bonus += min(cap, sum((top_weight if p.slot in ("top", "onepiece") else other_weight)
                              for p in pieces.values() if p.kind in signature))
    return bonus


def suggest_outfits(pieces, ctx: Context, anchor: Piece | None = None, skipped=(), count: int = 3,
                    fill: bool = False) -> list:
    """The best outfits from the pieces given, best first, each different from the others.
    With fill=True, suggested pieces the person may not own are added to the pool, so someone with an empty or
    small wardrobe still gets complete outfits. Owned pieces are always preferred."""
    skipped = set(skipped)
    pool = list(pieces)
    if fill:
        pool += virtual_pieces(ctx, pieces, anchor)
    if anchor is not None and anchor.id is not None:
        pool = [p for p in pool if p.id != anchor.id]
    if anchor is not None and ctx.modest and not modest_allowed(anchor):
        return []
    by = _force(_candidates(pool, ctx), anchor)
    bases = _bases(by, anchor, ctx)
    # Rank bases cheaply first, then build the best few into full outfits.
    ranked = sorted(bases, key=lambda b: -(_outfit(b, ctx).score + (_fill_bonus(b, ctx) if fill else 0.0)))
    if fill:
        # keep the candidates varied: at most a few per colour, or every candidate is navy and beige
        seen, spread = {}, []
        for b in ranked:
            colours = tuple(sorted(p.colour for p in b.values()))
            lead = (b.get("onepiece") or b.get("top") or b.get("bottom")).kind
            if (seen.get(colours, 0) >= 3 or any(seen.get(("c", c), 0) >= 14 for c in colours)
                    or seen.get(("lead", lead), 0) >= 25):
                continue
            seen[("lead", lead)] = seen.get(("lead", lead), 0) + 1
            seen[colours] = seen.get(colours, 0) + 1
            for c in colours:
                seen[("c", c)] = seen.get(("c", c), 0) + 1
            spread.append(b)
        ranked = spread[:90]
    else:
        ranked = ranked[:30]
    outfits = [_complete(b, by, ctx, anchor, must=("shoes",) if fill else ()) for b in ranked]
    for o in outfits:
        if fill:
            o.score += _fill_bonus(o.pieces, ctx)
        rng = random.Random(f"{ctx.today.isoformat()}-{ctx.occasion}-{o.key}")
        o.score += rng.uniform(-1.5, 1.5)  # steady during a day, a little different each day
    outfits = [o for o in outfits if o.key not in skipped]
    outfits.sort(key=lambda o: -o.score)
    def _lead_kind(o):
        lead = o.pieces.get("onepiece") or o.pieces.get("top")
        return lead.kind if lead else None

    def shape(o):  # which kinds are used, ignoring colour
        return tuple(sorted(p.kind for p in o.pieces.values()))

    def palette(o):
        return frozenset(p.colour for p in o.pieces.values())

    def base_of(x):
        return set(x.pieces.get(sl) for sl in BASE_PARTS if sl in x.pieces)

    def same_bottom(x, y):
        return bool(x.pieces.get("bottom") and y.pieces.get("bottom") and x.pieces["bottom"].kind == y.pieces["bottom"].kind)

    def too_alike(o, c, level):
        """level 0: share a base piece. Higher levels add rules for suggested outfits, strictest first."""
        if base_of(o) & base_of(c):
            return True
        if not fill:
            return False
        if shape(o) == shape(c) or palette(o) == palette(c):
            return level <= 3
        if level <= 1 and (_lead_kind(o) == _lead_kind(c) or same_bottom(o, c)):
            return True
        return level == 2 and _lead_kind(o) == _lead_kind(c)

    chosen = []
    # Strictest rules first. If they leave too few outfits, relax them one step at a time.
    for level in ((1, 2, 3) if fill else (0,)):
        for o in outfits:
            if len(chosen) == count:
                break
            if o not in chosen and not any(too_alike(o, c, level) for c in chosen):
                chosen.append(o)
    for o in outfits:  # not enough different ones: fill up
        if len(chosen) == count:
            break
        if o not in chosen:
            chosen.append(o)
    return chosen


# ---------------------------------------------------------- one piece ideas ----
def needed_slots(anchor: Piece):
    return {
        "top": ("bottom", "shoes", "outer"),
        "bottom": ("top", "shoes", "outer"),
        "onepiece": ("shoes", "outer", "wrap"),
        "outer": ("top", "bottom", "shoes"),
        "shoes": ("top", "bottom"),
        "wrap": ("top", "bottom"),
        "extra": ("top", "bottom"),
    }[anchor.slot]


def _owned_matches(anchor: Piece, owned, slot: str, ctx: Context) -> list:
    """Pieces the person owns that really suit the anchor: colour, dressiness, weather and style all have to fit."""
    target = warmth_target(ctx.temp)
    out = []
    for p in owned:
        if p.slot != slot or (p.id is not None and anchor.id is not None and p.id == anchor.id):
            continue
        if ctx.modest and not modest_allowed(p):
            continue
        if colour_score(p.colour, anchor.colour) < 70:
            continue
        if slot not in ("wrap", "extra") and abs(p.info.formality - anchor.info.formality) > 1.5:
            continue
        if not _culture_ok(p.info, ctx, [anchor]):
            continue
        if ctx.occasion == "workout" and (slot == "outer" or not p.info.sport):
            continue
        if slot == "outer":
            need = target - (anchor.info.warmth if anchor.slot in ("top", "onepiece") else 1.0)
            if need < 0.5 and not ctx.modest:
                continue  # the weather doesn't call for a layer
            if abs(p.info.warmth - need) > 1.5 and not ctx.modest:
                continue  # too heavy or too light for today
        out.append(p)
    out.sort(key=lambda p: (-colour_score(p.colour, anchor.colour), -_kind_fit(p.info, ctx, anchor.info.formality), p.kind))
    return out[:3]


def pairing_ideas(anchor: Piece, owned, ctx: Context) -> list:
    """For one piece: what to look for in each other slot, and whether the person already owns a good match."""
    ideas = []
    base = {anchor.slot: anchor}
    for slot in needed_slots(anchor):
        colours, kinds = _suggest(slot, base, ctx, limit=4)
        good = _owned_matches(anchor, owned, slot, ctx)
        ideas.append({"slot": slot, "colours": colours, "kinds": kinds, "owned": good, "have_none": not good})
    return ideas


def style_tip(anchor: Piece) -> list:
    kind = anchor.info
    return [kind.tip or DEFAULT_TIPS[kind.category], COLOUR_TIPS[anchor.colour]]


def shopping_query(colour_label: str, kind_label: str, modest: bool = False) -> str:
    return " ".join(x for x in (colour_label.lower(), kind_label.lower(), "modest" if modest else "") if x)


def weather_from_choice(choice: str):
    return WEATHER_CHOICES[choice][1] if choice in WEATHER_CHOICES else None
