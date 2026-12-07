"""NEO indicator rack (toy model): two attached indicators, a regime state, handle density and mass.

Everything is synthetic. The two indicators are plain textbook ones written here (moving-average
cross, RSI-like), not copies of any third-party MT5 indicator. "Kakuhen" is only the name of the
high-probability state in our game loop. This is not trading advice and predicts nothing.
"""
from __future__ import annotations

import math
import random

ENTER_STREAK = 4      # bars of agreement to enter the state (kept for compatibility; PARAMS["enter_streak"] is the live value)
EXIT_MISS = 1

# Every tunable number of the six first-release chambers. Functions read PARAMS when they are called, so
# `with_params(rsi_period=9)` changes a run and puts the defaults back afterwards.
DEFAULTS = {
    "enter_streak": 4, "exit_miss": 1,                     # rack: bars of agreement to enter, bars of miss to leave
    "ma_fast": 5, "ma_slow": 20,                           # ma_cross
    "rsi_period": 14, "rsi_hi": 60.0, "rsi_lo": 40.0,      # mt5_rsi_side (Wilder)
    "roc_period": 10, "roc_scale": 4.0, "roc_enter": 0.25, # roc_side
    "mfi_period": 14, "mfi_hi": 60.0, "mfi_lo": 40.0,      # mfi_side
    "obv_window": 10, "obv_enter": 0.3,                    # obv_side
    "bb_period": 20, "bb_dev": 2.0,                        # bollinger_side
}
PARAMS = dict(DEFAULTS)


class with_params:
    """Context manager: `with neo.with_params(rsi_period=9): neo.run(...)`. Unknown names are an error."""

    def __init__(self, **kw):
        bad = set(kw) - set(DEFAULTS)
        if bad:
            raise KeyError(f"unknown parameter(s): {sorted(bad)}")
        self.kw, self.old = kw, {}

    def __enter__(self):
        self.old = dict(PARAMS)
        PARAMS.update(self.kw)
        return PARAMS

    def __exit__(self, *exc):
        PARAMS.clear()
        PARAMS.update(self.old)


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


def ma_cross(xs, i, vs=None):
    return 1 if sma(xs, PARAMS["ma_fast"], i) > sma(xs, PARAMS["ma_slow"], i) else -1


def rsi_side(xs, i, vs=None):
    v = rsi(xs, 14, i)
    return 1 if v > 62 else -1 if v < 38 else 0


def roc(xs: list[float], k: int, i: int) -> float:
    """Momentum as rate of change over k bars, in percent."""
    j = max(0, i - k)
    return 100 * (xs[i] - xs[j]) / xs[j]


def roc_side(xs, i, vs=None):
    v = momentum_value(xs, i)
    t = PARAMS["roc_enter"]
    return 1 if v > t else -1 if v < -t else 0


# The permanent Y axis: every curve is drawn on this fixed range and is never auto-rescaled.
# Values are squeezed into it by a fixed map (tanh or a fixed linear scale), then clipped.
Y_MIN, Y_MAX = -1.0, 1.0


def _clip(v: float) -> float:
    return max(Y_MIN, min(Y_MAX, v))


def momentum_value(xs, i, vs=None):
    return _clip(math.tanh(roc(xs, PARAMS["roc_period"], i) / PARAMS["roc_scale"]))


def ma_value(xs, i, vs=None):
    return _clip(math.tanh((sma(xs, PARAMS["ma_fast"], i) - sma(xs, PARAMS["ma_slow"], i)) / sma(xs, PARAMS["ma_slow"], i) * 100 / 2))


def rsi_value(xs, i, vs=None):
    return _clip((rsi(xs, 14, i) - 50) / 50)


