"""cure_oracle/hdna_card_engine.py — .hdna Card Engine.

cure-{era}-r32 — B地点第三十五画面 (Phase AN)
Famidance Kit .hdna カード発行システム.
盤面フェイズ（開幕/中盤/終盤）をBPMに反映（開幕90→終盤140）.
AnimHint.scene × DanceMove.style × BoardPhase × BPM scale.
BPM_AMAGI=820 (天城フィールド専用 .hdna BPMパラメータ).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 32
SPEC_REV: str = "cure-{era}-r32"

BPM_OPENING: int = 90       # 開幕フェイズ BPM
BPM_MIDGAME: int = 115      # 中盤フェイズ BPM
BPM_FINALE: int = 140       # 終盤フェイズ BPM
BPM_AMAGI: int = 820        # 天城フィールド専用 .hdna BPMパラメータ（標高820m由来）


# ── enums ─────────────────────────────────────────────────────────────────────

class BoardPhase(str, Enum):
    OPENING = "OPENING"     # 開幕 — 捜査フェイズ
    MIDGAME = "MIDGAME"     # 中盤 — 追跡フェイズ
    FINALE = "FINALE"       # 終盤 — 決着フェイズ


class AnimScene(str, Enum):
    TRADING = "trading"     # 捜査フェイズ AnimHint.scene
    SOCCER = "soccer"       # 追跡フェイズ AnimHint.scene
    LIVE = "live"           # 決着フェイズ AnimHint.scene


class DanceStyle(str, Enum):
    TUTTING = "tutting"         # ベビーフェイス リーダー（精密・指揮）
    ISOLATION = "isolation"     # ベビーフェイス 工作員（隠密・観察）
    FLOW = "flow"               # ベビーフェイス 基本（調和・連携）
    POWER = "power"             # ナイトサファリ キラール（支配・宣告）
    FREEZING = "freezing"       # ナイトサファリ 工作員（待伏・奇襲）
    BREAKDANCE = "breakdance"   # 第三陣営（奇策・乱入）


class HdnaCardType(str, Enum):
    STANDARD = "STANDARD"           # 通常 .hdna カード
    AMAGI_SPECIAL = "AMAGI_SPECIAL" # 天城フィールド専用 BPM_AMAGI=820
    EXECUTIVE = "EXECUTIVE"         # 天城エグゼクティブモード専用


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class HdnaCard:
    card_id: str
    board_phase: BoardPhase
    bpm: int
    anim_scene: AnimScene
    dance_style: DanceStyle
    card_type: HdnaCardType
    issued_to: str
    issued_role: str
    tick: int

    def is_amagi(self) -> bool:
        return self.card_type == HdnaCardType.AMAGI_SPECIAL

    def to_dict(self) -> dict:
        return {
            "card_id": self.card_id,
            "board_phase": self.board_phase.value,
            "bpm": self.bpm,
            "anim_scene": self.anim_scene.value,
            "dance_style": self.dance_style.value,
            "card_type": self.card_type.value,
            "issued_to": self.issued_to,
            "issued_role": self.issued_role,
            "is_amagi": self.is_amagi(),
            "tick": self.tick,
        }


@dataclass
class BoardPhaseTransition:
    transition_id: str
    from_phase: BoardPhase
    to_phase: BoardPhase
    bpm_before: int
    bpm_after: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "transition_id": self.transition_id,
            "from_phase": self.from_phase.value,
            "to_phase": self.to_phase.value,
            "bpm_before": self.bpm_before,
            "bpm_after": self.bpm_after,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

_PHASE_BPM: dict[BoardPhase, int] = {
    BoardPhase.OPENING: BPM_OPENING,
    BoardPhase.MIDGAME: BPM_MIDGAME,
    BoardPhase.FINALE: BPM_FINALE,
}

_PHASE_SCENE: dict[BoardPhase, AnimScene] = {
    BoardPhase.OPENING: AnimScene.TRADING,
    BoardPhase.MIDGAME: AnimScene.SOCCER,
    BoardPhase.FINALE: AnimScene.LIVE,
}


class HdnaCardSession:
    """.hdna カード発行セッション — Famidance Kit × PPC盤面フェイズ."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.current_phase: BoardPhase = BoardPhase.OPENING
        self.cards: list[HdnaCard] = []
        self.transitions: list[BoardPhaseTransition] = []
        self._log: list[str] = []

    def get_bpm_for_phase(self, phase: BoardPhase) -> int:
        return _PHASE_BPM[phase]

    def get_scene_for_phase(self, phase: BoardPhase) -> AnimScene:
        return _PHASE_SCENE[phase]

    def issue_card(
        self,
        issued_to: str,
        issued_role: str,
        dance_style: DanceStyle,
        card_type: HdnaCardType = HdnaCardType.STANDARD,
        bpm_override: int | None = None,
    ) -> HdnaCard:
        """現在フェイズに応じた .hdna カードを発行."""
        bpm = bpm_override if bpm_override is not None else self.get_bpm_for_phase(self.current_phase)
        scene = self.get_scene_for_phase(self.current_phase)
        card = HdnaCard(
            card_id=str(uuid.uuid4()),
            board_phase=self.current_phase,
            bpm=bpm,
            anim_scene=scene,
            dance_style=dance_style,
            card_type=card_type,
            issued_to=issued_to,
            issued_role=issued_role,
            tick=self.tick,
        )
        self.cards.append(card)
        self._log.append(
            f"[tick={self.tick}] ISSUE {issued_to}({issued_role}) "
            f"phase={self.current_phase.value} bpm={bpm} "
            f"style={dance_style.value} type={card_type.value}"
        )
        self.tick += 1
        return card

    def transition_phase(self, to_phase: BoardPhase) -> BoardPhaseTransition:
        """フェイズ遷移 — BPMスケールを更新."""
        bpm_before = self.get_bpm_for_phase(self.current_phase)
        bpm_after = self.get_bpm_for_phase(to_phase)
        tr = BoardPhaseTransition(
            transition_id=str(uuid.uuid4()),
            from_phase=self.current_phase,
            to_phase=to_phase,
            bpm_before=bpm_before,
            bpm_after=bpm_after,
            tick=self.tick,
        )
        self.transitions.append(tr)
        self._log.append(
            f"[tick={self.tick}] TRANSITION {self.current_phase.value}→{to_phase.value} "
            f"bpm={bpm_before}→{bpm_after}"
        )
        self.current_phase = to_phase
        self.tick += 1
        return tr

    def get_session_summary(self) -> dict:
        amagi_cards = [c for c in self.cards if c.is_amagi()]
        executive_cards = [c for c in self.cards if c.card_type == HdnaCardType.EXECUTIVE]
        return {
            "total_cards": len(self.cards),
            "phases_transitioned": len(self.transitions),
            "amagi_special_cards": len(amagi_cards),
            "executive_cards": len(executive_cards),
            "current_phase": self.current_phase.value,
            "current_bpm": self.get_bpm_for_phase(self.current_phase),
            "bpm_amagi": BPM_AMAGI,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "current_phase": self.current_phase.value,
            "current_bpm": self.get_bpm_for_phase(self.current_phase),
            "session_summary": self.get_session_summary(),
            "cards": [c.to_dict() for c in self.cards],
            "transitions": [t.to_dict() for t in self.transitions],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_hdna_session(session_id: str = "hdna-default") -> HdnaCardSession:
    """
    Default .hdna カード発行セッション.

    tick=0: OPENING — CameramanJr に STANDARD カード発行 (TUTTING, BPM=90, TRADING)
    tick=1: OPENING — Kiral    に STANDARD カード発行 (POWER,  BPM=90, TRADING)
    tick=2: TRANSITION OPENING→MIDGAME (BPM 90→115)
    tick=3: MIDGAME — HoneyBunny に STANDARD カード発行 (FLOW, BPM=115, SOCCER)
    tick=4: TRANSITION MIDGAME→FINALE (BPM 115→140)
    tick=5: FINALE — N に AMAGI_SPECIAL カード発行 (TUTTING, BPM=820, LIVE)
    Summary: total_cards=4, phases_transitioned=2, amagi_special_cards=1
    """
    s = HdnaCardSession(session_id=session_id)

    # 開幕フェイズ: CameramanJr + Kiral にカード発行
    s.issue_card("Player_CameramanJr", "CAMERAMAN_JR", DanceStyle.TUTTING)
    s.issue_card("Player_Kiral", "KIRAL", DanceStyle.POWER)
    # 中盤へ遷移
    s.transition_phase(BoardPhase.MIDGAME)
    # 中盤フェイズ: HoneyBunny にカード発行
    s.issue_card("Player_HoneyBunny", "HONEY_BUNNY", DanceStyle.FLOW)
    # 終盤へ遷移
    s.transition_phase(BoardPhase.FINALE)
    # 終盤フェイズ: N に天城フィールド専用 AMAGI_SPECIAL カード発行（BPM=820）
    s.issue_card(
        "Player_N", "N", DanceStyle.TUTTING,
        card_type=HdnaCardType.AMAGI_SPECIAL,
        bpm_override=BPM_AMAGI,
    )

    return s
