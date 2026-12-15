"""Tarot-themed cards for the meshMeta game: Major Arcana + minor symbol cards. Stdlib only.

Each Major Arcana card is a *door* into one game mechanic, sorted by a rhetorical category
(Aristotle's appeals: ethos / pathos / logos, plus kairos = the right moment).
Numerals are shown three ways for teaching: Arabic, Roman, and Babylonian base-60 cuneiform.
"""
from __future__ import annotations
from dataclasses import dataclass

def roman(n: int) -> str:
    if n == 0:
        return "N"                       # 'nulla': Romans had no zero glyph
    out = ""
    for v, s in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out

UNIT, TEN = "\U00012079", "\U0001230B"   # cuneiform DISH (1) and U (10)

def cuneiform(n: int) -> str:
    """Babylonian numeral for 0 < n < 60 (additive 10s and 1s). 0 has no sign: returns '' ."""
    if not 0 <= n < 60:
        raise ValueError("0..59 only")
    return TEN * (n // 10) + UNIT * (n % 10)

@dataclass(frozen=True)
class Card:
    n: int
    name: str
    door: str         # rhetorical category
    mechanic: str     # which game module this card opens
    @property
    def numerals(self) -> dict:
        return {"arabic": str(self.n), "roman": roman(self.n), "cuneiform": cuneiform(self.n)}

MAJOR = [
    Card(0, "The Fool", "kairos", "loop.open: the first stake"),
    Card(1, "The Magician", "logos", "sim.mult: e^{rt} growth"),
    Card(2, "The High Priestess", "ethos", "ledger.commit: the hidden burst point"),
    Card(3, "The Empress", "pathos", "territory.reinforce: +ABCD"),
    Card(4, "The Emperor", "ethos", "territory.window: defense sets W"),
    Card(5, "The Hierophant", "ethos", "README footprint: the teaching rule"),
    Card(6, "The Lovers", "pathos", "loop.flip: the choice of +ABCD or -ABCD"),
    Card(7, "The Chariot", "logos", "territory.flower: the 7-cell expansion"),
    Card(8, "Strength", "pathos", "bankroll.max_stake: restraint"),
    Card(9, "The Hermit", "logos", "streak: the daily return"),
    Card(10, "Wheel of Fortune", "kairos", "rng source: CSPRNG or QPU"),
    Card(11, "Justice", "ethos", "ledger.verify: the signed chain"),
    Card(12, "The Hanged Man", "kairos", "loop.HOLD: waiting while the multiplier grows"),
    Card(13, "Death", "pathos", "BURST: the round ends at 0"),
    Card(14, "Temperance", "logos", "bankroll.clock_kelly: the balanced stake"),
    Card(15, "The Devil", "pathos", "prospect theory: why the small chance tempts"),
    Card(16, "The Tower", "kairos", "territory.capture: -ABCD flips a cell"),
    Card(17, "The Star", "pathos", "bankroll.daily_topup: hope returns"),
    Card(18, "The Moon", "ethos", "client clock is not trusted"),
    Card(19, "The Sun", "logos", "CASHOUT: the payout"),
    Card(20, "Judgement", "kairos", "loop.settle: the reveal"),
    Card(21, "The World", "logos", "flower_progress == 7: the completed flower"),
]

DOORS = ("ethos", "pathos", "logos", "kairos")

def by_door() -> dict[str, list[Card]]:
    d: dict[str, list[Card]] = {k: [] for k in DOORS}
    for c in MAJOR:
        d[c.door].append(c)
    return d

# Minor symbol cards: shape per suit, rank 1..10 reuses the numerals above.
SUITS = {"Wands": "△", "Cups": "○", "Swords": "◇", "Pentacles": "⬡"}   # ⬡ matches the hex grid

def minor(suit: str, rank: int) -> dict:
    return {"suit": suit, "shape": SUITS[suit], "rank": rank, "roman": roman(rank), "cuneiform": cuneiform(rank)}

# Animation: keyframes as data (UI-agnostic). t in 0..1, scale/rotate/opacity; a renderer interpolates.
ANIMATIONS = {
    "draw": [(0.0, 0.6, -15, 0.0), (0.6, 1.1, 3, 1.0), (1.0, 1.0, 0, 1.0)],      # (t, scale, rotate_deg, opacity)
    "flip": [(0.0, 1.0, 0, 1.0), (0.5, 0.0, 90, 1.0), (1.0, 1.0, 0, 1.0)],
    "burst": [(0.0, 1.0, 0, 1.0), (0.3, 1.4, 20, 1.0), (1.0, 2.0, 45, 0.0)],
}