def synth_volumes(seed: int, xs: list[float]) -> list[int]:
    """Invented tick-volume-like series: bigger when the price moves more. Not real traded volume."""
    rnd = random.Random(seed * 7919 + 1)
    out = []
    for i, p in enumerate(xs):
        move = abs(p - xs[i - 1]) / xs[i - 1] * 100 if i else 0.0
        out.append(int(800 * (1 + 2 * move) * rnd.uniform(0.6, 1.4)))
    return out


def mfi(xs, vs, k, i):
    """Money Flow Index with the close as the typical price (the toy has no high/low)."""
    pos = neg = 0.0
    for j in range(max(1, i - k + 1), i + 1):
        flow = xs[j] * vs[j]
        if xs[j] > xs[j - 1]:
            pos += flow
        elif xs[j] < xs[j - 1]:
            neg += flow
    return 50.0 if pos + neg == 0 else 100 * pos / (pos + neg)


def mfi_value(xs, i, vs):
    return _clip((mfi(xs, vs, PARAMS["mfi_period"], i) - 50) / 50)


def mfi_side(xs, i, vs):
    v = mfi(xs, vs, PARAMS["mfi_period"], i)
    return 1 if v > PARAMS["mfi_hi"] else -1 if v < PARAMS["mfi_lo"] else 0


def obv_value(xs, i, vs):
    """Net signed volume over the last 10 bars divided by the total volume: already inside -1..+1
    (the On Balance Volume idea, normalised by a fixed rule instead of by the data's own range)."""
    net = tot = 0
    for j in range(max(1, i - PARAMS["obv_window"] + 1), i + 1):
        tot += vs[j]
        net += vs[j] if xs[j] > xs[j - 1] else -vs[j] if xs[j] < xs[j - 1] else 0
    return _clip(net / tot) if tot else 0.0


def obv_side(xs, i, vs):
    v = obv_value(xs, i, vs)
    t = PARAMS["obv_enter"]
    return 1 if v > t else -1 if v < -t else 0


# --- Bollinger bands and the MT5-style RSI (Wilder smoothing) ---
BB_PERIOD, BB_DEV = 20, 2.0


def bollinger(xs: list[float], i: int, k: int | None = None, m: float | None = None) -> dict:
    """Middle = simple average of the last k closes, bands = middle +/- m population standard deviations
    (the MT5 built-in Bollinger Bands definition). With fewer than k bars the window is shorter."""
    k = PARAMS["bb_period"] if k is None else k
    m = PARAMS["bb_dev"] if m is None else m
    w = xs[max(0, i - k + 1): i + 1]
    mid = sum(w) / len(w)
    sd = math.sqrt(sum((p - mid) ** 2 for p in w) / len(w))
    up, lo = mid + m * sd, mid - m * sd
    return {"mid": mid, "upper": up, "lower": lo, "sd": sd,
            "percent_b": 0.5 if up == lo else (xs[i] - lo) / (up - lo),
            "bandwidth": 0.0 if mid == 0 else (up - lo) / mid}


def bollinger_z(xs, i, vs=None):
    """Position of the close inside the bands as a z-score, on the permanent Y axis: +/-3 sigma = +/-1.
    The bands themselves sit at +/- 2/3 (m / 3) and never move on this axis."""
    b = bollinger(xs, i)
    return _clip(0.0 if b["sd"] == 0 else (xs[i] - b["mid"]) / (b["sd"] * 3))


def bollinger_side(xs, i, vs=None):
    pb = bollinger(xs, i)["percent_b"]
    return 1 if pb > 1 else -1 if pb < 0 else 0


