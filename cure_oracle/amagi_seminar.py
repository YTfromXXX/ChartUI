"""cure_oracle/amagi_seminar.py — Amagi Seminar Phase Engine + Investigation Progress.

cure-{era}-r22 — B地点第二十五画面 (Phase AD)

IBM 天城エグゼクティブ・セミナー → PPC phase mapping:
  企業変革セミナー (1) → ACTION_PHASE（戦略立案フェイズ）
  業種別セミナー   (2) → MEETING_PHASE（陣営交渉フェイズ）
  個別セミナー     (3) → UPDATE_CLIENT_ROLE_STATE（役職再割当フェイズ）

「斬新な発想は自然豊かな環境から」
  → InvestigationProgress: high_ground_bonus += 0.820 per tick
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 22
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

INVESTIGATION_BONUS: float = 0.820    # 天城高地ボーナス per tick
MAX_EVIDENCE_CARDS: int = 21          # 盤面グリッド辺長 (21×21)
SEMINAR_COUNT: int = 3                # 企業変革/業種別/個別
CONFIRMED_THRESHOLD: float = 2.0     # progress_total to reach CONFIRMED

PHI: float = (1 + 5 ** 0.5) / 2
MENTE_CONST: float = PHI * (2 ** 0.5)   # ≈ 2.2882

# ── enums ─────────────────────────────────────────────────────────────────────

class SeminarPhase(str, Enum):
    ACTION_PHASE             = "ACTION_PHASE"              # 企業変革 (1)
    MEETING_PHASE            = "MEETING_PHASE"             # 業種別 (2)
    UPDATE_CLIENT_ROLE_STATE = "UPDATE_CLIENT_ROLE_STATE"  # 個別 (3)
    COMPLETED                = "COMPLETED"


class EvidenceType(str, Enum):
    SURVEILLANCE_PHOTO = "SURVEILLANCE_PHOTO"
    WIRE_TAP           = "WIRE_TAP"
    IDENTITY_MATCH     = "IDENTITY_MATCH"
    FINANCIAL_RECORD   = "FINANCIAL_RECORD"
    WITNESS_STATEMENT  = "WITNESS_STATEMENT"


class InvestigationVerdict(str, Enum):
    INSUFFICIENT = "INSUFFICIENT"    # progress_total < 1.0
    PROBABLE     = "PROBABLE"        # 1.0 ≤ progress_total < CONFIRMED_THRESHOLD
    CONFIRMED    = "CONFIRMED"       # progress_total ≥ CONFIRMED_THRESHOLD


# ── evidence card weights ─────────────────────────────────────────────────────

_EVIDENCE_WEIGHT: dict[EvidenceType, float] = {
    EvidenceType.SURVEILLANCE_PHOTO: 0.30,
    EvidenceType.WIRE_TAP:           0.40,
    EvidenceType.IDENTITY_MATCH:     0.50,
    EvidenceType.FINANCIAL_RECORD:   0.35,
    EvidenceType.WITNESS_STATEMENT:  0.25,
}

# ── seminar phase → seminar number ────────────────────────────────────────────

_PHASE_NUM: dict[SeminarPhase, int] = {
    SeminarPhase.ACTION_PHASE:             1,
    SeminarPhase.MEETING_PHASE:            2,
    SeminarPhase.UPDATE_CLIENT_ROLE_STATE: 3,
    SeminarPhase.COMPLETED:               0,
}

_PHASE_ORDER: list[SeminarPhase] = [
    SeminarPhase.ACTION_PHASE,
    SeminarPhase.MEETING_PHASE,
    SeminarPhase.UPDATE_CLIENT_ROLE_STATE,
    SeminarPhase.COMPLETED,
]

# ── EvidenceCard ──────────────────────────────────────────────────────────────

@dataclass
class EvidenceCard:
    card_id:        str
    collector_id:   str        # player who collected (should be HONEY_BUNNY role)
    collector_role: str
    evidence_type:  EvidenceType
    subject_player: str        # player under investigation
    weight:         float
    tick_collected: int

    def is_valid(self) -> bool:
        return self.collector_role.upper() == "HONEY_BUNNY"

    def to_dict(self) -> dict:
        return {
            "card_id":        self.card_id,
            "collector_id":   self.collector_id,
            "collector_role": self.collector_role,
            "evidence_type":  self.evidence_type.value,
            "subject_player": self.subject_player,
            "weight":         round(self.weight, 4),
            "tick_collected": self.tick_collected,
            "is_valid":       self.is_valid(),
        }


# ── InvestigationProgress ─────────────────────────────────────────────────────

@dataclass
class InvestigationProgress:
    target_player:     str
    evidence_cards:    list[EvidenceCard] = field(default_factory=list)
    high_ground_ticks: int                = 0

    @property
    def evidence_total(self) -> float:
        return sum(c.weight for c in self.evidence_cards if c.is_valid())

    @property
    def high_ground_bonus_total(self) -> float:
        return self.high_ground_ticks * INVESTIGATION_BONUS

    @property
    def progress_total(self) -> float:
        return self.evidence_total + self.high_ground_bonus_total

    def add_evidence(self, card: EvidenceCard) -> None:
        if len(self.evidence_cards) >= MAX_EVIDENCE_CARDS:
            raise ValueError(f"MAX_EVIDENCE_CARDS ({MAX_EVIDENCE_CARDS}) reached")
        self.evidence_cards.append(card)

    def apply_high_ground_bonus(self, ticks: int = 1) -> float:
        self.high_ground_ticks += ticks
        return self.high_ground_bonus_total

    def get_verdict(self) -> InvestigationVerdict:
        t = self.progress_total
        if t >= CONFIRMED_THRESHOLD:
            return InvestigationVerdict.CONFIRMED
        if t >= 1.0:
            return InvestigationVerdict.PROBABLE
        return InvestigationVerdict.INSUFFICIENT

    def to_dict(self) -> dict:
        return {
            "target_player":        self.target_player,
            "evidence_count":       len(self.evidence_cards),
            "valid_evidence_count": sum(1 for c in self.evidence_cards if c.is_valid()),
            "evidence_total":       round(self.evidence_total, 4),
            "high_ground_ticks":    self.high_ground_ticks,
            "high_ground_bonus":    round(self.high_ground_bonus_total, 4),
            "progress_total":       round(self.progress_total, 4),
            "confirmed_threshold":  CONFIRMED_THRESHOLD,
            "verdict":              self.get_verdict().value,
            "evidence_cards":       [c.to_dict() for c in self.evidence_cards],
        }


def build_evidence_card(
    collector_id: str,
    collector_role: str,
    evidence_type: EvidenceType,
    subject_player: str,
    tick: int = 0,
    card_id: str = "",
) -> EvidenceCard:
    if not card_id:
        card_id = hashlib.sha256(
            f"{collector_id}:{evidence_type.value}:{subject_player}:{tick}".encode()
        ).hexdigest()[:8]
    return EvidenceCard(
        card_id=card_id,
        collector_id=collector_id,
        collector_role=collector_role,
        evidence_type=evidence_type,
        subject_player=subject_player,
        weight=_EVIDENCE_WEIGHT[evidence_type],
        tick_collected=tick,
    )


# ── SeminarPhaseRecord ────────────────────────────────────────────────────────

@dataclass
class SeminarPhaseRecord:
    phase:           SeminarPhase
    seminar_num:     int
    participants:    list[str] = field(default_factory=list)
    outcome_summary: str       = ""
    tick_start:      int       = 0
    tick_end:        int       = 0

    def to_dict(self) -> dict:
        return {
            "phase":           self.phase.value,
            "seminar_num":     self.seminar_num,
            "participants":    self.participants,
            "outcome_summary": self.outcome_summary,
            "tick_start":      self.tick_start,
            "tick_end":        self.tick_end,
            "duration_ticks":  self.tick_end - self.tick_start,
        }


# ── RoleStateUpdate ───────────────────────────────────────────────────────────

@dataclass
class RoleStateUpdate:
    player_id: str
    old_role:  str
    new_role:  str
    tick:      int
    seminar_phase: SeminarPhase = SeminarPhase.UPDATE_CLIENT_ROLE_STATE

    def to_dict(self) -> dict:
        return {
            "player_id":     self.player_id,
            "old_role":      self.old_role,
            "new_role":      self.new_role,
            "tick":          self.tick,
            "seminar_phase": self.seminar_phase.value,
        }


# ── AmagiSeminarSession ───────────────────────────────────────────────────────

@dataclass
class AmagiSeminarSession:
    session_id:     str
    current_phase:  SeminarPhase                       = SeminarPhase.ACTION_PHASE
    phase_records:  list[SeminarPhaseRecord]           = field(default_factory=list)
    investigations: dict[str, InvestigationProgress]  = field(default_factory=dict)
    role_updates:   list[RoleStateUpdate]              = field(default_factory=list)
    tick:           int                                = 0
    seminar_log:    list[str]                          = field(default_factory=list)
    _next_card:     int                                = field(default=1, repr=False)

    def advance_phase(self) -> SeminarPhase:
        idx = _PHASE_ORDER.index(self.current_phase)
        if self.current_phase != SeminarPhase.COMPLETED:
            rec = SeminarPhaseRecord(
                phase=self.current_phase,
                seminar_num=_PHASE_NUM[self.current_phase],
                tick_start=self.tick - 2,
                tick_end=self.tick,
            )
            self.phase_records.append(rec)
            self.current_phase = _PHASE_ORDER[idx + 1]
            self.seminar_log.append(
                f"[phase] → {self.current_phase.value} @tick{self.tick}"
            )
        return self.current_phase

    def start_investigation(self, target_player: str) -> InvestigationProgress:
        if target_player not in self.investigations:
            prog = InvestigationProgress(target_player=target_player)
            self.investigations[target_player] = prog
            self.seminar_log.append(
                f"[invest] started on {target_player} @tick{self.tick}"
            )
        return self.investigations[target_player]

    def collect_evidence(
        self,
        collector_id: str,
        collector_role: str,
        evidence_type: EvidenceType,
        target_player: str,
    ) -> EvidenceCard:
        prog = self.investigations.get(target_player)
        if prog is None:
            prog = self.start_investigation(target_player)
        card = build_evidence_card(
            collector_id=collector_id,
            collector_role=collector_role,
            evidence_type=evidence_type,
            subject_player=target_player,
            tick=self.tick,
        )
        prog.add_evidence(card)
        self.seminar_log.append(
            f"[evidence] {collector_id}/{collector_role} → "
            f"{evidence_type.value} on {target_player} w={card.weight}"
        )
        return card

    def apply_high_ground(self, target_player: str, ticks: int = 1) -> float:
        prog = self.investigations.get(target_player)
        if prog is None:
            prog = self.start_investigation(target_player)
        bonus = prog.apply_high_ground_bonus(ticks)
        self.seminar_log.append(
            f"[highground] +{ticks}tick → {target_player} bonus={bonus:.3f}"
        )
        return bonus

    def update_role_state(
        self, player_id: str, old_role: str, new_role: str
    ) -> RoleStateUpdate:
        upd = RoleStateUpdate(
            player_id=player_id,
            old_role=old_role,
            new_role=new_role,
            tick=self.tick,
        )
        self.role_updates.append(upd)
        self.seminar_log.append(
            f"[role] {player_id}: {old_role} → {new_role} @tick{self.tick}"
        )
        return upd

    def get_seminar_summary(self) -> dict:
        total_evidence = sum(
            len(p.evidence_cards) for p in self.investigations.values()
        )
        confirmed = sum(
            1 for p in self.investigations.values()
            if p.get_verdict() == InvestigationVerdict.CONFIRMED
        )
        return {
            "current_phase":     self.current_phase.value,
            "phases_completed":  len(self.phase_records),
            "seminar_count":     SEMINAR_COUNT,
            "investigation_count": len(self.investigations),
            "total_evidence_cards": total_evidence,
            "confirmed_verdicts":confirmed,
            "role_updates":      len(self.role_updates),
            "investigation_bonus": INVESTIGATION_BONUS,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":       SPEC_REV,
            "rev":            CURRENT_REV,
            "session_id":     self.session_id,
            "tick":           self.tick,
            "seminar_summary": self.get_seminar_summary(),
            "phase_records":  [r.to_dict() for r in self.phase_records],
            "investigations": {
                pid: p.to_dict() for pid, p in self.investigations.items()
            },
            "role_updates":   [u.to_dict() for u in self.role_updates],
            "seminar_log":    self.seminar_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_seminar_session(session_id: str = "seminar-default") -> AmagiSeminarSession:
    s = AmagiSeminarSession(session_id=session_id)

    # ── ACTION_PHASE: 戦略立案 ──────────────────────────────────────────────
    s.tick = 1
    s.start_investigation("Player_Kiral")
    s.collect_evidence("Player_HoneyBunny", "HONEY_BUNNY",
                       EvidenceType.SURVEILLANCE_PHOTO, "Player_Kiral")
    s.collect_evidence("Player_HoneyBunny", "HONEY_BUNNY",
                       EvidenceType.WIRE_TAP,           "Player_Kiral")
    # High-ground bonus: 天城フィールド効果
    s.tick = 2
    s.apply_high_ground("Player_Kiral", ticks=2)   # +2 × 0.820 = 1.640

    s.tick = 3
    s.advance_phase()   # ACTION → MEETING

    # ── MEETING_PHASE: 陣営交渉 ────────────────────────────────────────────
    s.collect_evidence("Player_HoneyBunny", "HONEY_BUNNY",
                       EvidenceType.IDENTITY_MATCH,  "Player_Kiral")
    s.tick = 5
    s.advance_phase()   # MEETING → UPDATE_CLIENT_ROLE_STATE

    # ── UPDATE_CLIENT_ROLE_STATE: 役職再割当 ──────────────────────────────
    s.tick = 6
    s.update_role_state("Player_HoneyBunny", "HONEY_BUNNY", "INVESTIGATOR_LEAD")
    s.update_role_state("Player_Activist",   "ACTIVIST",    "FIELD_AGENT")
    s.advance_phase()   # → COMPLETED

    s.seminar_log.append(
        f"[init] seminar complete — verdict on Player_Kiral: "
        f"{s.investigations['Player_Kiral'].get_verdict().value}, "
        f"role updates: {len(s.role_updates)}"
    )
    return s
