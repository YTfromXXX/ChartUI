"""cure_oracle/mente_engine.py — MENTE Score Engine + Four Kings (S1-S4 slot system).

cure-{era}-r21 — B地点第二十四画面 (Phase AC)

Core QPU backbone:
  - PHI = (1+√5)/2, MENTE_CONST = PHI×√2 ≈ 2.2882 — achievement threshold
  - S1–S4 slot system: q-value buckets derived from FIKU MOUNTAIN / Amagi altitude
  - FourKingsState: all 4 slots filled → four_kings_complete
  - Era progression: baroque → classical → romantic → modern → contemporary
  - MenteEngine: multi-run session, era tracking, cumulative achievement
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 21
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

PHI: float = (1 + 5 ** 0.5) / 2            # golden ratio ≈ 1.6180
MENTE_CONST: float = PHI * (2 ** 0.5)      # ≈ 2.2882  — achievement threshold
MENTE_THRESHOLD: float = MENTE_CONST

# S-slot q-value boundaries (consistent with FIKU MOUNTAIN: S4≥0.75, S3≥0.50)
S4_MIN: float = 0.75
S3_MIN: float = 0.50
S2_MIN: float = 0.25
S1_MIN: float = 0.0

# Era BPM reference (aligns with Famidance Kit phases)
_ERA_ORDER: list[str] = [
    "baroque",
    "classical",
    "romantic",
    "modern",
    "contemporary",
]

# mente_total thresholds per era (cumulative across runs in a session)
_ERA_THRESHOLDS: dict[str, float] = {
    "baroque":      0.0,
    "classical":    MENTE_CONST * 0.4,   # ≈ 0.9153
    "romantic":     MENTE_CONST * 0.8,   # ≈ 1.8306
    "modern":       MENTE_CONST * 1.2,   # ≈ 2.7458
    "contemporary": MENTE_CONST * 1.6,   # ≈ 3.6611
}


# ── enums ─────────────────────────────────────────────────────────────────────

class MenteSlot(str, Enum):
    S1 = "S1"
    S2 = "S2"
    S3 = "S3"
    S4 = "S4"


class SlotStatus(str, Enum):
    EMPTY    = "EMPTY"
    PARTIAL  = "PARTIAL"
    ACHIEVED = "ACHIEVED"


class KingRole(str, Enum):
    INVESTIGATOR_KING  = "INVESTIGATOR_KING"
    ACTIVIST_KING      = "ACTIVIST_KING"
    HONEY_BUNNY_KING   = "HONEY_BUNNY_KING"
    SUPER_METAL_KING   = "SUPER_METAL_KING"


# ── slot helpers ──────────────────────────────────────────────────────────────

def q_to_slot(q: float) -> MenteSlot:
    """Map a q-value to its MENTE slot."""
    if q >= S4_MIN:
        return MenteSlot.S4
    if q >= S3_MIN:
        return MenteSlot.S3
    if q >= S2_MIN:
        return MenteSlot.S2
    return MenteSlot.S1


def slot_weight(slot: MenteSlot) -> float:
    """MENTE contribution weight per slot (S4 carries MENTE_CONST/4 each)."""
    weights = {
        MenteSlot.S1: MENTE_CONST * 0.10,   # ≈ 0.2288
        MenteSlot.S2: MENTE_CONST * 0.20,   # ≈ 0.4576
        MenteSlot.S3: MENTE_CONST * 0.30,   # ≈ 0.6865
        MenteSlot.S4: MENTE_CONST * 0.40,   # ≈ 0.9153
    }
    return weights[slot]


def era_for_total(mente_total: float) -> str:
    era = "baroque"
    for name in _ERA_ORDER:
        if mente_total >= _ERA_THRESHOLDS[name]:
            era = name
    return era


# ── MenteSlotEntry ────────────────────────────────────────────────────────────

@dataclass
class MenteSlotEntry:
    slot:         MenteSlot
    player_id:    str
    ppc_role:     str
    q_value:      float
    contribution: float    # = slot_weight(slot) × q_value

    @property
    def status(self) -> SlotStatus:
        if self.q_value >= S4_MIN and self.slot == MenteSlot.S4:
            return SlotStatus.ACHIEVED
        if self.q_value >= S3_MIN and self.slot == MenteSlot.S3:
            return SlotStatus.ACHIEVED
        if self.q_value >= S2_MIN and self.slot == MenteSlot.S2:
            return SlotStatus.ACHIEVED
        if self.slot == MenteSlot.S1:
            return SlotStatus.ACHIEVED
        return SlotStatus.PARTIAL

    def to_dict(self) -> dict:
        return {
            "slot":         self.slot.value,
            "player_id":    self.player_id,
            "ppc_role":     self.ppc_role,
            "q_value":      round(self.q_value, 4),
            "contribution": round(self.contribution, 6),
            "status":       self.status.value,
        }


def build_slot_entry(player_id: str, ppc_role: str, q_value: float) -> MenteSlotEntry:
    slot = q_to_slot(q_value)
    # contribution = full slot weight (q_value selects slot; weight drives MENTE total)
    return MenteSlotEntry(
        slot=slot,
        player_id=player_id,
        ppc_role=ppc_role,
        q_value=q_value,
        contribution=slot_weight(slot),
    )


# ── FourKingsState ────────────────────────────────────────────────────────────

_SLOT_KING: dict[MenteSlot, KingRole] = {
    MenteSlot.S1: KingRole.INVESTIGATOR_KING,
    MenteSlot.S2: KingRole.ACTIVIST_KING,
    MenteSlot.S3: KingRole.HONEY_BUNNY_KING,
    MenteSlot.S4: KingRole.SUPER_METAL_KING,
}


@dataclass
class FourKingsState:
    kings: dict[MenteSlot, MenteSlotEntry] = field(default_factory=dict)

    def assign_king(self, entry: MenteSlotEntry) -> KingRole:
        self.kings[entry.slot] = entry
        return _SLOT_KING[entry.slot]

    @property
    def achieved_count(self) -> int:
        return sum(
            1 for e in self.kings.values()
            if e.status == SlotStatus.ACHIEVED
        )

    def is_four_kings(self) -> bool:
        return (
            len(self.kings) == 4
            and all(s in self.kings for s in MenteSlot)
            and self.achieved_count == 4
        )

    def missing_slots(self) -> list[str]:
        return [s.value for s in MenteSlot if s not in self.kings]

    def to_dict(self) -> dict:
        return {
            "four_kings_complete": self.is_four_kings(),
            "achieved_count":      self.achieved_count,
            "missing_slots":       self.missing_slots(),
            "kings":               {
                s.value: e.to_dict() for s, e in self.kings.items()
            },
        }


# ── MenteRun ──────────────────────────────────────────────────────────────────

@dataclass
class MenteRun:
    run_id:        str
    slot_entries:  list[MenteSlotEntry] = field(default_factory=list)
    four_kings:    FourKingsState       = field(default_factory=FourKingsState)
    _finalized:    bool                 = field(default=False, repr=False)

    def add_slot(self, player_id: str, ppc_role: str, q_value: float) -> MenteSlotEntry:
        entry = build_slot_entry(player_id, ppc_role, q_value)
        self.slot_entries.append(entry)
        self.four_kings.assign_king(entry)   # overwrites same slot if re-assigned
        return entry

    @property
    def mente_total(self) -> float:
        return sum(e.contribution for e in self.slot_entries)

    @property
    def mente_achieved(self) -> bool:
        return self.mente_total >= MENTE_THRESHOLD

    @property
    def era(self) -> str:
        return era_for_total(self.mente_total)

    def missing_slots(self) -> list[str]:
        return self.four_kings.missing_slots()

    def to_dict(self) -> dict:
        return {
            "run_id":          self.run_id,
            "mente_total":     round(self.mente_total, 6),
            "mente_threshold": round(MENTE_THRESHOLD, 6),
            "mente_achieved":  self.mente_achieved,
            "era":             self.era,
            "four_kings":      self.four_kings.to_dict(),
            "missing_slots":   self.missing_slots(),
            "slot_entries":    [e.to_dict() for e in self.slot_entries],
        }


# ── MenteEngine ───────────────────────────────────────────────────────────────

@dataclass
class MenteEngine:
    session_id:   str
    runs:         list[MenteRun]      = field(default_factory=list)
    current_run:  Optional[MenteRun]  = None
    era:          str                 = "baroque"
    tick:         int                 = 0
    engine_log:   list[str]           = field(default_factory=list)

    def start_run(self, run_id: str = "") -> MenteRun:
        if not run_id:
            run_id = hashlib.sha256(
                f"{self.session_id}:{len(self.runs)}:{self.tick}".encode()
            ).hexdigest()[:8]
        run = MenteRun(run_id=run_id)
        self.current_run = run
        self.engine_log.append(f"[run] started id={run_id} @tick{self.tick}")
        return run

    def record_slot(
        self, player_id: str, ppc_role: str, q_value: float
    ) -> MenteSlotEntry:
        if self.current_run is None:
            raise ValueError("No active run — call start_run() first")
        entry = self.current_run.add_slot(player_id, ppc_role, q_value)
        self.engine_log.append(
            f"[slot] {player_id}/{ppc_role} q={q_value:.3f} → "
            f"{entry.slot.value} contrib={entry.contribution:.4f}"
        )
        return entry

    def finalize_run(self) -> MenteRun:
        if self.current_run is None:
            raise ValueError("No active run to finalize")
        run = self.current_run
        self.runs.append(run)
        self.era = run.era
        self.current_run = None
        self.engine_log.append(
            f"[finalize] run {run.run_id}: total={run.mente_total:.4f} "
            f"achieved={run.mente_achieved} era={run.era} "
            f"4kings={run.four_kings.is_four_kings()}"
        )
        return run

    @property
    def cumulative_mente(self) -> float:
        return sum(r.mente_total for r in self.runs)

    def get_engine_summary(self) -> dict:
        total_runs = len(self.runs)
        achieved   = sum(1 for r in self.runs if r.mente_achieved)
        four_kings = sum(1 for r in self.runs if r.four_kings.is_four_kings())
        return {
            "session_id":        self.session_id,
            "total_runs":        total_runs,
            "achieved_runs":     achieved,
            "four_kings_runs":   four_kings,
            "cumulative_mente":  round(self.cumulative_mente, 6),
            "current_era":       self.era,
            "phi":               round(PHI, 6),
            "mente_const":       round(MENTE_CONST, 6),
            "mente_threshold":   round(MENTE_THRESHOLD, 6),
            "era_order":         _ERA_ORDER,
        }

    def to_dict(self) -> dict:
        active = self.current_run.to_dict() if self.current_run else None
        return {
            "spec_rev":      SPEC_REV,
            "rev":           CURRENT_REV,
            "session_id":    self.session_id,
            "tick":          self.tick,
            "engine_summary": self.get_engine_summary(),
            "runs":          [r.to_dict() for r in self.runs],
            "current_run":   active,
            "engine_log":    self.engine_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_mente_session(session_id: str = "mente-default") -> MenteEngine:
    engine = MenteEngine(session_id=session_id)

    # Run 1: one player per slot → four_kings_complete, mente_achieved (total = MENTE_CONST)
    r1 = engine.start_run("run-001")
    _ = r1
    engine.record_slot("Player_L",          "L",            0.820)   # S4 (q ≥ 0.75)
    engine.record_slot("Player_HoneyBunny", "HONEY_BUNNY",  0.600)   # S3 (0.50 ≤ q < 0.75)
    engine.record_slot("Player_Activist",   "ACTIVIST",     0.350)   # S2 (0.25 ≤ q < 0.50)
    engine.record_slot("Player_SuperMetal", "SUPER_METAL",  0.100)   # S1 (q < 0.25)
    engine.tick = 1
    engine.finalize_run()

    # Run 2: partial — only S3 + S4 → not achieved, missing S1+S2
    r2 = engine.start_run("run-002")
    _ = r2
    engine.record_slot("Player_Kiral",      "KIRAL",        0.820)   # S4
    engine.record_slot("Player_SuperMetal", "SUPER_METAL",  0.650)   # S3
    engine.tick = 2
    engine.finalize_run()

    engine.engine_log.append(
        f"[init] mente engine ready — {len(engine.runs)} runs, "
        f"cumulative={engine.cumulative_mente:.4f}, era={engine.era}"
    )
    return engine
