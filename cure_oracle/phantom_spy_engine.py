"""cure_oracle/phantom_spy_engine.py — Phantom Spy / General Engine.

cure-{era}-r39 — B地点第四十二画面 (Phase AU)
怪盗スパイ or 将軍: キラールのサポート役 × 身分証強奪 × 情報攪乱 × 戦略指揮.

怪盗スパイ: 接近(range=2)→身分証強奪→キラールへ引き渡し, 情報攪乱(range=3).
将軍: 戦略指揮(range=4)→キラール判決サポート, 包囲/側面/陽動/協調コマンド.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 39
SPEC_REV: str = "cure-{era}-r39"

PHANTOM_APPROACH_RANGE: int = 2         # 怪盗スパイ接近射程（スーパーニンジャより広域）
GENERAL_COMMAND_RANGE: int = 4          # 将軍指揮射程
DISRUPTION_RANGE: int = 3               # 情報攪乱範囲
INTEL_STEAL_SUCCESS_RATE: float = 0.75  # 身分証強奪成功率
KIRAL_SUPPORT_BONUS: float = 0.410      # キラールサポートボーナス (PHI-based)
AMAGI_SEED: int = 1968                  # 乱数シード（天城設立年）
VERDICT_ASSIST_MULTIPLIER: float = 1.5  # 判決執行サポート倍率


# ── enums ─────────────────────────────────────────────────────────────────────

class PhantomRole(str, Enum):
    PHANTOM_SPY = "PHANTOM_SPY"   # 怪盗スパイ
    GENERAL = "GENERAL"           # 将軍
    DUAL = "DUAL"                 # 両役職兼任


class PhantomAction(str, Enum):
    APPROACH = "APPROACH"                     # 接近
    ID_STEAL = "ID_STEAL"                     # 身分証強奪
    INTEL_DISRUPTION = "INTEL_DISRUPTION"     # 情報攪乱
    STRATEGY_COMMAND = "STRATEGY_COMMAND"     # 戦略指揮
    KIRAL_HANDOFF = "KIRAL_HANDOFF"           # キラールへ引き渡し
    VERDICT_ASSIST = "VERDICT_ASSIST"         # 判決執行サポート


class PhantomOutcome(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"
    EVADED = "EVADED"


class StrategyType(str, Enum):
    ENCIRCLE = "ENCIRCLE"       # 包囲
    FLANK = "FLANK"             # 側面攻撃
    DECOY = "DECOY"             # 陽動
    COORDINATE = "COORDINATE"   # 協調作戦


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PhantomRecord:
    record_id: str
    phantom_id: str
    phantom_role: PhantomRole
    action: PhantomAction
    target_id: str
    outcome: PhantomOutcome
    detail: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "phantom_id": self.phantom_id,
            "phantom_role": self.phantom_role.value,
            "action": self.action.value,
            "target_id": self.target_id,
            "outcome": self.outcome.value,
            "detail": self.detail,
            "tick": self.tick,
        }


@dataclass
class IntelDisruptionRecord:
    disruption_id: str
    phantom_id: str
    target_area: str
    disruption_range: int
    affected_players: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "disruption_id": self.disruption_id,
            "phantom_id": self.phantom_id,
            "target_area": self.target_area,
            "disruption_range": self.disruption_range,
            "affected_players": self.affected_players,
            "tick": self.tick,
        }


@dataclass
class StrategyCommandRecord:
    command_id: str
    phantom_id: str
    strategy_type: StrategyType
    kiral_id: str
    support_bonus: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "command_id": self.command_id,
            "phantom_id": self.phantom_id,
            "strategy_type": self.strategy_type.value,
            "kiral_id": self.kiral_id,
            "support_bonus": self.support_bonus,
            "tick": self.tick,
        }


@dataclass
class VerdictAssistRecord:
    assist_id: str
    phantom_id: str
    kiral_id: str
    verdict_target_id: str
    multiplier: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "assist_id": self.assist_id,
            "phantom_id": self.phantom_id,
            "kiral_id": self.kiral_id,
            "verdict_target_id": self.verdict_target_id,
            "multiplier": self.multiplier,
            "tick": self.tick,
        }


@dataclass
class IdHandoffRecord:
    handoff_id: str
    phantom_id: str
    kiral_id: str
    identity_card_id: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "handoff_id": self.handoff_id,
            "phantom_id": self.phantom_id,
            "kiral_id": self.kiral_id,
            "identity_card_id": self.identity_card_id,
            "tick": self.tick,
        }


@dataclass
class PhantomResult:
    result_id: str
    kiral_support_total: float
    disruption_total: int
    id_handoffs: int
    verdict_assists: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "kiral_support_total": self.kiral_support_total,
            "disruption_total": self.disruption_total,
            "id_handoffs": self.id_handoffs,
            "verdict_assists": self.verdict_assists,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class PhantomSpySession:
    """怪盗スパイ/将軍: キラールサポートセッション."""

    def __init__(self, session_id: str, phantom_role: PhantomRole = PhantomRole.DUAL) -> None:
        self.session_id = session_id
        self.phantom_role = phantom_role
        self.tick: int = 0
        self.action_records: list[PhantomRecord] = []
        self.disruption_records: list[IntelDisruptionRecord] = []
        self.strategy_records: list[StrategyCommandRecord] = []
        self.verdict_assists: list[VerdictAssistRecord] = []
        self.id_handoffs: list[IdHandoffRecord] = []
        self.id_steals: list[dict] = []
        self.results: list[PhantomResult] = []
        self._log: list[str] = []

    def _record(
        self,
        phantom_id: str,
        action: PhantomAction,
        target_id: str,
        outcome: PhantomOutcome,
        detail: str,
    ) -> PhantomRecord:
        rec = PhantomRecord(
            record_id=str(uuid.uuid4()),
            phantom_id=phantom_id,
            phantom_role=self.phantom_role,
            action=action,
            target_id=target_id,
            outcome=outcome,
            detail=detail,
            tick=self.tick,
        )
        self.action_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] {action.value} {phantom_id}→{target_id} outcome={outcome.value}"
        )
        self.tick += 1
        return rec

    def phantom_approach(
        self,
        phantom_id: str,
        target_id: str,
        succeeded: bool,
    ) -> PhantomRecord:
        """怪盗スパイ: 接近 (range=PHANTOM_APPROACH_RANGE)."""
        outcome = PhantomOutcome.SUCCESS if succeeded else PhantomOutcome.EVADED
        return self._record(
            phantom_id, PhantomAction.APPROACH, target_id, outcome,
            f"接近 range={PHANTOM_APPROACH_RANGE}マス",
        )

    def steal_identity(
        self,
        phantom_id: str,
        victim_id: str,
        identity_card_id: str,
    ) -> PhantomRecord:
        """怪盗スパイ: 身分証強奪."""
        self.id_steals.append({
            "phantom_id": phantom_id,
            "victim_id": victim_id,
            "identity_card_id": identity_card_id,
            "tick": self.tick,
        })
        return self._record(
            phantom_id, PhantomAction.ID_STEAL, victim_id,
            PhantomOutcome.SUCCESS,
            f"身分証強奪: {identity_card_id}",
        )

    def handoff_to_kiral(
        self,
        phantom_id: str,
        kiral_id: str,
        identity_card_id: str,
    ) -> IdHandoffRecord:
        """キラールへ身分証を引き渡す."""
        handoff = IdHandoffRecord(
            handoff_id=str(uuid.uuid4()),
            phantom_id=phantom_id,
            kiral_id=kiral_id,
            identity_card_id=identity_card_id,
            tick=self.tick,
        )
        self.id_handoffs.append(handoff)
        self._record(
            phantom_id, PhantomAction.KIRAL_HANDOFF, kiral_id,
            PhantomOutcome.SUCCESS,
            f"身分証引き渡し: {identity_card_id} → {kiral_id}",
        )
        return handoff

    def intel_disruption(
        self,
        phantom_id: str,
        target_area: str,
        affected_count: int,
    ) -> IntelDisruptionRecord:
        """情報攪乱 (disruption_range=DISRUPTION_RANGE)."""
        rec = IntelDisruptionRecord(
            disruption_id=str(uuid.uuid4()),
            phantom_id=phantom_id,
            target_area=target_area,
            disruption_range=DISRUPTION_RANGE,
            affected_players=affected_count,
            tick=self.tick,
        )
        self.disruption_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] INTEL_DISRUPTION {phantom_id} area={target_area} "
            f"range={DISRUPTION_RANGE} affected={affected_count}"
        )
        self.tick += 1
        return rec

    def strategy_command(
        self,
        phantom_id: str,
        kiral_id: str,
        strategy_type: StrategyType,
    ) -> StrategyCommandRecord:
        """将軍: 戦略指揮コマンド."""
        rec = StrategyCommandRecord(
            command_id=str(uuid.uuid4()),
            phantom_id=phantom_id,
            strategy_type=strategy_type,
            kiral_id=kiral_id,
            support_bonus=KIRAL_SUPPORT_BONUS,
            tick=self.tick,
        )
        self.strategy_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] STRATEGY {phantom_id}→{kiral_id} "
            f"type={strategy_type.value} bonus={KIRAL_SUPPORT_BONUS}"
        )
        self.tick += 1
        return rec

    def verdict_assist(
        self,
        phantom_id: str,
        kiral_id: str,
        verdict_target_id: str,
    ) -> VerdictAssistRecord:
        """判決執行サポート."""
        rec = VerdictAssistRecord(
            assist_id=str(uuid.uuid4()),
            phantom_id=phantom_id,
            kiral_id=kiral_id,
            verdict_target_id=verdict_target_id,
            multiplier=VERDICT_ASSIST_MULTIPLIER,
            tick=self.tick,
        )
        self.verdict_assists.append(rec)
        self._log.append(
            f"[tick={self.tick}] VERDICT_ASSIST {phantom_id}→{kiral_id} "
            f"target={verdict_target_id} multiplier={VERDICT_ASSIST_MULTIPLIER}"
        )
        self.tick += 1
        return rec

    def compute_phantom_result(self) -> PhantomResult:
        """キラールサポート総量・情報攪乱・身分証引き渡し集計."""
        kiral_support_total = (
            len(self.strategy_records) * KIRAL_SUPPORT_BONUS
            + len(self.id_handoffs) * 0.1
        )
        disruption_total = sum(r.affected_players for r in self.disruption_records)
        res = PhantomResult(
            result_id=str(uuid.uuid4()),
            kiral_support_total=round(kiral_support_total, 4),
            disruption_total=disruption_total,
            id_handoffs=len(self.id_handoffs),
            verdict_assists=len(self.verdict_assists),
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT support={kiral_support_total:.4f} "
            f"disruption={disruption_total} handoffs={len(self.id_handoffs)} "
            f"verdict_assists={len(self.verdict_assists)}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        return {
            "total_actions": len(self.action_records),
            "phantom_role": self.phantom_role.value,
            "approaches": len([r for r in self.action_records if r.action == PhantomAction.APPROACH]),
            "id_steals": len(self.id_steals),
            "id_handoffs": len(self.id_handoffs),
            "intel_disruptions": len(self.disruption_records),
            "strategy_commands": len(self.strategy_records),
            "verdict_assists": len(self.verdict_assists),
            "results_computed": len(self.results),
            "phantom_approach_range": PHANTOM_APPROACH_RANGE,
            "general_command_range": GENERAL_COMMAND_RANGE,
            "disruption_range": DISRUPTION_RANGE,
            "kiral_support_bonus": KIRAL_SUPPORT_BONUS,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "phantom_role": self.phantom_role.value,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "action_records": [r.to_dict() for r in self.action_records],
            "disruption_records": [r.to_dict() for r in self.disruption_records],
            "strategy_records": [r.to_dict() for r in self.strategy_records],
            "verdict_assists": [r.to_dict() for r in self.verdict_assists],
            "id_handoffs": [r.to_dict() for r in self.id_handoffs],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_phantom_spy_session(
    session_id: str = "phantom-spy-default",
) -> PhantomSpySession:
    """
    Default 怪盗スパイ/将軍セッション.

    tick=0: 怪盗スパイ が Activist に接近 → SUCCESS
    tick=1: Activist の身分証を強奪 (ID-ACTIVIST-001)
    tick=2: キラールへ身分証を引き渡し
    tick=3: 情報攪乱 → ZONE_B (affected=3プレイヤー)
    tick=4: 将軍コマンド → キラール / COORDINATE作戦
    tick=5: 判決執行サポート → キラール × HoneyBunny
    tick=6: 結果計算
    Summary: approaches=1, id_steals=1, handoffs=1, disruptions=1,
             strategy_commands=1, verdict_assists=1
    """
    s = PhantomSpySession(session_id=session_id, phantom_role=PhantomRole.DUAL)

    # tick=0: 接近
    s.phantom_approach("Player_PhantomSpy", "Player_Activist", succeeded=True)

    # tick=1: 身分証強奪
    s.steal_identity("Player_PhantomSpy", "Player_Activist", "ID-ACTIVIST-001")

    # tick=2: キラールへ引き渡し (tick進行はhandoff_to_kiralの内部_recordで行われる)
    s.handoff_to_kiral("Player_PhantomSpy", "Player_Kiral", "ID-ACTIVIST-001")

    # tick=4: 情報攪乱
    s.intel_disruption("Player_PhantomSpy", "ZONE_B", affected_count=3)

    # tick=5: 将軍コマンド
    s.strategy_command("Player_General", "Player_Kiral", StrategyType.COORDINATE)

    # tick=6: 判決執行サポート
    s.verdict_assist("Player_General", "Player_Kiral", "Player_HoneyBunny")

    # tick=7: 結果計算
    s.compute_phantom_result()

    return s
