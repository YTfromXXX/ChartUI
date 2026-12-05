"""cure_oracle/amagi_bpm_scene.py — Amagi BPM Scene Engine.

cure-{era}-r25 — B地点第二十八画面 (Phase AG)

AnimHint.scene × DanceMove.style × BPM 820 × SubGrid 20×32

BPM スケール:
  開幕 (OPENING)  → 90 BPM  — AnimScene.TRADING (捜査フェイズ)
  中盤 (MIDGAME)  → 115 BPM — AnimScene.SOCCER  (追跡フェイズ)
  終盤 (ENDGAME)  → 140 BPM — AnimScene.LIVE    (決着フェイズ)
  天城 (AMAGI)    → 820 BPM — AnimScene.LIVE    (天城フィールド専用 .hdna BPMパラメータ)

SubGrid 20×32: 延床面積 6,705㎡（2,032坪）→ 20列×32行
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 25
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

BPM_OPENING: int = 90    # 開幕
BPM_MIDGAME: int = 115   # 中盤
BPM_ENDGAME: int = 140   # 終盤
BPM_AMAGI:   int = 820   # 天城フィールド専用 .hdna BPMパラメータ (標高820m)

SUBGRID_COLS: int = 20   # 延床面積 6,705㎡ (2,032坪) → 20列
SUBGRID_ROWS: int = 32   # 20×32 サブグリッド
AMAGI_BONUS: float = 0.820  # 高地ボーナス係数


# ── enums ─────────────────────────────────────────────────────────────────────

class BoardPhase(str, Enum):
    OPENING = "OPENING"   # 開幕 — 90 BPM
    MIDGAME = "MIDGAME"   # 中盤 — 115 BPM
    ENDGAME = "ENDGAME"   # 終盤 — 140 BPM
    AMAGI   = "AMAGI"     # 天城特殊フェイズ — 820 BPM


class AnimScene(str, Enum):
    TRADING = "trading"   # 捜査フェイズ
    SOCCER  = "soccer"    # 追跡フェイズ
    LIVE    = "live"      # 決着フェイズ


class DanceStyle(str, Enum):
    TUTTING    = "tutting"    # ベビーフェイス リーダー
    ISOLATION  = "isolation"  # ベビーフェイス 工作員
    FLOW       = "flow"       # ベビーフェイス 基本
    POWER      = "power"      # ナイトサファリ キラール
    FREEZING   = "freezing"   # ナイトサファリ 工作員
    BREAKDANCE = "breakdance" # 第三陣営


class FactionType(str, Enum):
    BABYFACE     = "BABYFACE"
    NIGHT_SAFARI = "NIGHT_SAFARI"
    THIRD_PARTY  = "THIRD_PARTY"


# ── phase → BPM / scene mappings ──────────────────────────────────────────────

_PHASE_BPM: dict[BoardPhase, int] = {
    BoardPhase.OPENING: BPM_OPENING,
    BoardPhase.MIDGAME: BPM_MIDGAME,
    BoardPhase.ENDGAME: BPM_ENDGAME,
    BoardPhase.AMAGI:   BPM_AMAGI,
}

_PHASE_SCENE: dict[BoardPhase, AnimScene] = {
    BoardPhase.OPENING: AnimScene.TRADING,
    BoardPhase.MIDGAME: AnimScene.SOCCER,
    BoardPhase.ENDGAME: AnimScene.LIVE,
    BoardPhase.AMAGI:   AnimScene.LIVE,
}

_FACTION_STYLE: dict[FactionType, list[DanceStyle]] = {
    FactionType.BABYFACE:     [DanceStyle.TUTTING, DanceStyle.ISOLATION, DanceStyle.FLOW],
    FactionType.NIGHT_SAFARI: [DanceStyle.POWER, DanceStyle.FREEZING],
    FactionType.THIRD_PARTY:  [DanceStyle.BREAKDANCE],
}

# board phase order
_PHASE_ORDER: list[BoardPhase] = [
    BoardPhase.OPENING,
    BoardPhase.MIDGAME,
    BoardPhase.ENDGAME,
    BoardPhase.AMAGI,
]


# ── AnimHint ──────────────────────────────────────────────────────────────────

@dataclass
class AnimHint:
    scene:  AnimScene
    bpm:    int
    style:  DanceStyle
    notes:  str = ""

    def to_dict(self) -> dict:
        return {
            "scene": self.scene.value,
            "bpm":   self.bpm,
            "style": self.style.value,
            "notes": self.notes,
        }


# ── DanceMoveCard ─────────────────────────────────────────────────────────────

@dataclass
class DanceMoveCard:
    move_id:   str
    player_id: str
    faction:   FactionType
    style:     DanceStyle
    scene:     AnimScene
    bpm:       int
    phase:     BoardPhase
    notes:     str = ""

    def anim_hint(self) -> AnimHint:
        return AnimHint(scene=self.scene, bpm=self.bpm, style=self.style, notes=self.notes)

    def to_dict(self) -> dict:
        return {
            "move_id":   self.move_id,
            "player_id": self.player_id,
            "faction":   self.faction.value,
            "style":     self.style.value,
            "scene":     self.scene.value,
            "bpm":       self.bpm,
            "phase":     self.phase.value,
            "notes":     self.notes,
        }


# ── SubgridCell ───────────────────────────────────────────────────────────────

@dataclass
class SubgridCell:
    col:         int   # 0–19
    row:         int   # 0–31
    board_phase: BoardPhase
    anim_hint:   Optional[AnimHint] = None

    def __post_init__(self):
        if not (0 <= self.col < SUBGRID_COLS):
            raise ValueError(f"col {self.col} out of range [0, {SUBGRID_COLS})")
        if not (0 <= self.row < SUBGRID_ROWS):
            raise ValueError(f"row {self.row} out of range [0, {SUBGRID_ROWS})")

    def to_dict(self) -> dict:
        return {
            "col":         self.col,
            "row":         self.row,
            "board_phase": self.board_phase.value,
            "anim_hint":   self.anim_hint.to_dict() if self.anim_hint else None,
        }


# ── PhaseRecord ───────────────────────────────────────────────────────────────

@dataclass
class PhaseRecord:
    phase:      BoardPhase
    scene:      AnimScene
    bpm:        int
    tick:       int
    move_count: int = 0

    def to_dict(self) -> dict:
        return {
            "phase":      self.phase.value,
            "scene":      self.scene.value,
            "bpm":        self.bpm,
            "tick":       self.tick,
            "move_count": self.move_count,
        }


# ── AmagiBpmSceneSession ──────────────────────────────────────────────────────

@dataclass
class AmagiBpmSceneSession:
    session_id:    str
    board_phase:   BoardPhase              = BoardPhase.OPENING
    anim_scene:    AnimScene               = AnimScene.TRADING
    bpm:           int                     = BPM_OPENING
    dance_moves:   list[DanceMoveCard]     = field(default_factory=list)
    phase_records: list[PhaseRecord]       = field(default_factory=list)
    subgrid:       list[SubgridCell]       = field(default_factory=list)
    tick:          int                     = 0
    session_log:   list[str]               = field(default_factory=list)

    def _record_current_phase(self) -> None:
        moves_in_phase = sum(
            1 for m in self.dance_moves if m.phase == self.board_phase
        )
        self.phase_records.append(PhaseRecord(
            phase=self.board_phase,
            scene=self.anim_scene,
            bpm=self.bpm,
            tick=self.tick,
            move_count=moves_in_phase,
        ))

    def set_phase(self, phase: BoardPhase) -> None:
        self._record_current_phase()
        self.board_phase = phase
        self.bpm = _PHASE_BPM[phase]
        self.anim_scene = _PHASE_SCENE[phase]
        self.tick += 1
        self.session_log.append(
            f"[phase] {phase.value} BPM={self.bpm} scene={self.anim_scene.value} @tick{self.tick}"
        )

    def add_dance_move(
        self,
        player_id: str,
        faction: FactionType,
        style: DanceStyle,
        notes: str = "",
    ) -> DanceMoveCard:
        move_id = hashlib.sha256(
            f"{self.session_id}:{player_id}:{self.tick}:{style.value}".encode()
        ).hexdigest()[:8]
        card = DanceMoveCard(
            move_id=move_id,
            player_id=player_id,
            faction=faction,
            style=style,
            scene=self.anim_scene,
            bpm=self.bpm,
            phase=self.board_phase,
            notes=notes,
        )
        self.dance_moves.append(card)
        self.session_log.append(
            f"[move] {player_id}/{faction.value} {style.value} "
            f"scene={self.anim_scene.value} BPM={self.bpm}"
        )
        return card

    def build_subgrid(self) -> None:
        """Populate a 20×32 SubGrid with AnimHints derived from dance moves."""
        self.subgrid.clear()
        # Distribute dance moves across the subgrid rows
        # Each phase gets SUBGRID_ROWS // 4 rows
        rows_per_phase = SUBGRID_ROWS // len(_PHASE_ORDER)   # 8
        phase_row_start: dict[BoardPhase, int] = {
            p: i * rows_per_phase for i, p in enumerate(_PHASE_ORDER)
        }

        # Build a lookup: phase → list of DanceMoveCards
        phase_moves: dict[BoardPhase, list[DanceMoveCard]] = {p: [] for p in BoardPhase}
        for m in self.dance_moves:
            phase_moves[m.phase].append(m)

        for row in range(SUBGRID_ROWS):
            # Determine which phase owns this row
            phase_idx = min(row // rows_per_phase, len(_PHASE_ORDER) - 1)
            phase = _PHASE_ORDER[phase_idx]
            bpm   = _PHASE_BPM[phase]
            scene = _PHASE_SCENE[phase]

            for col in range(SUBGRID_COLS):
                # Assign AnimHint from move in this phase if available
                moves = phase_moves[phase]
                move_idx = (col + row) % max(len(moves), 1)
                hint: Optional[AnimHint] = None
                if moves:
                    m = moves[move_idx % len(moves)]
                    hint = AnimHint(scene=scene, bpm=bpm, style=m.style)
                self.subgrid.append(SubgridCell(
                    col=col, row=row, board_phase=phase, anim_hint=hint,
                ))

        self.session_log.append(
            f"[subgrid] built {SUBGRID_COLS}×{SUBGRID_ROWS}={len(self.subgrid)} cells"
        )

    def get_session_summary(self) -> dict:
        amagi_moves = sum(1 for m in self.dance_moves if m.bpm == BPM_AMAGI)
        style_counts: dict[str, int] = {}
        for m in self.dance_moves:
            style_counts[m.style.value] = style_counts.get(m.style.value, 0) + 1
        return {
            "current_phase":  self.board_phase.value,
            "current_scene":  self.anim_scene.value,
            "current_bpm":    self.bpm,
            "total_moves":    len(self.dance_moves),
            "amagi_bpm_moves": amagi_moves,
            "style_counts":   style_counts,
            "subgrid_cells":  len(self.subgrid),
            "subgrid_cols":   SUBGRID_COLS,
            "subgrid_rows":   SUBGRID_ROWS,
            "bpm_scale": {
                "opening": BPM_OPENING,
                "midgame": BPM_MIDGAME,
                "endgame": BPM_ENDGAME,
                "amagi":   BPM_AMAGI,
            },
            "amagi_bonus": AMAGI_BONUS,
            "phases_completed": len(self.phase_records),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":      SPEC_REV,
            "rev":           CURRENT_REV,
            "session_id":    self.session_id,
            "tick":          self.tick,
            "session_summary": self.get_session_summary(),
            "phase_records": [p.to_dict() for p in self.phase_records],
            "dance_moves":   [m.to_dict() for m in self.dance_moves],
            "subgrid_sample": [c.to_dict() for c in self.subgrid[:8]],  # first 8 cells
            "session_log":   self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_bpm_scene_session(
    session_id: str = "bpm-scene-default",
) -> AmagiBpmSceneSession:
    s = AmagiBpmSceneSession(session_id=session_id)

    # ── OPENING (BPM=90, scene=TRADING) ──────────────────────────────────────
    # Phase already set at init; add representative dance moves
    s.tick = 0
    s.add_dance_move("Player_CameramanJr", FactionType.BABYFACE,     DanceStyle.TUTTING,
                     notes="tutting — 精密・指揮 (捜査フェイズ開幕)")
    s.add_dance_move("Player_N",           FactionType.BABYFACE,     DanceStyle.TUTTING,
                     notes="tutting — Nリーダー枠 (捜査フェイズ開幕)")
    s.add_dance_move("Player_Activist",    FactionType.BABYFACE,     DanceStyle.ISOLATION,
                     notes="isolation — 隠密・観察 (activist 工作員)")
    s.add_dance_move("Player_HoneyBunny",  FactionType.BABYFACE,     DanceStyle.FLOW,
                     notes="flow — 調和・連携 (ハニーバニー基本)")

    # ── MIDGAME (BPM=115, scene=SOCCER) ──────────────────────────────────────
    s.set_phase(BoardPhase.MIDGAME)
    s.tick = 2
    s.add_dance_move("Player_Kiral",       FactionType.NIGHT_SAFARI, DanceStyle.POWER,
                     notes="power — 支配・宣告 (キラール 追跡フェイズ)")
    s.add_dance_move("Player_KiralClone",  FactionType.NIGHT_SAFARI, DanceStyle.POWER,
                     notes="power — 複製キラール 追跡フェイズ")
    s.add_dance_move("Player_SuperNinja",  FactionType.NIGHT_SAFARI, DanceStyle.FREEZING,
                     notes="freezing — 待伏・奇襲 (スーパーニンジャ)")
    s.add_dance_move("Player_Mello",       FactionType.THIRD_PARTY,  DanceStyle.BREAKDANCE,
                     notes="breakdance — 奇策・乱入 (メロ 追跡フェイズ)")

    # ── ENDGAME (BPM=140, scene=LIVE) ────────────────────────────────────────
    s.set_phase(BoardPhase.ENDGAME)
    s.tick = 4
    s.add_dance_move("Player_SuperMetal",  FactionType.BABYFACE,     DanceStyle.ISOLATION,
                     notes="isolation — スーパーメタル緊急会議招集 (終盤)")
    s.add_dance_move("Player_Love",        FactionType.THIRD_PARTY,  DanceStyle.BREAKDANCE,
                     notes="breakdance — ラブ 決着フェイズ乱入")

    # ── AMAGI (BPM=820, scene=LIVE) — 天城フィールド専用 ──────────────────────
    s.set_phase(BoardPhase.AMAGI)
    s.tick = 6
    s.add_dance_move("Player_CameramanJr", FactionType.BABYFACE,     DanceStyle.TUTTING,
                     notes="BPM 820 — 天城フィールド 標高820m 天裁フィナーレ")
    s.add_dance_move("Player_Kiral",       FactionType.NIGHT_SAFARI, DanceStyle.POWER,
                     notes="BPM 820 — キラール天裁コマンド 全列射程拡張")

    # ── record final AMAGI phase then build subgrid ───────────────────────────
    s._record_current_phase()
    s.build_subgrid()

    s.session_log.append(
        f"[init] bpm scene session ready — "
        f"phase={s.board_phase.value} bpm={s.bpm} "
        f"moves={len(s.dance_moves)} subgrid={len(s.subgrid)}"
    )
    return s
