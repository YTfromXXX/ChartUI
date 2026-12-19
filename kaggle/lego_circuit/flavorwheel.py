"""The flavour wheel's generic words (read from the picture): 4 families, 8 groups, 72 leaf words. The count 72 matches the 72 sigil slots, so slot s is leaf s (1-based, in this order).
Firm from the picture: the 4 families and the 72 leaf words in wheel order. The middle groups (BLOSSOMS, LEMON, FRESH ...) are my approximate regrouping of the wheel's rings, not exact.

Only generic flavour and ingredient words live here. The product names printed on the picture's outer rings and on the Sativa/Indica chart are NOT in this file or anywhere in the repo;
they stay in a private local file (see seedgrid.py)."""

WHEEL = {
    "SWEET": {"FLOWERY": {"BLOSSOMS": ("mimosa", "lilac", "orange", "cherry", "apricot"), "ROSE-LIKE": ("violette", "rose", "jasmin")},
              "FRUITY": {"BERRIES": ("blueberry", "raspberry", "strawberry"), "TROPICAL": ("pineapple", "mango", "mellon", "guava"), "ROSACEAE": ("pear", "apple", "peach", "plum")}},
    "SOUR": {"CITRUS": {"LEMON": ("lemon grass", "sweet lemon", "lime", "bread fruit", "grapefruit"), "ORANGE": ("mandarine", "sweet orange", "blood orange", "pink grapefruit")},
             "DAIRY": {"MILK": ("sour milk", "blue cheese", "cream cheese"), "CREAM": ("whipped cream", "sour cream", "butter")}},
    "BITTER": {"NUTTY": {"FRESH": ("macadamia", "walnut", "almond", "pistachio", "sesame", "peanut", "chestnut"), "ROASTED": ("cucumber", "peas", "chives", "onion", "tobacco", "tea", "cocoa", "coffee")},
              "VEGETAL": {"PLANTS": ("vinegar", "metallic", "ammonia"), "SALTY": ("sea salt", "pink salt")}},
    "SPICY": {"WARM": {"SPICES": ("cedar", "black pepper", "green pepper", "rosemary", "sage", "basilicum", "thyme", "dill", "cinnamon", "saffron", "cloves", "parsley", "fennell")},
              "SHARP": {"HERBS": ("ginger", "mint"), "CHILI": ("naga", "jalapeno", "tabasco")}},
}
LEAVES = tuple(w for fam in WHEEL.values() for mid in fam.values() for grp in mid.values() for w in grp)
FAMILY = {w: f for f, mid in WHEEL.items() for grp in mid.values() for g in grp.values() for w in g}
GROUP = {w: g for mid in WHEEL.values() for grp in mid.values() for g, ws in grp.items() for w in ws}
LETTER = {"SWEET": "S", "SOUR": "R", "BITTER": "B", "SPICY": "P"}
# 18 botanical units: 8 blossom / rose-like words and 10 herb or spice words from the wheel
BOTANICAL = ("mimosa", "lilac", "orange", "cherry", "apricot", "violette", "rose", "jasmin",
             "rosemary", "sage", "basilicum", "thyme", "dill", "cinnamon", "saffron", "parsley", "fennell", "mint")


def sigil_name(s: int) -> str:
    if not 1 <= s <= len(LEAVES):
        raise ValueError("sigil slot must be 1..72")
    return LEAVES[s - 1]
