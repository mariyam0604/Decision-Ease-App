"""The facts the outfit engine works from: colours, kinds of clothing, occasions and styles.

Everything here is plain data, so it is easy to read, correct and extend. Cultural styles are
"inspired by" guides, a few colours and signature pieces each, not a claim about how anyone must dress.
"""
from dataclasses import dataclass, field

# ------------------------------------------------------------------ colours ----
# slug: (label, hex, hue in degrees or None for neutrals)
COLOURS = {
    "black": ("Black", "#1d1d1f", None), "white": ("White", "#f7f7f5", None), "grey": ("Grey", "#9a9a9a", None),
    "beige": ("Beige", "#d8c3a5", None), "cream": ("Cream", "#f3ead3", None), "navy": ("Navy", "#1f2f56", None),
    "brown": ("Brown", "#6b4a2f", None), "khaki": ("Khaki", "#b5a47a", None), "denim": ("Denim blue", "#4a6c94", None),
    "red": ("Red", "#c0302c", 0), "maroon": ("Maroon", "#6e1f2e", 350), "pink": ("Pink", "#e88aa8", 340),
    "orange": ("Orange", "#e5762b", 25), "mustard": ("Mustard", "#d6a21e", 45), "olive": ("Olive", "#707a3a", 70),
    "green": ("Green", "#2f8a4c", 130), "teal": ("Teal", "#1b7f86", 180), "blue": ("Blue", "#2f6fd0", 215),
    "lavender": ("Lavender", "#a994d6", 260), "purple": ("Purple", "#6b3f94", 280),
}
NEUTRALS = frozenset(k for k, v in COLOURS.items() if v[2] is None)
PATTERNS = {"solid": "Plain", "striped": "Striped", "checked": "Checked", "printed": "Printed or floral"}

COLOUR_TIPS = {
    "black": "Black goes with nearly everything. Add one lighter piece so it doesn't feel heavy.",
    "white": "White is easy to pair. It looks freshest next to one colour, not three.",
    "grey": "Grey is calm and flexible. It lets a brighter colour be the star.",
    "beige": "Beige is warm and soft. Try it with white, navy, olive or brown.",
    "cream": "Cream is gentler than white. It suits earthy colours and denim.",
    "navy": "Navy works almost like a neutral. It looks sharp with beige, white or grey.",
    "brown": "Brown pairs well with cream, beige, olive and denim.",
    "khaki": "Khaki is a relaxed neutral. White, navy and olive all sit well with it.",
    "denim": "Denim blue goes with white, grey, beige and black.",
    "red": "Red is bold, so let it lead. Keep the rest neutral: black, white, navy or denim.",
    "maroon": "Maroon feels rich. Cream, beige, mustard and grey suit it well.",
    "pink": "Pink is soft with grey, white, navy or olive, and fun with another warm colour.",
    "orange": "Orange pops against navy, denim, white or brown.",
    "mustard": "Mustard glows with navy, maroon, olive, white or denim.",
    "olive": "Olive is earthy. Cream, beige, white, brown and mustard are easy matches.",
    "green": "Green looks good with white, cream, denim, beige and navy.",
    "teal": "Teal pairs nicely with cream, mustard, white, grey or navy.",
    "blue": "Blue is clean and bright with white, beige, grey or khaki.",
    "lavender": "Lavender is gentle with white, grey, cream or navy.",
    "purple": "Purple is strong. Grey, white, cream or black keep it balanced.",
}

_GOOD_PAIRS = {frozenset(p): s for p, s in (
    (("maroon", "mustard"), 82), (("teal", "mustard"), 82), (("navy", "mustard"), 88), (("navy", "orange"), 80),
    (("navy", "beige"), 95), (("navy", "white"), 95), (("denim", "white"), 92), (("brown", "cream"), 92),
    (("brown", "beige"), 92), (("olive", "cream"), 90), (("olive", "mustard"), 84), (("grey", "pink"), 88),
    (("navy", "denim"), 62), (("black", "white"), 94), (("black", "grey"), 88), (("khaki", "navy"), 92),
    (("khaki", "white"), 92), (("denim", "beige"), 88), (("denim", "grey"), 88), (("denim", "black"), 80),
)}
_BAD_PAIRS = {frozenset(p): s for p, s in (
    (("black", "navy"), 48), (("black", "brown"), 52), (("red", "orange"), 36), (("red", "pink"), 50),
    (("red", "green"), 40), (("purple", "orange"), 42), (("navy", "brown"), 66), (("blue", "purple"), 52),
    (("green", "blue"), 52),
)}


