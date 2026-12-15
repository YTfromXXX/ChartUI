"""AMAGI — calibration distance / quality score.

AMAGI 0.820  seen on MAP NAV display means:
  82.0% of SC nodes are active / in-calibration.

Formula
-------
  amagi_score(active, total) = active / total          → [0, 1]
  amagi_distance(a, b)       = |amagi_score(a) - amagi_score(b)|
"""
from __future__ import annotations


def amagi_score(active: int, total: int) -> float:
    """Return AMAGI calibration score [0.0–1.0]."""
    if total <= 0:
        return 0.0
    return round(min(1.0, max(0.0, active / total)), 6)


def amagi_distance(score_a: float, score_b: float) -> float:
    """Absolute AMAGI distance between two nodes or maps."""
    return round(abs(score_a - score_b), 6)


def amagi_from_mente(mente_total: float, mente_const: float = 2.288198) -> float:
    """Convert a Mente total to an AMAGI proxy score.

    Uses the ratio of mente_total to the full 四天王 ceiling
    (4 × mente_const × max_shape_pts) as a normalised quality measure.
    """
    # four kings max mente ≈ 4 × 2.2882 × 6 (CUBE pts) = 54.9
    ceiling = 4 * mente_const * 6
    return round(min(1.0, mente_total / ceiling), 6)
