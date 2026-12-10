"""Flowering engine: a base layout plus six single-qubit petals (+6), one per chamber of the NEO indicator rack.

A petal is a one-qubit cell whose bias follows its chamber's reading on the fixed -1..+1 axis (-1 -> never 1, 0 -> half the time, +1 -> always 1), so the six petals are six coins that the indicators weight. Petals are independent of each other and of the base. Toy use: not a signal.
"""
from __future__ import annotations

import math

import numpy as np

from . import qpu

PETALS = ("ma_cross", "mt5_rsi_side", "roc_side", "mfi_side", "bollinger_side", "obv_side")   # the NEO rack's six chambers


def flower(base: qpu.QpuSpec) -> qpu.QpuSpec:
    return qpu.QpuSpec(base.name + "+flower", base.version, base.cell_sizes + (1,) * len(PETALS))


def petal_mente(readings: dict[str, float]) -> list[float]:
    """Chamber readings (-1..+1, clipped) -> MENTE coefficients (0..1) for the six petals."""
    if set(readings) != set(PETALS):
        raise ValueError("need exactly the six chamber readings")
    return [(max(-1.0, min(1.0, readings[p])) + 1) / 2 for p in PETALS]


def petal_hologram(spec: qpu.QpuSpec, k: int, ring: float | None = None) -> tuple[float, float, float]:
    """Hexagonal ring above the base spiral; petal k at 60 degrees * k."""
    base = spec.cells - len(PETALS)
    r = ring if ring is not None else math.sqrt(base + 0.5) + 1.0
    a = math.pi / 3 * k
    return (round(r * math.cos(a), 6), round(r * math.sin(a), 6), round(0.05 * base + 1.0, 6))


def sample(spec: qpu.QpuSpec, base_mente: list[float], readings: dict[str, float], shots: int = 1024, seed: int = 0) -> np.ndarray:
    return qpu.sample(spec, list(base_mente) + petal_mente(readings), shots, seed)