def colour_score(a: str, b: str) -> int:
    """How well two colours sit together, 0 to 100."""
    if a == b:
        return 85 if a in NEUTRALS else 66
    pair = frozenset((a, b))
    if pair in _GOOD_PAIRS:
        return _GOOD_PAIRS[pair]
    if pair in _BAD_PAIRS:
        return _BAD_PAIRS[pair]
    ha, hb = COLOURS[a][2], COLOURS[b][2]
    if ha is None or hb is None:
        return 84  # a neutral with anything
    gap = abs(ha - hb)
    gap = min(gap, 360 - gap)
    if gap <= 35:
        return 76      # neighbours on the colour wheel
    if gap >= 150:
        return 72      # opposites
    if 100 <= gap < 150:
        return 60
    return 44


# -------------------------------------------------------------------- kinds ----
@dataclass(frozen=True)
class Kind:
    slug: str
    label: str
    category: str           # top, bottom, onepiece, outer, shoes, accessory
    warmth: float           # how warm it is to wear: 0.5 very light to 4 very warm
    formality: float        # 1 casual, 2 smart casual, 3 formal
    modest: str = "y"       # y = covers well, o = covers well only with an outer layer, n = not covering
    cultures: frozenset = field(default_factory=frozenset)   # empty = fits any style
    vibes: frozenset = field(default_factory=frozenset)
    sport: bool = False
    festive: bool = False
    wrap: bool = False      # accessories only: a scarf-like wrap (scarf, dupatta, headscarf)
    rain_ok: bool = False
    tip: str = ""


def _k(slug, label, category, warmth, formality, modest="y", cultures="", vibes="", flags="", tip=""):
    return Kind(slug, label, category, warmth, formality, modest,
                frozenset(cultures.split()), frozenset(vibes.split()),
                sport="sport" in flags.split(), festive="festive" in flags.split(),
                wrap="wrap" in flags.split(), rain_ok="rain" in flags.split(), tip=tip)


