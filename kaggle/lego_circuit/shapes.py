"""Geometry for Bollinger and RSI on the lattice mesh: jagged cloud, barbed wire, lightning.

All shapes live on the permanent Y axis (-1..+1, see neo.Y_MIN/Y_MAX). On that axis the 2-sigma bands are the fixed lines
+/- 2/3, the close is its z-score, and the band's *width* is shown by the shapes themselves (tooth height, wire swing).
Every bar's shapes use only bars up to that bar, so nothing looks ahead.
Synthetic teaching geometry: not a market signal.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_spec = importlib.util.spec_from_file_location("neo", Path(__file__).with_name("neo.py"))
N = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(N)


ROWS = 40                    # lattice rows over -1..+1
WIRE_PERIOD = 8              # bars per turn of the barbed wire
SQUEEZE_RATIO, RELEASE_JUMP = 0.6, 1.15


def band() -> float:
    """+/- m sigma on the +/-3 sigma axis (2/3 for the default m = 2)."""
    return N.PARAMS["bb_dev"] / 3


def node(y: float) -> float:
    """Snap a height to the nearest lattice row."""
    step = (N.Y_MAX - N.Y_MIN) / ROWS
    return round(N._clip(y) / step) * step


def _bw(xs, i):
    return N.bollinger(xs, i)["bandwidth"]


def cloud(xs: list[float]) -> list[dict]:
    """Jagged cloud: the band edges get teeth, taller when the band width is changing fast.
    tooth = min(0.12, 1.5 * |bandwidth change|/bandwidth), alternating up/down every bar."""
    out = []
    for i in range(len(xs)):
        prev = _bw(xs, i - 1) if i else _bw(xs, 0)
        cur = _bw(xs, i)
        change = 0.0 if cur == 0 else abs(cur - prev) / cur
        tooth = min(0.12, 1.5 * change)
        sign = 1 if i % 2 else -1
        out.append({"i": i, "upper": round(N._clip(band() + sign * tooth), 5),
                    "lower": round(N._clip(-band() - sign * tooth), 5), "tooth": round(tooth, 5)})
    return out


def wire(xs: list[float]) -> list[dict]:
    """Barbed wire: a wave that winds around the close (its z-score) and swings as wide as the band is, relative to
    its recent widest (bandwidth over the last 60 bars). A barb sits at each bar where the wave crosses the close."""
    out, prev_side = [], 0
    for i in range(len(xs)):
        z = N.bollinger_z(xs, i)
        widest = max(_bw(xs, j) for j in range(max(0, i - 59), i + 1)) or 1.0
        swing = 0.5 * band() * _bw(xs, i) / widest
        phase = math.sin(2 * math.pi * i / WIRE_PERIOD)
        y = N._clip(z + swing * phase)
        side = 1 if swing * phase > 0 else -1 if swing * phase < 0 else 0
        barb = bool(prev_side and side and side != prev_side)
        prev_side = side or prev_side
        out.append({"i": i, "y": round(y, 5), "swing": round(swing, 5), "barb": barb, "z": round(z, 5)})
    return out


def bolts(xs: list[float]) -> list[dict]:
    """Lightning: a bolt is born the bar a close leaves the band (percent_b outside 0..1) or the band is released from a squeeze.
    A bolt fires only on the first bar of a strike (the bar before was inside the bands), and only once a full 20-bar window exists.
    It runs from the (lattice-snapped) event point across the cloud to the opposite edge. Zigzag offsets are fixed, not random."""
    out = []
    for i in range(N.PARAMS["bb_period"], len(xs)):          # full window only
        pb = N.bollinger(xs, i)["percent_b"]
        was_inside = 0 <= N.bollinger(xs, i - 1)["percent_b"] <= 1
        kind = ("break_up" if pb > 1 else "break_down" if pb < 0 else None) if was_inside else None
        if kind is None and i >= N.PARAMS["bb_period"] + 1:
            base = sum(_bw(xs, j) for j in range(i - 20, i)) / 20
            if _bw(xs, i - 1) < SQUEEZE_RATIO * base and _bw(xs, i) > RELEASE_JUMP * _bw(xs, i - 1):
                kind = "squeeze_release"
        if kind is None:
            continue
        z = N.bollinger_z(xs, i)
        start = node(z)
        end = node(-band() if (kind == "break_up" or (kind == "squeeze_release" and z > 0)) else band())
        points = []
        for s in range(7):
            t = s / 6
            wob = 0.0 if s in (0, 6) else (0.05 if s % 2 else -0.05)
            points.append({"dx": round((t - 0.5) * 3, 3), "y": round(start + (end - start) * t + wob, 5)})
        out.append({"bar": i, "kind": kind, "z": round(z, 5), "start": start, "end": end, "points": points})
    return out


def build(xs: list[float]) -> dict:
    n = len(xs)
    return {"rows": ROWS, "band": round(band(), 5), "y_axis": [N.Y_MIN, N.Y_MAX],
            "z": [round(N.bollinger_z(xs, i), 5) for i in range(n)],
            "rsi": [round(N.mt5_rsi_value(xs, i), 5) for i in range(n)],
            "cloud": cloud(xs), "wire": wire(xs), "bolts": bolts(xs)}
