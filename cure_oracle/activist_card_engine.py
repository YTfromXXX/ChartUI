"""cure_oracle/activist_card_engine.py — Activist Card Engine.

cure-{era}-r41 — B地点第四十四画面 (Phase AW)
activist: カメラマンJr.と最初から互いの正体を把握 × トランシーバー三角通信.

N + activist + カメラマンJr. のトランシーバー三角 (FIKU TRIANGLE陣形).
Activistカードリスト×8枚: 各種捜査コマンドカード.
ゲーム開始時に正体共有 (IDENTITY_SHARED_AT_START=True).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 41
SPEC_REV: str = "cure-{era}-r41"

ACTIVIST_CARD_COUNT: int = 8            # Activistカード枚数
TRIANGLE_COMMS_RANGE: int = 5           # TRIANGLE陣形通信射程
IDENTITY_SHARED_AT_START: bool = True   # ゲーム開始時に正体共有
AMAGI_TRIANGLE_BONUS: float = 0.820     # 天城三角ボーナス
TRANSCEIVER_TRIANGLE_NODES: int = 3     # N + Activist + CameramanJr.
TRIANGLE_INVESTIGATION_BOOST: float = 0.3  # 三角通信による捜査ブースト


# ── enums ─────────────────────────────────────────────────────────────────────

class ActivistCardType(str, Enum):
    INVESTIGATION = "INVESTIGATION"   # 捜査指示カード
    DECOY = "DECOY"                   # 陽動カード
    SIGNAL = "SIGNAL"                 # 信号カード
    PURSUIT = "PURSUIT"               # 追跡カード
    EVIDENCE = "EVIDENCE"             # 証拠カード
    RALLY = "RALLY"                   # 集結カード
    INTERCEPT = "INTERCEPT"           # 傍受カード
    COORDINATE = "COORDINATE"         # 協調カード


class TriangleNode(str, Enum):
    N = "N"
    ACTIVIST = "ACTIVIST"
    CAMERAMAN_JR = "CAMERAMAN_JR"


class CommStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SILENT = "SILENT"
    INTERCEPTED = "INTERCEPTED"
    RELAYING = "RELAYING"


class IdentityStatus(str, Enum):
    KNOWN = "KNOWN"
    UNKNOWN = "UNKNOWN"
    REVEALED = "REVEALED"


# ── card descriptions ─────────────────────────────────────────────────────────

_CARD_DESCRIPTIONS: dict[ActivistCardType, str] = {
    ActivistCardType.INVESTIGATION: "対象プレイヤーへの捜査指示コマンド",
    ActivistCardType.DECOY:         "偽情報でナイトサファリ陣営の注意を逸らす",
    ActivistCardType.SIGNAL:        "トランシーバーで緊急信号を送信する",
    ActivistCardType.PURSUIT:       "逃走中のキラールを追跡する",
    ActivistCardType.EVIDENCE:      "現場証拠を確保し捜査記録に追加する",
    ActivistCardType.RALLY:         "ベビーフェイス陣営の行動フェイズを強化する",
    ActivistCardType.INTERCEPT:     "ナイトサファリ陣営のトランシーバーを傍受する",
    ActivistCardType.COORDINATE:    "三角通信で捜査陣全体を協調させる",
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class ActivistCard:
    card_id: str
    card_type: ActivistCardType
    description: str
    used: bool
    used_by: Optional[str]
    used_target: Optional[str]
    tick_drawn: int
    tick_used: Optional[int]

    def to_dict(self) -> dict:
        return {
            "card_id": self.card_id,
            "card_type": self.card_type.value,
            "description": self.description,
            "used": self.used,
            "used_by": self.used_by,
            "used_target": self.used_target,
            "tick_drawn": self.tick_drawn,
            "tick_used": self.tick_used,
        }


@dataclass
class TriangleCommsRecord:
    record_id: str
    from_node: TriangleNode
    to_node: TriangleNode
    message_code: str
    status: CommStatus
    tick: int

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "from_node": self.from_node.value,
            "to_node": self.to_node.value,
            "message_code": self.message_code,
            "status": self.status.value,
            "tick": self.tick,
        }


@dataclass
class IdentityShareRecord:
    share_id: str
    from_id: str
    to_id: str
    from_role: str
    to_role: str
    identity_status: IdentityStatus
    at_start: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "share_id": self.share_id,
            "from_id": self.from_id,
            "to_id": self.to_id,
            "from_role": self.from_role,
            "to_role": self.to_role,
            "identity_status": self.identity_status.value,
            "at_start": self.at_start,
            "tick": self.tick,
        }


@dataclass
class ActivistResult:
    result_id: str
    cards_drawn: int
    cards_used: int
    triangle_comms_sent: int
    identities_shared: int
    triangle_active: bool
    investigation_boost: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "cards_drawn": self.cards_drawn,
            "cards_used": self.cards_used,
            "triangle_comms_sent": self.triangle_comms_sent,
            "identities_shared": self.identities_shared,
            "triangle_active": self.triangle_active,
            "investigation_boost": self.investigation_boost,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class ActivistCardSession:
    """Activistカード/トランシーバー三角通信セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.cards: list[ActivistCard] = []
        self.triangle_comms: list[TriangleCommsRecord] = []
        self.identity_shares: list[IdentityShareRecord] = []
        self.results: list[ActivistResult] = []
        self._triangle_active: bool = False
        self._log: list[str] = []

    def draw_card(self, card_type: ActivistCardType) -> ActivistCard:
        """Activistカードをドローする."""
        card = ActivistCard(
            card_id=f"AC-{len(self.cards):03d}",
            card_type=card_type,
            description=_CARD_DESCRIPTIONS[card_type],
            used=False,
            used_by=None,
            used_target=None,
            tick_drawn=self.tick,
            tick_used=None,
        )
        self.cards.append(card)
        self._log.append(
            f"[tick={self.tick}] DRAW {card.card_id} type={card_type.value}"
        )
        self.tick += 1
        return card

    def use_card(
        self,
        card_id: str,
        actor_id: str,
        target_id: str,
    ) -> ActivistCard:
        """Activistカードを使用する."""
        card = next((c for c in self.cards if c.card_id == card_id), None)
        if card is None:
            raise ValueError(f"card_id {card_id!r} not found")
        card.used = True
        card.used_by = actor_id
        card.used_target = target_id
        card.tick_used = self.tick
        self._log.append(
            f"[tick={self.tick}] USE {card_id} type={card.card_type.value} "
            f"actor={actor_id} target={target_id}"
        )
        self.tick += 1
        return card

    def share_identity(
        self,
        from_id: str,
        from_role: str,
        to_id: str,
        to_role: str,
        at_start: bool = True,
    ) -> IdentityShareRecord:
        """正体情報を共有する（ゲーム開始時 or 中途）."""
        rec = IdentityShareRecord(
            share_id=str(uuid.uuid4()),
            from_id=from_id,
            to_id=to_id,
            from_role=from_role,
            to_role=to_role,
            identity_status=IdentityStatus.KNOWN,
            at_start=at_start,
            tick=self.tick,
        )
        self.identity_shares.append(rec)
        self._log.append(
            f"[tick={self.tick}] IDENTITY_SHARE {from_role}↔{to_role} "
            f"at_start={at_start}"
        )
        self.tick += 1
        return rec

    def triangle_comm(
        self,
        from_node: TriangleNode,
        to_node: TriangleNode,
        message_code: str,
        status: CommStatus = CommStatus.ACTIVE,
    ) -> TriangleCommsRecord:
        """三角通信 (N ↔ Activist ↔ CameramanJr.)."""
        rec = TriangleCommsRecord(
            record_id=str(uuid.uuid4()),
            from_node=from_node,
            to_node=to_node,
            message_code=message_code,
            status=status,
            tick=self.tick,
        )
        self.triangle_comms.append(rec)
        self._log.append(
            f"[tick={self.tick}] TRIANGLE {from_node.value}→{to_node.value} "
            f"code={message_code} status={status.value}"
        )
        self.tick += 1
        return rec

    def activate_triangle_formation(self) -> bool:
        """FIKU TRIANGLE陣形を発動する (N + Activist + CameramanJr.)."""
        self._triangle_active = True
        self._log.append(
            f"[tick={self.tick}] TRIANGLE_FORMATION activated "
            f"nodes={TRANSCEIVER_TRIANGLE_NODES} range={TRIANGLE_COMMS_RANGE} "
            f"bonus={AMAGI_TRIANGLE_BONUS}"
        )
        self.tick += 1
        return True

    def compute_activist_result(self) -> ActivistResult:
        """捜査ブースト・通信・カード使用を集計する."""
        used_cards = [c for c in self.cards if c.used]
        active_comms = [
            r for r in self.triangle_comms
            if r.status in (CommStatus.ACTIVE, CommStatus.RELAYING)
        ]
        investigation_boost = (
            len(active_comms) * TRIANGLE_INVESTIGATION_BOOST
            + (AMAGI_TRIANGLE_BONUS if self._triangle_active else 0.0)
        )
        res = ActivistResult(
            result_id=str(uuid.uuid4()),
            cards_drawn=len(self.cards),
            cards_used=len(used_cards),
            triangle_comms_sent=len(self.triangle_comms),
            identities_shared=len(self.identity_shares),
            triangle_active=self._triangle_active,
            investigation_boost=round(investigation_boost, 4),
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT cards_used={len(used_cards)} "
            f"comms={len(self.triangle_comms)} boost={investigation_boost:.4f}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        used_cards = [c for c in self.cards if c.used]
        return {
            "cards_drawn": len(self.cards),
            "cards_used": len(used_cards),
            "triangle_comms_sent": len(self.triangle_comms),
            "identities_shared": len(self.identity_shares),
            "triangle_active": self._triangle_active,
            "results_computed": len(self.results),
            "activist_card_count": ACTIVIST_CARD_COUNT,
            "triangle_comms_range": TRIANGLE_COMMS_RANGE,
            "transceiver_triangle_nodes": TRANSCEIVER_TRIANGLE_NODES,
            "amagi_triangle_bonus": AMAGI_TRIANGLE_BONUS,
            "identity_shared_at_start": IDENTITY_SHARED_AT_START,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "cards": [c.to_dict() for c in self.cards],
            "triangle_comms": [r.to_dict() for r in self.triangle_comms],
            "identity_shares": [r.to_dict() for r in self.identity_shares],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_activist_card_session(
    session_id: str = "activist-card-default",
) -> ActivistCardSession:
    """
    Default Activistカード/トランシーバー三角通信セッション.

    tick=0〜7: Activistカード×8枚ドロー
    tick=8: 正体共有 CameramanJr. ↔ Activist (at_start=True)
    tick=9: カード使用 INVESTIGATION → Player_Kiral
    tick=10: 三角通信 N→Activist (ALERT)
    tick=11: 三角通信 Activist→CameramanJr. (CONFIRM)
    tick=12: 三角通信 CameramanJr.→N (COORDINATE)
    tick=13: カード使用 SIGNAL → ALL
    tick=14: カード使用 EVIDENCE → Player_Activist
    tick=15: FIKU TRIANGLE陣形発動
    tick=16: 捜査結果計算
    Summary: cards=8(used=3), comms=3, identities=1, triangle_active=True
    """
    s = ActivistCardSession(session_id=session_id)

    # tick=0〜7: 8枚ドロー
    for card_type in list(ActivistCardType):
        s.draw_card(card_type)

    # tick=8: 正体共有
    s.share_identity(
        "Player_CameramanJr", "CAMERAMAN_JR",
        "Player_Activist", "ACTIVIST",
        at_start=True,
    )

    # tick=9: INVESTIGATION カード使用
    inv_card = next(c for c in s.cards if c.card_type == ActivistCardType.INVESTIGATION)
    s.use_card(inv_card.card_id, "Player_Activist", "Player_Kiral")

    # tick=10〜12: 三角通信
    s.triangle_comm(TriangleNode.N, TriangleNode.ACTIVIST, "ALERT")
    s.triangle_comm(TriangleNode.ACTIVIST, TriangleNode.CAMERAMAN_JR, "CONFIRM")
    s.triangle_comm(TriangleNode.CAMERAMAN_JR, TriangleNode.N, "COORDINATE")

    # tick=13: SIGNAL カード使用
    sig_card = next(c for c in s.cards if c.card_type == ActivistCardType.SIGNAL)
    s.use_card(sig_card.card_id, "Player_Activist", "ALL")

    # tick=14: EVIDENCE カード使用
    ev_card = next(c for c in s.cards if c.card_type == ActivistCardType.EVIDENCE)
    s.use_card(ev_card.card_id, "Player_Activist", "Player_Activist")

    # tick=15: TRIANGLE陣形発動
    s.activate_triangle_formation()

    # tick=16: 結果計算
    s.compute_activist_result()

    return s