_KINDS = [
    # tops
    _k("tshirt", "T-shirt", "top", 1, 1, "o", "", "relaxed streetwear minimal sporty", "sport", "Tuck the front in for a neater look, or wear it loose and relaxed."),
    _k("long-sleeve-tee", "Long-sleeve top", "top", 1.5, 1, "y", "", "minimal relaxed classic", "sport", "A simple long-sleeve top is a great base under a jacket or cardigan."),
    _k("shirt", "Shirt", "top", 1, 2, "y", "", "classic smart preppy minimal", "", "Tuck it in for smart. Leave it open over a tee for relaxed."),
    _k("blouse", "Blouse", "top", 1, 2, "y", "", "classic smart minimal", "", "Tuck into trousers or a skirt to keep the shape neat."),
    _k("polo", "Polo shirt", "top", 1, 2, "o", "", "preppy classic relaxed", "", "Smarter than a tee and just as easy."),
    _k("tank", "Sleeveless top", "top", 0.5, 1, "n", "", "relaxed sporty", "sport", "Best for hot days. Layer a shirt over it if it cools down."),
    _k("crop-top", "Crop top", "top", 0.5, 1, "n", "", "streetwear", "", "High-waisted bottoms balance a cropped top."),
    _k("sweater", "Sweater or jumper", "top", 3, 1.5, "y", "", "relaxed minimal classic", "", "Let a collar peek out from underneath for a smart-casual look."),
    _k("hoodie", "Hoodie", "top", 3, 1, "y", "", "streetwear relaxed sporty", "sport", "Loose with slim bottoms, or slim with wider bottoms. Don't go loose on both."),
    _k("striped-top", "Striped top", "top", 1.5, 1.5, "y", "", "classic minimal", "", "Stripes are easiest with plain, solid bottoms."),
    _k("kurta", "Kurta or kameez", "top", 1, 2, "y", "pakistani indian", "classic", "festive", "Pair with shalwar, churidar, palazzo or even jeans. A dupatta finishes it."),
    _k("kurti", "Kurti", "top", 1, 1.5, "y", "pakistani indian", "relaxed classic", "", "A kurti works with straight trousers, palazzos or jeans."),
    _k("mandarin-shirt", "Mandarin-collar shirt", "top", 1, 2, "y", "chinese japanese", "minimal classic", "", "A collar with no lapel looks clean with simple trousers."),
    # bottoms
    _k("jeans", "Jeans", "bottom", 2, 1, "y", "", "relaxed streetwear classic", "", "Dark jeans dress up easily. Light jeans feel more casual."),
    _k("trousers", "Trousers", "bottom", 1.5, 2, "y", "", "classic smart minimal", "", "Straight trousers work with almost any top."),
    _k("tailored-trousers", "Tailored trousers", "bottom", 1.5, 3, "y", "", "smart classic", "", "Sharp trousers and a good belt lift a plain top."),
    _k("chinos", "Chinos", "bottom", 1.5, 2, "y", "", "preppy classic relaxed", "", "Chinos sit between jeans and dress trousers."),
    _k("wide-leg", "Wide-leg trousers", "bottom", 1.5, 2, "y", "", "minimal relaxed", "", "Pair with a fitted or neatly tucked top to balance the width."),
    _k("palazzo", "Palazzo pants", "bottom", 1, 1.5, "y", "indian pakistani thai", "relaxed", "", "Flowy palazzos suit a short or tucked-in top."),
    _k("shalwar", "Shalwar or churidar", "bottom", 1, 2, "y", "pakistani indian", "classic", "festive", "Wear with a kurta or kameez, and a dupatta if you like."),
    _k("joggers", "Joggers", "bottom", 2, 1, "y", "", "sporty streetwear relaxed", "sport", "Great with a hoodie or tee. Keep the shoes clean."),
    _k("leggings", "Leggings", "bottom", 1, 1, "n", "", "sporty relaxed", "sport", "Wear under a longer top."),
    _k("shorts", "Shorts", "bottom", 0.5, 1, "n", "", "relaxed sporty", "sport", "Best on hot days. Keep the top simple."),
    _k("skirt-midi", "Midi or maxi skirt", "bottom", 1, 2, "y", "", "classic minimal", "", "A fitted top balances a flowy skirt."),
    _k("skirt-mini", "Short skirt", "bottom", 1, 1.5, "n", "", "streetwear relaxed", "", "Pair with a relaxed top or a long cardigan."),
    # one-piece
    _k("dress-maxi", "Long dress", "onepiece", 1.5, 2, "y", "", "classic relaxed", "", "Add a belt to shape it, or leave it flowing."),
    _k("dress-midi", "Midi dress", "onepiece", 1, 2, "o", "", "classic minimal", "", "Works with flats in the day and heels in the evening."),
    _k("dress-mini", "Short dress", "onepiece", 0.5, 1.5, "n", "", "streetwear", "", "Add tights and boots on cooler days."),
    _k("jumpsuit", "Jumpsuit", "onepiece", 1, 2, "o", "", "smart minimal", "", "A belt defines the waist."),
    _k("shalwar-set", "Shalwar kameez set", "onepiece", 1.5, 2.5, "y", "pakistani indian", "classic", "festive", "Add a dupatta and matching shoes to finish it."),
    _k("abaya", "Abaya", "onepiece", 2, 2.5, "y", "", "classic minimal", "festive", "Plain abayas welcome a scarf or bag in a contrasting colour."),
    _k("cheongsam", "Cheongsam or qipao", "onepiece", 1, 3, "o", "chinese", "classic", "festive", "Keep accessories simple so the dress leads."),
    _k("sherwani", "Sherwani", "onepiece", 2, 3, "y", "pakistani indian", "classic", "festive", "Pair with churidar or shalwar and matching shoes."),
    # outer layers
    _k("cardigan", "Cardigan", "outer", 2, 1.5, "y", "", "relaxed minimal classic", "", "An open cardigan adds length and softness."),
    _k("denim-jacket", "Denim jacket", "outer", 2, 1, "y", "", "relaxed streetwear", "", "Pairs with almost anything. Keep the other pieces simple."),
    _k("blazer", "Blazer", "outer", 1.5, 3, "y", "", "smart classic", "", "Wear over a tee for smart-casual or over a shirt for smart."),
    _k("overshirt", "Overshirt", "outer", 2, 1.5, "y", "", "relaxed minimal", "", "Wear open over a plain tee."),
    _k("trench", "Trench coat", "outer", 2, 2.5, "y", "", "classic smart", "rain", "A trench works over almost everything. It's good in rain."),
    _k("coat", "Warm coat", "outer", 3.5, 2.5, "y", "", "classic smart", "rain", "Keep what's underneath slim so the coat sits well."),
    _k("puffer", "Puffer jacket", "outer", 4, 1, "y", "", "streetwear sporty relaxed", "rain", "Warm and easy. Best with relaxed outfits."),
    _k("waistcoat", "Waistcoat", "outer", 1, 3, "y", "pakistani indian italian", "classic smart", "festive", "A waistcoat adds polish over a kurta or a shirt."),
    # shoes
    _k("sneakers", "Sneakers", "shoes", 1, 1, "y", "", "relaxed streetwear minimal", "sport", "Clean white or neutral sneakers go with almost everything."),
    _k("sports-shoes", "Sports shoes", "shoes", 1, 1, "y", "", "sporty", "sport", ""),
    _k("loafers", "Loafers", "shoes", 1, 2.5, "y", "", "classic smart preppy", "", "Loafers lift chinos, trousers and jeans."),
    _k("formal-shoes", "Formal shoes", "shoes", 1, 3, "y", "", "smart classic", "", "Match your belt to your shoes."),
    _k("flats", "Flats", "shoes", 1, 2, "y", "", "classic minimal", "", ""),
    _k("heels", "Heels", "shoes", 1, 3, "y", "", "smart classic", "festive", ""),
    _k("boots", "Boots", "shoes", 2, 2, "y", "", "classic streetwear", "rain", "Boots add edge to dresses and skirts."),
    _k("sandals", "Sandals", "shoes", 0.5, 1, "y", "", "relaxed", "", "Best on warm, dry days."),
    _k("khussa", "Khussa or kolhapuri", "shoes", 1, 2.5, "y", "pakistani indian", "classic", "festive", "A traditional pair finishes a kurta or shalwar set."),
    # accessories
    _k("scarf", "Scarf", "accessory", 1, 1.5, "y", "", "classic", "wrap", "A scarf adds warmth and a bit of colour."),
    _k("dupatta", "Dupatta", "accessory", 0.5, 2.5, "y", "pakistani indian", "classic", "festive wrap", "Contrast with the kurta or match it. Let it drape."),
    _k("headscarf", "Headscarf or hijab", "accessory", 0.5, 2, "y", "", "classic minimal", "wrap", "A solid scarf is easiest to match. A printed one works with a plain outfit."),
    _k("belt", "Belt", "accessory", 0, 2.5, "y", "", "classic smart", "", "Match your belt to your shoes."),
    _k("bag", "Bag", "accessory", 0, 2, "y", "", "", "", ""),
    _k("hat", "Hat or cap", "accessory", 0.5, 1, "y", "", "streetwear relaxed", "", ""),
]
KINDS = {k.slug: k for k in _KINDS}
CATEGORY_LABELS = {"top": "Tops", "bottom": "Bottoms", "onepiece": "Dresses and sets", "outer": "Layers and jackets",
                   "shoes": "Shoes", "accessory": "Accessories"}
