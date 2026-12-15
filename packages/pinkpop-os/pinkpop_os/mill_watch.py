"""Mill Watch — ×N gear-slot state machine.

Manages the state of N gear slots (active/inactive, colour assignment,
Mente linkage).  Serialises to a dict for the chartui MillWatch component.

Usage
-----
    mw = MillWatchState(count=12)
    mw.activate(0, mente=9.88, label="S1")
    mw.activate(3, mente=1.24, label="S2")
    props = mw.to_chartui_props()
    # → {"count": 12, "label": "MILL WATCH ×12", "activeSlots": [0, 3], ...}
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

NEON_PALETTE = [
    "#39ff14", "#ff073a", "#0ff0fc", "#bc13fe",
    "#fe5f00", "#ffff00", "#ff44cc", "#00bfff",
    "#7fff00", "#ff4500", "#da70d6", "#1e90ff",
]


@dataclass
class GearSlot:
    index: int
    active: bool = False
    mente: float = 0.0
    label: str = ""          # e.g. "S1 多聞天"
    color: str = ""          # auto-assigned from NEON_PALETTE

    def __post_init__(self) -> None:
        if not self.color:
            self.color = NEON_PALETTE[self.index % len(NEON_PALETTE)]


class MillWatchState:
    """State manager for Mill Watch ×N."""

    def __init__(self, count: int = 12) -> None:
        self.count = count
        self._slots: list[GearSlot] = [GearSlot(index=i) for i in range(count)]

    # ── mutation ──────────────────────────────────────────────────────────────

    def activate(self, index: int, mente: float = 0.0, label: str = "") -> None:
        self._slots[index].active = True
        self._slots[index].mente  = mente
        self._slots[index].label  = label

    def deactivate(self, index: int) -> None:
        self._slots[index].active = False

    def apply_mente_result(self, mente_result: dict) -> None:
        """Apply check_sigma_mente() output to gear slots.

        Slots are assigned in order of the 四天王 (S1→slot 0, S2→slot 3,
        S3→slot 6, S4→slot 9) so they spread evenly around a ×12 ring.
        """
        king_to_gear = {"S1": 0, "S2": 3, "S3": 6, "S4": 9}
        for slot_dict in mente_result.get("slots", []):
            gear_idx = king_to_gear.get(slot_dict["slot"], 0)
            self.activate(
                gear_idx,
                mente=slot_dict["mente"],
                label=f"{slot_dict['slot']} {slot_dict['king']}",
            )

    # ── serialisation ─────────────────────────────────────────────────────────

    @property
    def active_indices(self) -> list[int]:
        return [s.index for s in self._slots if s.active]

    def to_chartui_props(self) -> dict:
        """Return dict for chartui MillWatch component."""
        return {
            "count":       self.count,
            "label":       f"MILL WATCH ×{self.count}",
            "activeSlots": self.active_indices,
            "slots": [
                {
                    "index":  s.index,
                    "active": s.active,
                    "mente":  s.mente,
                    "label":  s.label,
                    "color":  s.color,
                }
                for s in self._slots
            ],
        }

    def __repr__(self) -> str:
        active = self.active_indices
        return f"MillWatchState(count={self.count}, active={active})"
