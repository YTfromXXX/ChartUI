"""Pinkpop-OS — QPU circuit map navigation and Mill Watch state manager.

Packages
--------
pinkpop_os.map_nav   — QPU node graph (SC / GR / KI), routing, AMAGI score
pinkpop_os.mill_watch— Mill Watch ×N gear-slot state machine
pinkpop_os.amagi     — AMAGI distance / calibration calculation
"""

from .map_nav import MapNav, QPUNode, QPUEdge, NodeKind
from .mill_watch import MillWatchState, GearSlot
from .amagi import amagi_score, amagi_distance

__version__ = "0.1.0"
__all__ = [
    "MapNav", "QPUNode", "QPUEdge", "NodeKind",
    "MillWatchState", "GearSlot",
    "amagi_score", "amagi_distance",
]
