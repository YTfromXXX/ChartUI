"""meshMeta game-loop math: clock-over bet, +/-ABCD flip, streak. Stdlib only.

Run: python3 meshmeta/game/sim.py
"""
from __future__ import annotations
import math, random

# ---- 1. Clock-over (chicken race) -------------------------------------------------
# Player holds an object "in sync" for t seconds. Up to W it is safe; the hidden burst
# point is uniform over the 30 s buffer [W, W+30]. Score multiplier m(t)=exp(r*t).
BUFFER_S = 30.0

def survival(t: float, W: float, buf: float = BUFFER_S) -> float:
    if t <= W: return 1.0
    return max(0.0, 1.0 - (t - W) / buf)

def mult(t: float, r: float) -> float:
    return math.exp(r * t)

def ev_clock(t: float, W: float, r: float, base: float = 100.0, buf: float = BUFFER_S) -> float:
    return base * mult(t, r) * survival(t, W, buf)

def optimal_stop(W: float, r: float, buf: float = BUFFER_S) -> float:
    """Risk-neutral EV-max stop. d/dt[e^{rt}(1-(t-W)/buf)] = 0  ->  t-W = buf - 1/r."""
    if r * buf <= 1: return W          # growth too slow to justify any risk
    return W + buf - 1.0 / r

def mc_clock(t: float, W: float, r: float, base: float = 100.0, n: int = 200_000, seed: int = 1) -> float:
    rng = random.Random(seed); tot = 0.0
    for _ in range(n):
        burst_at = W + rng.random() * BUFFER_S
        tot += 0.0 if t > burst_at else base * mult(t, r)
    return tot / n

# ---- 2. Kelly criterion -----------------------------------------------------------
def kelly(p: float, b: float) -> float:
    """Fraction of bankroll to stake: win prob p, net odds b (win +b*stake, lose -stake)."""
    return max(0.0, (b * p - (1 - p)) / b)

# ---- 3. +ABCD / -ABCD flip (prospect theory view) ---------------------------------
ALPHA, LAMBDA, GAMMA = 0.88, 2.25, 0.61     # Tversky & Kahneman 1992

def pt_value(x: float) -> float:
    return x ** ALPHA if x >= 0 else -LAMBDA * (-x) ** ALPHA

def pt_weight(p: float, g: float = GAMMA) -> float:
    return p ** g / (p ** g + (1 - p) ** g) ** (1 / g)

def pt_utility(p_win: float, gain: float, loss: float) -> float:
    return pt_weight(p_win) * pt_value(gain) + pt_weight(1 - p_win) * pt_value(-loss)

SAFE    = dict(p=0.90, gain=10.0, loss=10.0)    # +ABCD: bank points
REVERSE = dict(p=0.10, gain=100.0, loss=5.0)    # -ABCD: flip territory (net +100 / lose 5); EV < safe on purpose

def flip_report() -> dict:
    ev = lambda o: o["p"] * o["gain"] - (1 - o["p"]) * o["loss"]
    return {
        "ev_safe": ev(SAFE), "ev_reverse": ev(REVERSE),
        "pt_safe": pt_utility(SAFE["p"], SAFE["gain"], SAFE["loss"]),
        "pt_reverse": pt_utility(REVERSE["p"], REVERSE["gain"], REVERSE["loss"]),
        "kelly_reverse": kelly(REVERSE["p"], REVERSE["gain"] / REVERSE["loss"]),
    }

# ---- 4. Streak base multiplier ----------------------------------------------------
def streak_base(days: int, cap: float = 3.0) -> float:
    """Diminishing, capped growth: 1 + 0.5*ln(1+days). Cap keeps late game from running away."""
    return min(cap, 1.0 + 0.5 * math.log1p(max(0, days)))

if __name__ == "__main__":
    W, r = 60.0, 0.06
    t_star = optimal_stop(W, r)
    print(f"clock-over: W={W}s r={r}/s  optimal stop={t_star:.1f}s "
          f"(analytic EV {ev_clock(t_star,W,r):.0f}, MC {mc_clock(t_star,W,r):.0f})")
    for t in (W, t_star, W + 28):
        print(f"  stop {t:5.1f}s  mult x{mult(t,r):6.2f}  survive {survival(t,W):.2f}  EV {ev_clock(t,W,r):7.1f}")
    print("flip:", {k: round(v, 3) for k, v in flip_report().items()})
    print("streak base:", {d: round(streak_base(d), 2) for d in (0, 1, 7, 30, 100)})
