"""Bankroll: Kelly-capped stakes and a daily top-up so the loop never dies. Stdlib only."""
from __future__ import annotations
import math
from sim import kelly, mult, survival

START, MIN_BANK = 1000.0, 100.0

def clock_kelly(t: float, W: float, r: float, buf: float) -> float:
    """Kelly fraction for stopping at t: win prob S(t), net odds m(t)-1."""
    p, b = survival(t, W, buf), mult(t, r) - 1.0
    return kelly(p, b) if b > 0 and p > 0 else 0.0

def max_stake(bank: float, frac: float) -> float:
    return math.floor(max(0.0, bank) * max(0.0, frac) * 100) / 100

def daily_topup(bank: float, minimum: float = MIN_BANK) -> float:
    """Called once per day on login: lift a depleted bankroll to the minimum, never above."""
    return max(bank, minimum)
