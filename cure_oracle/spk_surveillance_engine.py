"""cure_oracle/spk_surveillance_engine.py — SPK Surveillance Engine.

cure-{era}-r38 — B地点第四十一画面 (Phase AT)
N特殊能力: SPKの尾行 × ドル札かく乱 × スーパーニンジャ身分証窃取.

N(SPK_TAIL/DOLLAR_DISRUPTION) → スーパーニンジャ接近→身分証窃取 →
キラールへトランシーバー連携 → 監視カメラ包囲.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 38
SPEC_REV: str = "cure-{era}-r38"

SPK_TAIL_RANGE: int = 3                  # Nの尾行射程（マス数）
DOLLAR_DISRUPTION_AMOUNT: float = 1.0    # ドル札かく乱量（捜査進捗減少）
NINJA_APPROACH_RANGE: int = 1            # スーパーニンジャ接近射程
N_SPECIAL_USES: int = 2                  # N特殊能力使用回数上限（SPK+DOLLAR）
SURVEILLANCE_CAMERA_COVERAGE: int = 5   # 監視カメラ範囲（マス）
INVESTIGATION_BASE: float = 0.0         # 捜査進捗ベース値


# ── enums ─────────────────────────────────────────────────────────────────────

class SurveillanceAction(str, Enum):
    SPK_TAIL = "SPK_TAIL"                     # N: SPKの尾行
    DOLLAR_DISRUPTION = "DOLLAR_DISRUPTION"   # N: ドル札かく乱
    CAMERA_SWEEP = "CAMERA_SWEEP"             # カメラマンJr.: 監視カメラコマンド
    NINJA_APPROACH = "NINJA_APPROACH"         # スーパーニンジャ: 接近
    ID_THEFT = "ID_THEFT"                     # スーパーニンジャ: 身分証窃取
    TRANSCEIVER_RELAY = "TRANSCEIVER_RELAY"   # トランシーバー中継


class SurveillanceOutcome(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"
    INTERCEPTED = "INTERCEPTED"


class CameraStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    BLIND_SPOT = "BLIND_SPOT"


class NSpecialAbility(str, Enum):
    SPK_TAIL = "SPK_TAIL"
    DOLLAR_DISRUPTION = "DOLLAR_DISRUPTION"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class SurveillanceRecord:
    record_id: str
    actor_id: str
    actor_role: str
    action: SurveillanceAction
    target_id: str
    outcome: SurveillanceOutcome
    detail: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "action": self.action.value,
            "target_id": self.target_id,
            "outcome": self.outcome.value,
            "detail": self.detail,
            "tick": self.tick,
        }


@dataclass
class IdTheftRecord:
    theft_id: str
    ninja_id: str
    victim_id: str
    identity_card_id: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "theft_id": self.theft_id,
            "ninja_id": self.ninja_id,
            "victim_id": self.victim_id,
            "identity_card_id": self.identity_card_id,
            "tick": self.tick,
        }


@dataclass
class TransceiverRelayRecord:
    relay_id: str
    from_id: str
    from_role: str
    to_id: str
    to_role: str
    message_code: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "relay_id": self.relay_id,
            "from_id": self.from_id,
            "from_role": self.from_role,
            "to_id": self.to_id,
            "to_role": self.to_role,
            "message_code": self.message_code,
            "tick": self.tick,
        }


@dataclass
class CameraRecord:
    camera_id: str
    location_x: int
    location_y: int
    status: CameraStatus
    coverage: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "camera_id": self.camera_id,
            "location_x": self.location_x,
            "location_y": self.location_y,
            "status": self.status.value,
            "coverage": self.coverage,
            "tick": self.tick,
        }


@dataclass
class SurveillanceResult:
    result_id: str
    investigation_progress: float
    disruption_total: float
    thefts_succeeded: int
    spk_tails_succeeded: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "investigation_progress": self.investigation_progress,
            "disruption_total": self.disruption_total,
            "thefts_succeeded": self.thefts_succeeded,
            "spk_tails_succeeded": self.spk_tails_succeeded,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class SurveillanceSession:
    """SPK尾行/ドル札かく乱/身分証窃取セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.surveillance_records: list[SurveillanceRecord] = []
        self.id_thefts: list[IdTheftRecord] = []
        self.transceiver_relays: list[TransceiverRelayRecord] = []
        self.cameras: list[CameraRecord] = []
        self.results: list[SurveillanceResult] = []
        self._log: list[str] = []
        self._n_uses: dict[str, int] = {}   # NSpecialAbility.value → count

    def _record(
        self,
        actor_id: str,
        actor_role: str,
        action: SurveillanceAction,
        target_id: str,
        outcome: SurveillanceOutcome,
        detail: str,
    ) -> SurveillanceRecord:
        rec = SurveillanceRecord(
            record_id=str(uuid.uuid4()),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            target_id=target_id,
            outcome=outcome,
            detail=detail,
            tick=self.tick,
        )
        self.surveillance_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] {action.value} {actor_role}→{target_id} "
            f"outcome={outcome.value}"
        )
        self.tick += 1
        return rec

    def use_spk_tail(
        self,
        actor_id: str,
        actor_role: str,
        target_id: str,
        outcome: SurveillanceOutcome = SurveillanceOutcome.SUCCESS,
    ) -> SurveillanceRecord:
        """N特殊能力: SPKの尾行."""
        uses = self._n_uses.get(NSpecialAbility.SPK_TAIL.value, 0)
        if uses >= 1:
            outcome = SurveillanceOutcome.FAILED
        self._n_uses[NSpecialAbility.SPK_TAIL.value] = uses + 1
        return self._record(
            actor_id, actor_role,
            SurveillanceAction.SPK_TAIL,
            target_id, outcome,
            f"SPK尾行: range≤{SPK_TAIL_RANGE}",
        )

    def use_dollar_disruption(
        self,
        actor_id: str,
        actor_role: str,
        target_id: str,
        amount: float = DOLLAR_DISRUPTION_AMOUNT,
        outcome: SurveillanceOutcome = SurveillanceOutcome.PARTIAL,
    ) -> SurveillanceRecord:
        """N特殊能力: ドル札かく乱."""
        uses = self._n_uses.get(NSpecialAbility.DOLLAR_DISRUPTION.value, 0)
        if uses >= 1:
            outcome = SurveillanceOutcome.FAILED
        self._n_uses[NSpecialAbility.DOLLAR_DISRUPTION.value] = uses + 1
        return self._record(
            actor_id, actor_role,
            SurveillanceAction.DOLLAR_DISRUPTION,
            target_id, outcome,
            f"ドル札かく乱: amount={amount}",
        )

    def camera_sweep(
        self,
        actor_id: str,
        actor_role: str,
        target_area: str,
    ) -> SurveillanceRecord:
        """カメラマンJr.: 監視カメラコマンドカード."""
        return self._record(
            actor_id, actor_role,
            SurveillanceAction.CAMERA_SWEEP,
            target_area, SurveillanceOutcome.SUCCESS,
            f"監視カメラ範囲={SURVEILLANCE_CAMERA_COVERAGE}マス",
        )

    def ninja_approach(
        self,
        ninja_id: str,
        target_id: str,
        succeeded: bool,
    ) -> SurveillanceRecord:
        """スーパーニンジャ: 接近."""
        outcome = SurveillanceOutcome.SUCCESS if succeeded else SurveillanceOutcome.FAILED
        return self._record(
            ninja_id, "SUPER_NINJA",
            SurveillanceAction.NINJA_APPROACH,
            target_id, outcome,
            f"接近: range={NINJA_APPROACH_RANGE}マス",
        )

    def steal_identity(
        self,
        ninja_id: str,
        victim_id: str,
        identity_card_id: str,
    ) -> IdTheftRecord:
        """スーパーニンジャ: 身分証窃取."""
        rec = IdTheftRecord(
            theft_id=str(uuid.uuid4()),
            ninja_id=ninja_id,
            victim_id=victim_id,
            identity_card_id=identity_card_id,
            tick=self.tick,
        )
        self.id_thefts.append(rec)
        self._log.append(
            f"[tick={self.tick}] ID_THEFT ninja={ninja_id} "
            f"victim={victim_id} card={identity_card_id}"
        )
        self.tick += 1
        return rec

    def relay_via_transceiver(
        self,
        from_id: str,
        from_role: str,
        to_id: str,
        to_role: str,
        message_code: str,
    ) -> TransceiverRelayRecord:
        """トランシーバーで中継メッセージを送る."""
        relay = TransceiverRelayRecord(
            relay_id=str(uuid.uuid4()),
            from_id=from_id,
            from_role=from_role,
            to_id=to_id,
            to_role=to_role,
            message_code=message_code,
            tick=self.tick,
        )
        self.transceiver_relays.append(relay)
        self._log.append(
            f"[tick={self.tick}] RELAY {from_role}→{to_role} code={message_code}"
        )
        self.tick += 1
        return relay

    def deploy_camera(self, location_x: int, location_y: int) -> CameraRecord:
        """監視カメラを配置する."""
        cam = CameraRecord(
            camera_id=f"CAM-{len(self.cameras):02d}",
            location_x=location_x,
            location_y=location_y,
            status=CameraStatus.ACTIVE,
            coverage=SURVEILLANCE_CAMERA_COVERAGE,
            tick=self.tick,
        )
        self.cameras.append(cam)
        self._log.append(
            f"[tick={self.tick}] CAMERA CAM-{len(self.cameras)-1:02d} "
            f"({location_x},{location_y}) coverage={SURVEILLANCE_CAMERA_COVERAGE}"
        )
        self.tick += 1
        return cam

    def compute_surveillance_result(self) -> SurveillanceResult:
        """捜査進捗と情報かく乱を集計する."""
        success_records = [
            r for r in self.surveillance_records
            if r.outcome == SurveillanceOutcome.SUCCESS
        ]
        spk_tails = [
            r for r in success_records
            if r.action == SurveillanceAction.SPK_TAIL
        ]
        disruption_records = [
            r for r in self.surveillance_records
            if r.action == SurveillanceAction.DOLLAR_DISRUPTION
            and r.outcome in (SurveillanceOutcome.SUCCESS, SurveillanceOutcome.PARTIAL)
        ]
        thefts = [t for t in self.id_thefts]

        investigation_progress = (
            len(spk_tails) * 0.3
            + len(self.cameras) * 0.1
            + len([r for r in success_records if r.action == SurveillanceAction.CAMERA_SWEEP]) * 0.15
        )
        disruption_total = len(disruption_records) * DOLLAR_DISRUPTION_AMOUNT

        res = SurveillanceResult(
            result_id=str(uuid.uuid4()),
            investigation_progress=round(investigation_progress, 4),
            disruption_total=round(disruption_total, 4),
            thefts_succeeded=len(thefts),
            spk_tails_succeeded=len(spk_tails),
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT progress={investigation_progress:.4f} "
            f"disruption={disruption_total:.4f} thefts={len(thefts)}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        success_records = [
            r for r in self.surveillance_records
            if r.outcome == SurveillanceOutcome.SUCCESS
        ]
        spk_tails = [r for r in self.surveillance_records if r.action == SurveillanceAction.SPK_TAIL]
        disruptions = [r for r in self.surveillance_records if r.action == SurveillanceAction.DOLLAR_DISRUPTION]
        active_cameras = [c for c in self.cameras if c.status == CameraStatus.ACTIVE]
        return {
            "total_actions": len(self.surveillance_records),
            "cameras_deployed": len(self.cameras),
            "active_cameras": len(active_cameras),
            "spk_tails": len(spk_tails),
            "dollar_disruptions": len(disruptions),
            "ninja_approaches": len([r for r in self.surveillance_records if r.action == SurveillanceAction.NINJA_APPROACH]),
            "id_thefts": len(self.id_thefts),
            "transceiver_relays": len(self.transceiver_relays),
            "results_computed": len(self.results),
            "n_special_uses": dict(self._n_uses),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "surveillance_records": [r.to_dict() for r in self.surveillance_records],
            "cameras": [c.to_dict() for c in self.cameras],
            "id_thefts": [t.to_dict() for t in self.id_thefts],
            "transceiver_relays": [r.to_dict() for r in self.transceiver_relays],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_surveillance_session(
    session_id: str = "spk-surveillance-default",
) -> SurveillanceSession:
    """
    Default SPK尾行/ドル札かく乱/身分証窃取セッション.

    tick=0〜2: 監視カメラ×3配置 (カメラマンJr. コマンドカード)
    tick=3〜5: カメラスイープ×3 (CameramanJr.)
    tick=6: N が Kiral を SPK尾行 → SUCCESS
    tick=7: N が KiralClone を ドル札かく乱 → PARTIAL
    tick=8: SuperNinja が HoneyBunny に接近 → SUCCESS
    tick=9: SuperNinja が HoneyBunny の身分証を窃取
    tick=10: SuperNinja → Kiral トランシーバー中継 (IDENTITY_ACQUIRED)
    tick=11: 捜査結果計算
    Summary: cameras=3, spk_tails=1(SUCCESS), disruptions=1(PARTIAL),
             ninja_approaches=1, id_thefts=1, relays=1
    """
    s = SurveillanceSession(session_id=session_id)

    # tick=0〜2: 監視カメラ配置（21×21グリッド上）
    s.deploy_camera(5, 10)
    s.deploy_camera(10, 10)
    s.deploy_camera(15, 10)

    # tick=3〜5: カメラスイープ×3
    s.camera_sweep("Player_CameramanJr", "CAMERAMAN_JR", "ZONE_A")
    s.camera_sweep("Player_CameramanJr", "CAMERAMAN_JR", "ZONE_B")
    s.camera_sweep("Player_CameramanJr", "CAMERAMAN_JR", "ZONE_C")

    # tick=6: N が Kiral を SPK尾行
    s.use_spk_tail(
        "Player_N", "N",
        "Player_Kiral",
        SurveillanceOutcome.SUCCESS,
    )

    # tick=7: N が KiralClone を ドル札かく乱
    s.use_dollar_disruption(
        "Player_N", "N",
        "Player_KiralClone",
        amount=DOLLAR_DISRUPTION_AMOUNT,
        outcome=SurveillanceOutcome.PARTIAL,
    )

    # tick=8: SuperNinja が HoneyBunny に接近
    s.ninja_approach("Player_SuperNinja", "Player_HoneyBunny", succeeded=True)

    # tick=9: 身分証窃取
    s.steal_identity("Player_SuperNinja", "Player_HoneyBunny", "ID-HONEYBUNNY-001")

    # tick=10: SuperNinja → Kiral トランシーバー中継
    s.relay_via_transceiver(
        "Player_SuperNinja", "SUPER_NINJA",
        "Player_Kiral", "KIRAL",
        "IDENTITY_ACQUIRED",
    )

    # tick=11: 捜査結果計算
    s.compute_surveillance_result()

    return s