CATEGORIES = tuple(CATEGORY_LABELS)

DEFAULT_TIPS = {
    "top": "Pair it with a bottom in a colour that doesn't compete.",
    "bottom": "Pair it with a simple top so the bottom can do the talking.",
    "onepiece": "Keep the extras simple: one pair of shoes and one accessory.",
    "outer": "Let the layer sit over a simple outfit.",
    "shoes": "Shoes look best when they match the mood of the outfit.",
    "accessory": "One accessory is usually enough.",
}

# ---------------------------------------------------------------- occasions ----
# slug: (label, emoji, formality target)
OCCASIONS = {
    "everyday": ("Everyday", "🌤️", 1.5), "work": ("Work or study", "💼", 2.3), "formal": ("Formal event", "🎩", 3),
    "festive": ("Celebration or festive", "🎉", 3), "party": ("Party or night out", "🥂", 2.7),
    "date": ("Date", "💛", 2.5), "workout": ("Workout", "🏃", 1),
}

# ------------------------------------------------------------------ weather ----
# slug: (label, feels-like temperature in °C)
WEATHER_CHOICES = {"hot": ("Hot", 32), "warm": ("Warm", 25), "mild": ("Mild", 18), "cool": ("Cool", 12), "cold": ("Cold", 4)}

# ------------------------------------------------------------------- styles ----
# slug: (label, favoured colours, signature kinds, tip)
CULTURES = {
    "pakistani": ("Pakistani", "maroon mustard teal green pink cream navy white",
                  "kurta shalwar-set shalwar dupatta khussa waistcoat",
                  "A matching or contrasting dupatta finishes a kurta."),
    "indian": ("Indian", "mustard maroon teal pink orange cream green",
               "kurta kurti palazzo shalwar dupatta khussa",
               "Pair a kurti with palazzos, churidar or jeans, and add a dupatta."),
    "western": ("Western", "black white grey navy denim beige olive",
                "jeans tshirt shirt blazer sneakers chinos denim-jacket",
                "Start with a good pair of jeans or trousers and a simple top."),
    "korean": ("Korean-inspired", "beige cream grey white black navy lavender pink",
               "cardigan wide-leg hoodie sneakers sweater",
               "Layer soft neutrals, and balance wide-leg trousers with a fitted top."),
    "japanese": ("Japanese-inspired", "black white grey beige navy olive",
                 "wide-leg overshirt mandarin-shirt cardigan",
                 "Keep a calm palette and relaxed proportions."),
    "chinese": ("Chinese-inspired", "red black white navy cream teal",
                "mandarin-shirt cheongsam",
                "A collar with no lapel and a bold single colour make a clean look."),
    "thai": ("Thai-inspired", "mustard orange pink teal green white cream",
             "palazzo sandals dress-maxi",
             "Light, breathable pieces in cheerful colours suit warm days."),
    "french": ("French-inspired", "navy white cream beige black red",
               "striped-top trench flats blazer skirt-midi blouse",
               "Keep it simple: a striped top, good trousers and one accessory."),
    "italian": ("Italian-inspired", "navy beige brown white olive cream",
                "loafers blazer tailored-trousers belt formal-shoes",
                "Well-fitting pieces, a belt and good shoes carry the look."),
}
VIBES = {
    "classic": "Classic", "minimal": "Minimal", "smart": "Smart", "relaxed": "Relaxed",
    "streetwear": "Streetwear", "sporty": "Sporty", "preppy": "Preppy",
}


