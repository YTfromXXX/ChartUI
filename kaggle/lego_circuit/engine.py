"""Orange spring, purple engine (toy model).

Orange = the momentum curve (neo.momentum_value). It drives a damped spring: the spring position follows the
orange value with overshoot and stores energy. Purple = the money-flow curve (neo.mfi_value). It feeds an
engine: positive purple is torque, and the stored spring energy is released as extra torque only while
purple confirms (purple above GATE). The engine's speed omega is what the Animal chart's vortex can show.

A game mechanic, not physics of any real device and not a market signal.
"""
from __future__ import annotations

K, C = 0.5, 0.7          # spring stiffness and damping (C < 2*sqrt(K): it overshoots)
GATE = 0.2               # purple level that confirms the release
A, DRAG, BOOST = 0.35, 0.12, 2.0
OMEGA_MAX = 4.0          # same range as the Animal chart's vortexSpeed clamp (-4..4)
ENERGY_SCALE = 12.0      # momentum moves slowly, so raw spring energy is small; scaled, then clipped to 0..1
ACCEL_ENERGY = 0.5       # stored energy above which the acceleration zone lights


def step_spring(x: float, v: float, target: float) -> tuple[float, float]:
    a = -K * (x - target) - C * v
    v += a
    return x + v, v


def energy(x: float, v: float, target: float) -> float:
    return min(1.0, ENERGY_SCALE * (0.5 * K * (x - target) ** 2 + 0.5 * v * v))


def step_engine(omega: float, torque_in: float, e: float) -> tuple[float, bool]:
    gate = torque_in > GATE
    torque = max(0.0, torque_in)
    omega = omega + A * torque * (1 + (BOOST * e if gate else 0.0)) - DRAG * omega
    return max(0.0, min(OMEGA_MAX, omega)), gate and e > ACCEL_ENERGY


def simulate(orange: list[float], purple: list[float]) -> list[dict]:
    if len(orange) != len(purple):
        raise ValueError("curves must have the same length")
    x = v = omega = 0.0
    out = []
    for m, p in zip(orange, purple):
        x, v = step_spring(x, v, m)
        e = energy(x, v, m)
        omega, accel = step_engine(omega, p, e)
        out.append({"spring": round(x, 5), "energy": round(e, 5), "omega": round(omega, 5), "acceleration": accel})
    return out


def from_run(run: dict) -> list[dict]:
    """Use the carpet run's own curves (roc_side = orange, mfi_side = purple)."""
    return simulate(run["curves"]["roc_side"], run["curves"]["mfi_side"])
