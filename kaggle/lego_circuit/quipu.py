"""Knot numbers (quipu style) and a lettered knot card. A teaching model of the number idea, not a claim about any historical cord.

Number rule used here (the usual description of the Andean quipu):
  * each cord place is a power of ten, the highest place nearest the main cord;
  * in the tens place and above, a digit d is a cluster of d single (overhand) knots;
  * in the units place, a digit n from 2 to 9 is ONE long knot with n turns, and 1 is a figure-eight knot;
  * 0 is no knot at all.
A card is a set of cords named by letters (A, B, C...), the way Japanese straw-counting names its cords in iroha order;
each cord holds one number. Nothing here reads a hand or a chart; see docs/plans/2026-12_knot_punchcard_handtrack.md.
"""
from __future__ import annotations

SINGLE, LONG, EIGHT = "single", "long", "eight"
MAX_PLACES = 9


def encode_digit(d: int, units: bool) -> tuple[str, int] | None:
    if not 0 <= d <= 9:
        raise ValueError("a digit is 0..9")
    if d == 0:
        return None
    if units:
        return (EIGHT, 1) if d == 1 else (LONG, d)
    return (SINGLE, d)


def encode(n: int, places: int | None = None) -> list[tuple[str, int] | None]:
    """Knots per place, highest place first. `places` pads with empty places so cords line up on a card."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")
    digits = [int(c) for c in str(n)]
    if places is not None:
        if len(digits) > places:
            raise ValueError("number does not fit the cord")
        digits = [0] * (places - len(digits)) + digits
    if len(digits) > MAX_PLACES:
        raise ValueError(f"at most {MAX_PLACES} places")
    return [encode_digit(d, units=(i == len(digits) - 1)) for i, d in enumerate(digits)]


def decode(cord: list[tuple[str, int] | None]) -> int:
    value = 0
    for i, knot in enumerate(cord):
        units = i == len(cord) - 1
        if knot is None:
            d = 0
        else:
            kind, count = knot
            if units and kind == EIGHT and count == 1:
                d = 1
            elif units and kind == LONG and 2 <= count <= 9:
                d = count
            elif not units and kind == SINGLE and 1 <= count <= 9:
                d = count
            else:
                raise ValueError(f"knot {knot!r} is not valid in place {len(cord) - 1 - i}")
        value = value * 10 + d
    return value


def render(cord: list[tuple[str, int] | None]) -> str:
    """One line per cord, highest place first: o o o = three single knots, ((( = long knot turns, 8 = figure-eight, - = empty."""
    out = []
    for knot in cord:
        if knot is None:
            out.append("-")
        else:
            kind, count = knot
            out.append(" ".join("o" * count) if kind == SINGLE else "(" * count if kind == LONG else "8")
    return " | ".join(out)


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def card(values: dict[str, int], places: int = 4) -> dict[str, list]:
    """Letter-named cords, each holding one number, in letter order."""
    bad = [k for k in values if len(k) != 1 or k not in LETTERS]
    if bad:
        raise ValueError(f"cord names are single letters A-Z, not {bad}")
    return {k: encode(values[k], places) for k in sorted(values)}


def read_card(c: dict[str, list]) -> dict[str, int]:
    return {k: decode(v) for k, v in c.items()}