# Colours that make sense for a kind when we suggest one the person doesn't own (no white denim jacket,
# no khaki trainers). Kinds not listed can be any colour. Only suggestions use this; your own clothes are
# whatever colour they are.
KIND_COLOURS = {
    "sneakers": "white black grey navy beige",
    "sports-shoes": "white black grey navy",
    "loafers": "black brown navy beige",
    "formal-shoes": "black brown navy",
    "flats": "black beige white navy brown",
    "heels": "black beige white navy maroon",
    "boots": "black brown beige olive",
    "sandals": "brown black beige white",
    "khussa": "brown mustard maroon black cream beige",
    "jeans": "denim black grey white navy",
    "denim-jacket": "denim black white",
    "joggers": "grey black navy olive",
    "leggings": "black grey navy maroon",
    "shorts": "khaki denim black navy white beige",
    "chinos": "beige khaki navy olive grey cream brown black",
    "trousers": "black navy grey beige khaki brown olive cream",
    "tailored-trousers": "black navy grey beige brown cream",
    "wide-leg": "black navy grey beige cream white brown olive",
    "puffer": "black navy olive grey beige",
    "coat": "black navy beige grey brown olive",
    "trench": "beige khaki black navy",
    "blazer": "black navy grey beige brown",
    "waistcoat": "black navy grey maroon cream",
    "hoodie": "grey black navy white olive maroon",
    "sweater": "grey black navy beige cream olive maroon brown",
    "tshirt": "white black grey navy beige olive maroon teal mustard blue pink",
    "tank": "white black grey navy beige pink",
}


def colours_for_kind(slug: str, preferred) -> list:
    """The colours in `preferred` that suit this kind, in that order, then the rest of its usual colours."""
    allowed = KIND_COLOURS.get(slug)
    if allowed is None:
        return list(preferred)
    names = allowed.split()
    return [c for c in preferred if c in names] + [c for c in names if c not in preferred]


# "I usually wear": women's, men's or no preference. Only used when we suggest pieces the person may not own,
# so someone who shops for men isn't shown blouses and skirts. Their own clothes are never filtered.
WOMENS_ONLY = frozenset({"blouse", "crop-top", "kurti", "skirt-midi", "skirt-mini", "dress-maxi", "dress-midi",
                         "dress-mini", "jumpsuit", "abaya", "cheongsam", "heels", "flats", "palazzo", "headscarf",
                         "dupatta"})
MENS_ONLY = frozenset({"sherwani", "waistcoat"})
SHOP_CHOICES = {"any": "No preference", "women": "Women's clothes", "men": "Men's clothes"}


def suits_shop(slug: str, shop: str) -> bool:
    if shop == "women":
        return slug not in MENS_ONLY
    if shop == "men":
        return slug not in WOMENS_ONLY
    return True