def mt5_rsi_series(xs: list[float], k: int | None = None) -> list[float]:
    """RSI as in the classic Wilder definition (MT5 iRSI): the first average is the plain mean of the first k
    changes, then avg = (avg * (k - 1) + new) / k. Before k changes exist the value is 50."""
    k = PARAMS["rsi_period"] if k is None else k
    out = [50.0] * len(xs)
    if len(xs) <= k:
        return out
    gains = [max(xs[j] - xs[j - 1], 0.0) for j in range(1, len(xs))]
    losses = [max(xs[j - 1] - xs[j], 0.0) for j in range(1, len(xs))]
    ag, al = sum(gains[:k]) / k, sum(losses[:k]) / k
    for j in range(k, len(xs)):
        if j > k:
            ag = (ag * (k - 1) + gains[j - 1]) / k
            al = (al * (k - 1) + losses[j - 1]) / k
        out[j] = 100.0 if al == 0 and ag > 0 else 50.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def mt5_rsi_value(xs, i, vs=None):
    return _clip((mt5_rsi_series(xs[: i + 1])[i] - 50) / 50)


def mt5_rsi_side(xs, i, vs=None):
    v = mt5_rsi_series(xs[: i + 1])[i]
    return 1 if v > PARAMS["rsi_hi"] else -1 if v < PARAMS["rsi_lo"] else 0


INDICATORS = {"ma_cross": ma_cross, "rsi_side": rsi_side, "roc_side": roc_side,
              "mfi_side": mfi_side, "obv_side": obv_side,
              "bollinger_side": bollinger_side, "mt5_rsi_side": mt5_rsi_side}
CURVES = {"ma_cross": ma_value, "rsi_side": rsi_value, "roc_side": momentum_value,
          "mfi_side": mfi_value, "obv_side": obv_value,
          "bollinger_side": bollinger_z, "mt5_rsi_side": mt5_rsi_value}


def agrees(votes: list[int], rule: str = "all") -> bool:
    """rule "all": every voter gives the same non-zero side. rule "majority": strictly more than half of the voters lean the same way
    (a zero vote counts as not leaning)."""
    if rule not in ("all", "majority"):
        raise ValueError("rule must be 'all' or 'majority'")
    if not votes:
        return False
    if rule == "all":
        return votes[0] != 0 and all(v == votes[0] for v in votes)
    plus, minus = sum(v > 0 for v in votes), sum(v < 0 for v in votes)
    return 2 * max(plus, minus) > len(votes)


def run(seed: int = 5, n: int = 120, attached=("ma_cross", "rsi_side"), rule: str = "all", bb_role: str = "voter") -> dict:
    """Slots are filled in order. `rule` is how the voters combine; with bb_role="lightning" the Bollinger chamber does not vote
    (it only triggers lightning in the shapes and alerts)."""
    if bb_role not in ("voter", "lightning"):
        raise ValueError("bb_role must be 'voter' or 'lightning'")
    xs = synth_prices(seed, n)
    vs = synth_volumes(seed, xs)
    streak = miss = 0
    on = False
    bars = []
    for i in range(n):
        sig = [INDICATORS[a](xs, i, vs) for a in attached]
        voters = [v for a, v in zip(attached, sig) if not (bb_role == "lightning" and a == "bollinger_side")]
        agree = agrees(voters, rule)
        streak = streak + 1 if agree else 0
        miss = 0 if agree else miss + 1
        if not on and streak >= PARAMS["enter_streak"]:
            on = True
        elif on and miss >= PARAMS["exit_miss"]:
            on = False
        bars.append({"i": i, "price": xs[i], "signals": sig, "kakuhen": on})
    return {"seed": seed, "attached": list(attached), "bars": bars,
            "curves": {a: [round(CURVES[a](xs, i, vs), 5) for i in range(n)] for a in attached},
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


# --- the revolver: six first-release chambers ---
CHAMBERS = ("ma_cross", "mt5_rsi_side", "roc_side", "mfi_side", "bollinger_side", "obv_side")


def rotate(k: int, loaded: int = 3) -> tuple[str, ...]:
    """Spin the cylinder: `loaded` consecutive chambers starting at chamber k (wraps around)."""
    if not 1 <= loaded <= len(CHAMBERS):
        raise ValueError("loaded must be 1..6")
    return tuple(CHAMBERS[(k + j) % len(CHAMBERS)] for j in range(loaded))
