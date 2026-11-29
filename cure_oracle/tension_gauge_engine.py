"""cure_oracle/tension_gauge_engine.py — Tension Gauge Engine.

cure-{era}-r30 — B地点第三十三画面 (Phase AL)
5v5 ベビーフェイス vs ナイトサファリ タグオブウォーゲージ.
天城フィールド効果(AMAGI_PUSH_BONUS=0.820)によるプッシュ量加算.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 30
SPEC_REV: str = "cure-{era}-r30"

GAUGE_MAX: float = 100.0
GAUGE_NEUTRAL: float = 50.0
PUSH_INCREMENT: float = 5.0
AMAGI_PUSH_BONUS: float = 0.820        # 天城標高820m フィールド効果
DECISIVE_THRESHOLD: float = 75.0       # gauge ≥ 75 → BABYFACE決定、≤ 25 → NIGHTSAFARI決定
TILTED_THRESHOLD: float = 60.0         # gauge > 60 or < 40 → TILTED


# ── enums ─────────────────────────────────────────────────────────────────────

class Faction(str, Enum):
    BABYFACE = "BABYFACE"
    NIGHTSAFARI = "NIGHTSAFARI"


class GaugeEventType(str, Enum):
    EVIDENCE_FOUND = "EVIDENCE_FOUND"
    CONVERSION = "CONVERSION"
    INTERCEPTION = "INTERCEPTION"
    TRIAL_GUILTY = "TRIAL_GUILTY"
    TASK_COMPLETE = "TASK_COMPLETE"
    DISRUPTION_BLOCKED = "DISRUPTION_BLOCKED"
    EMERGENCY_MEETING = "EMERGENCY_MEETING"


class TensionLevel(str, Enum):
    NEUTRAL = "NEUTRAL"      # 40 ≤ gauge ≤ 60
    TILTED = "TILTED"        # 25 < gauge < 40 or 60 < gauge < 75
    DECISIVE = "DECISIVE"    # gauge ≥ 75 or gauge ≤ 25


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class GaugeEvent:
    event_id: str
    tick: int
    faction: Faction
    event_type: GaugeEventType
    push_amount: float
    gauge_before: float
    gauge_after: float
    amagi_bonus_applied: bool

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "tick": self.tick,
            "faction": self.faction.value,
            "event_type": self.event_type.value,
            "push_amount": round(self.push_amount, 6),
            "gauge_before": round(self.gauge_before, 6),
            "gauge_after": round(self.gauge_after, 6),
            "amagi_bonus_applied": self.amagi_bonus_applied,
        }


# ── session ───────────────────────────────────────────────────────────────────

class TensionGaugeSession:
    """5v5 TensionGauge session — ベビーフェイス vs ナイトサファリ."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.gauge: float = GAUGE_NEUTRAL
        self.events: list[GaugeEvent] = []
        self._log: list[str] = []

    def apply_event(
        self,
        faction: Faction,
        event_type: GaugeEventType,
        push_amount: float = PUSH_INCREMENT,
        amagi_bonus: bool = False,
    ) -> GaugeEvent:
        """Apply a gauge push event. BABYFACE pushes gauge up; NIGHTSAFARI pushes down."""
        effective_push = push_amount + (AMAGI_PUSH_BONUS if amagi_bonus else 0.0)
        gauge_before = self.gauge

        if faction == Faction.BABYFACE:
            self.gauge = min(GAUGE_MAX, self.gauge + effective_push)
        else:
            self.gauge = max(0.0, self.gauge - effective_push)

        ev = GaugeEvent(
            event_id=str(uuid.uuid4()),
            tick=self.tick,
            faction=faction,
            event_type=event_type,
            push_amount=effective_push,
            gauge_before=gauge_before,
            gauge_after=self.gauge,
            amagi_bonus_applied=amagi_bonus,
        )
        self.events.append(ev)
        self._log.append(
            f"[tick={self.tick}] {faction.value} {event_type.value} "
            f"push={effective_push:.3f} gauge={gauge_before:.3f}→{self.gauge:.3f}"
            + (" [AMAGI]" if amagi_bonus else "")
        )
        self.tick += 1
        return ev

    def get_tension_level(self) -> TensionLevel:
        if self.gauge >= DECISIVE_THRESHOLD or self.gauge <= (GAUGE_MAX - DECISIVE_THRESHOLD):
            return TensionLevel.DECISIVE
        if self.gauge > TILTED_THRESHOLD or self.gauge < (GAUGE_MAX - TILTED_THRESHOLD):
            return TensionLevel.TILTED
        return TensionLevel.NEUTRAL

    def get_winner(self) -> Optional[Faction]:
        if self.gauge >= DECISIVE_THRESHOLD:
            return Faction.BABYFACE
        if self.gauge <= (GAUGE_MAX - DECISIVE_THRESHOLD):
            return Faction.NIGHTSAFARI
        return None

    def get_session_summary(self) -> dict:
        babyface_events = [e for e in self.events if e.faction == Faction.BABYFACE]
        nightsafari_events = [e for e in self.events if e.faction == Faction.NIGHTSAFARI]
        amagi_events = [e for e in self.events if e.amagi_bonus_applied]
        winner = self.get_winner()
        return {
            "total_events": len(self.events),
            "babyface_events": len(babyface_events),
            "nightsafari_events": len(nightsafari_events),
            "amagi_events": len(amagi_events),
            "final_gauge": round(self.gauge, 6),
            "tension_level": self.get_tension_level().value,
            "winner": winner.value if winner else None,
            "amagi_push_bonus": AMAGI_PUSH_BONUS,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "gauge": round(self.gauge, 6),
            "tension_level": self.get_tension_level().value,
            "winner": self.get_winner().value if self.get_winner() else None,
            "session_summary": self.get_session_summary(),
            "events": [e.to_dict() for e in self.events],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_tension_gauge_session(session_id: str = "tension-default") -> TensionGaugeSession:
    """
    Default 5v5 TensionGauge session.

    tick=0: BABYFACE  TASK_COMPLETE     push=5.0           → gauge=55.000
    tick=1: BABYFACE  EVIDENCE_FOUND    push=5.0+0.820[A]  → gauge=60.820
    tick=2: NIGHTSAFARI CONVERSION      push=5.0           → gauge=55.820
    tick=3: BABYFACE  INTERCEPTION      push=5.0           → gauge=60.820
    tick=4: NIGHTSAFARI TRIAL_GUILTY    push=5.0           → gauge=55.820
    tick=5: BABYFACE  EVIDENCE_FOUND    push=5.0+0.820[A]  → gauge=61.640
    Final gauge≈61.640, TensionLevel=TILTED, winner=None
    """
    s = TensionGaugeSession(session_id=session_id)

    # tick=0: ハニーバニー タスク完了
    s.apply_event(Faction.BABYFACE, GaugeEventType.TASK_COMPLETE, push_amount=5.0, amagi_bonus=False)
    # tick=1: 天城フィールド効果付き証拠発見
    s.apply_event(Faction.BABYFACE, GaugeEventType.EVIDENCE_FOUND, push_amount=5.0, amagi_bonus=True)
    # tick=2: 複製キラール 信者転向
    s.apply_event(Faction.NIGHTSAFARI, GaugeEventType.CONVERSION, push_amount=5.0, amagi_bonus=False)
    # tick=3: N SPK傍受成功
    s.apply_event(Faction.BABYFACE, GaugeEventType.INTERCEPTION, push_amount=5.0, amagi_bonus=False)
    # tick=4: キラール 裁き GUILTY
    s.apply_event(Faction.NIGHTSAFARI, GaugeEventType.TRIAL_GUILTY, push_amount=5.0, amagi_bonus=False)
    # tick=5: 天城フィールド効果付き証拠発見（2件目）
    s.apply_event(Faction.BABYFACE, GaugeEventType.EVIDENCE_FOUND, push_amount=5.0, amagi_bonus=True)

    return s
