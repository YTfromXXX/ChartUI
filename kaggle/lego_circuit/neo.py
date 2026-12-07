"""NEO indicator rack (toy model): two attached indicators, a regime state, handle density and mass.

Everything is synthetic. The two indicators are plain textbook ones written here (moving-average
cross, RSI-like), not copies of any third-party MT5 indicator. "Kakuhen" is only the name of the
high-probability state in our game loop. This is not trading advice and predicts nothing.
"""
from __future__ import annotations

import math
import random

ENTER_STREAK = 4      # bars of agreement to enter the state
EXIT_MISS = 1         # consecutive bars of disagreement to leave it


def synth_prices(seed: int, n: int = 120) -> list[float]:
    rnd, p, out = random.Random(seed), 100.0, []
    drift = 0.0
    for i in range(n):
        if i % 30 == 0:
            drift = rnd.uniform(-0.4, 0.4)
        p *= 1 + (drift + rnd.gauss(0, 0.8)) / 100
        out.append(round(p, 4))
    return out


def sma(xs: list[float], k: int, i: int) -> float:
    w = xs[max(0, i - k + 1): i + 1]
    return sum(w) / len(w)


def rsi(xs: list[float], k: int, i: int) -> float:
    w = xs[max(0, i - k): i + 1]
    ups = sum(max(b - a, 0) for a, b in zip(w, w[1:]))
    dns = sum(max(a - b, 0) for a, b in zip(w, w[1:]))
    return 50.0 if ups + dns == 0 else 100 * ups / (ups + dns)


def ma_cross(xs, i):
    return 1 if sma(xs, 5, i) > sma(xs, 20, i) else -1


def rsi_side(xs, i):
    v = rsi(xs, 14, i)
    return 1 if v > 62 else -1 if v < 38 else 0


def roc(xs: list[float], k: int, i: int) -> float:
    """Momentum as rate of change over k bars, in percent."""
    j = max(0, i - k)
    return 100 * (xs[i] - xs[j]) / xs[j]


def roc_side(xs, i):
    v = momentum_value(xs, i)
    return 1 if v > 0.25 else -1 if v < -0.25 else 0


# The permanent Y axis: every curve is drawn on this fixed range and is never auto-rescaled.
# Values are squeezed into it by a fixed map (tanh or a fixed linear scale), then clipped.
Y_MIN, Y_MAX = -1.0, 1.0


def _clip(v: float) -> float:
    return max(Y_MIN, min(Y_MAX, v))


def momentum_value(xs, i):
    return _clip(math.tanh(roc(xs, 10, i) / 4))


def ma_value(xs, i):
    return _clip(math.tanh((sma(xs, 5, i) - sma(xs, 20, i)) / sma(xs, 20, i) * 100 / 2))


def rsi_value(xs, i):
    return _clip((rsi(xs, 14, i) - 50) / 50)


INDICATORS = {"ma_cross": ma_cross, "rsi_side": rsi_side, "roc_side": roc_side}
CURVES = {"ma_cross": ma_value, "rsi_side": rsi_value, "roc_side": momentum_value}


def run(seed: int = 5, n: int = 120, attached=("ma_cross", "rsi_side")) -> dict:
    """Slots are filled in order; the state needs every attached indicator to agree (all +1 or all -1)."""
    xs = synth_prices(seed, n)
    streak = miss = 0
    on = False
    bars = []
    for i in range(n):
        sig = [INDICATORS[a](xs, i) for a in attached]
        agree = sig[0] != 0 and all(s == sig[0] for s in sig)
        streak = streak + 1 if agree else 0
        miss = 0 if agree else miss + 1
        if not on and streak >= ENTER_STREAK:
            on = True
        elif on and miss >= EXIT_MISS:
            on = False
        bars.append({"i": i, "price": xs[i], "signals": sig, "kakuhen": on})
    return {"seed": seed, "attached": list(attached), "bars": bars,
            "curves": {a: [round(CURVES[a](xs, i), 5) for i in range(n)] for a in attached},
            "y_axis": [Y_MIN, Y_MAX],
            "kakuhen_share": round(sum(b["kakuhen"] for b in bars) / n, 4),
            "handles": measure(len(attached))}


def measure(n_handles: int, radius: float = 1.0) -> dict:
    """Handles sit on the octagon's vertices (45 degrees apart). Handle k has mass 1+k (cubes differ).

    density = total mass / area of the regular octagon with circumradius ``radius`` (2*sqrt(2)*R^2)."""
    if not 0 <= n_handles <= 8:
        raise ValueError("an octagon has room for 0..8 handles")
    hs = [{"slot": k, "mass": 1 + k, "x": round(radius * math.cos(k * math.pi / 4), 6),
           "y": round(radius * math.sin(k * math.pi / 4), 6)} for k in range(n_handles)]
    mass = sum(h["mass"] for h in hs)
    area = 2 * math.sqrt(2) * radius ** 2
    cx = sum(h["mass"] * h["x"] for h in hs) / mass if mass else 0.0
    cy = sum(h["mass"] * h["y"] for h in hs) / mass if mass else 0.0
    return {"handles": hs, "total_mass": mass, "area": round(area, 6),
            "density": round(mass / area, 6), "center_of_mass": [round(cx, 6), round(cy, 6)]}
