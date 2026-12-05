"""cure_oracle/amagi_subgrid_engine.py — Amagi Sub-Grid Engine.

cure-{era}-r42 — B地点第四十五画面 (Phase AX)
天城サブグリッド(20×32): 延床面積6,705㎡(2,032坪) × セミナーフェイズ × 役職再割当.

サブグリッド: 20×32=640セル (延床面積2,032坪から導出).
メイングリッド: 21×21=441セル (21,000坪).
最大プレイヤー数: 80 (宿泊室数).
セミナー3種: 企業変革(ACTION_PHASE)/業種別(MEETING_PHASE)/個別(UPDATE_CLIENT_ROLE_STATE).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 42
SPEC_REV: str = "cure-{era}-r42"

SUBGRID_ROWS: int = 20              # 延床面積 2,032坪 → 20行
SUBGRID_COLS: int = 32              # 延床面積 2,032坪 → 32列
SUBGRID_CELLS: int = 640            # 20×32 セル総数
MAIN_GRID_SIZE: int = 21            # 天城21,000坪グリッド
MAX_PLAYERS_AMAGI: int = 80         # 宿泊室数 = 最大プレイヤー数
AMAGI_SEED: int = 1968              # 設立年シード
SUBGRID_AMAGI_BONUS: float = 0.820  # 標高820m 高地ボーナス
SEMINAR_COUNT: int = 3              # セミナー種別数（企業変革/業種別/個別）


# ── enums ─────────────────────────────────────────────────────────────────────

class SeminarType(str, Enum):
    CORPORATE_REFORM = "CORPORATE_REFORM"     # 企業変革セミナー (1) → ACTION_PHASE
    INDUSTRY_SPECIFIC = "INDUSTRY_SPECIFIC"   # 業種別セミナー   (2) → MEETING_PHASE
    INDIVIDUAL = "INDIVIDUAL"                 # 個別セミナー     (3) → UPDATE_CLIENT_ROLE_STATE


class SubgridPhase(str, Enum):
    ACTION_PHASE = "ACTION_PHASE"                       # 戦略立案フェイズ
    MEETING_PHASE = "MEETING_PHASE"                     # 陣営交渉フェイズ
    UPDATE_CLIENT_ROLE_STATE = "UPDATE_CLIENT_ROLE_STATE"  # 役職再割当フェイズ


class SeminarRoom(str, Enum):
    HALL_A = "HALL_A"
    HALL_B = "HALL_B"
    HALL_C = "HALL_C"
    BREAKOUT = "BREAKOUT"
    LOBBY = "LOBBY"


class RoleUpdateType(str, Enum):
    ASSIGN = "ASSIGN"       # 新規割当
    REASSIGN = "REASSIGN"   # 再割当
    REVEAL = "REVEAL"       # ZKP開示
    CONCEAL = "CONCEAL"     # ZKP隠蔽 (Amagi Principle)


# ── seminar → subgrid phase mapping ──────────────────────────────────────────

_SEMINAR_PHASE_MAP: dict[SeminarType, SubgridPhase] = {
    SeminarType.CORPORATE_REFORM:  SubgridPhase.ACTION_PHASE,
    SeminarType.INDUSTRY_SPECIFIC: SubgridPhase.MEETING_PHASE,
    SeminarType.INDIVIDUAL:        SubgridPhase.UPDATE_CLIENT_ROLE_STATE,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class SubgridCell:
    row: int
    col: int
    player_id: Optional[str]
    seminar_room: Optional[SeminarRoom]

    def to_dict(self) -> dict:
        return {
            "row": self.row,
            "col": self.col,
            "player_id": self.player_id,
            "seminar_room": self.seminar_room.value if self.seminar_room else None,
        }


@dataclass
class SeminarRecord:
    seminar_id: str
    seminar_type: SeminarType
    subgrid_phase: SubgridPhase
    room: SeminarRoom
    participant_ids: list[str]
    tick: int

    def to_dict(self) -> dict:
        return {
            "seminar_id": self.seminar_id,
            "seminar_type": self.seminar_type.value,
            "subgrid_phase": self.subgrid_phase.value,
            "room": self.room.value,
            "participants": len(self.participant_ids),
            "participant_ids": self.participant_ids,
            "tick": self.tick,
        }


@dataclass
class RoleUpdateRecord:
    update_id: str
    player_id: str
    old_role: str
    new_role: str
    update_type: RoleUpdateType
    tick: int

    def to_dict(self) -> dict:
        return {
            "update_id": self.update_id,
            "player_id": self.player_id,
            "old_role": self.old_role,
            "new_role": self.new_role,
            "update_type": self.update_type.value,
            "tick": self.tick,
        }


@dataclass
class SubgridResult:
    result_id: str
    seminars_held: int
    roles_updated: int
    active_cells: int
    amagi_bonus: float
    subgrid_rows: int
    subgrid_cols: int
    total_cells: int
    max_players: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "seminars_held": self.seminars_held,
            "roles_updated": self.roles_updated,
            "active_cells": self.active_cells,
            "amagi_bonus": self.amagi_bonus,
            "subgrid_rows": self.subgrid_rows,
            "subgrid_cols": self.subgrid_cols,
            "total_cells": self.total_cells,
            "max_players": self.max_players,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class AmagiSubgridSession:
    """天城サブグリッドセッション (20×32, MAX_PLAYERS=80)."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.cells: list[SubgridCell] = []
        self.seminars: list[SeminarRecord] = []
        self.role_updates: list[RoleUpdateRecord] = []
        self.results: list[SubgridResult] = []
        self._log: list[str] = []

    def place_player(self, player_id: str, row: int, col: int) -> SubgridCell:
        """プレイヤーをサブグリッドセルに配置する."""
        if not (0 <= row < SUBGRID_ROWS and 0 <= col < SUBGRID_COLS):
            raise ValueError(f"Cell ({row},{col}) out of bounds ({SUBGRID_ROWS}×{SUBGRID_COLS})")
        cell = SubgridCell(row=row, col=col, player_id=player_id, seminar_room=None)
        self.cells.append(cell)
        self._log.append(f"[tick={self.tick}] PLACE {player_id} ({row},{col})")
        self.tick += 1
        return cell

    def start_seminar(
        self,
        seminar_type: SeminarType,
        room: SeminarRoom,
        participant_ids: list[str],
    ) -> SeminarRecord:
        """セミナーを開始する."""
        rec = SeminarRecord(
            seminar_id=f"SEM-{len(self.seminars):02d}",
            seminar_type=seminar_type,
            subgrid_phase=_SEMINAR_PHASE_MAP[seminar_type],
            room=room,
            participant_ids=list(participant_ids),
            tick=self.tick,
        )
        self.seminars.append(rec)
        self._log.append(
            f"[tick={self.tick}] SEMINAR {seminar_type.value} → "
            f"{_SEMINAR_PHASE_MAP[seminar_type].value} room={room.value} "
            f"participants={len(participant_ids)}"
        )
        self.tick += 1
        return rec

    def update_role(
        self,
        player_id: str,
        old_role: str,
        new_role: str,
        update_type: RoleUpdateType,
    ) -> RoleUpdateRecord:
        """役職を更新する (UPDATE_CLIENT_ROLE_STATE フェイズ)."""
        rec = RoleUpdateRecord(
            update_id=str(uuid.uuid4()),
            player_id=player_id,
            old_role=old_role,
            new_role=new_role,
            update_type=update_type,
            tick=self.tick,
        )
        self.role_updates.append(rec)
        self._log.append(
            f"[tick={self.tick}] ROLE_UPDATE {player_id} "
            f"{old_role}→{new_role} type={update_type.value}"
        )
        self.tick += 1
        return rec

    def compute_subgrid_result(self) -> SubgridResult:
        """サブグリッド集計."""
        active = [c for c in self.cells if c.player_id is not None]
        res = SubgridResult(
            result_id=str(uuid.uuid4()),
            seminars_held=len(self.seminars),
            roles_updated=len(self.role_updates),
            active_cells=len(active),
            amagi_bonus=SUBGRID_AMAGI_BONUS,
            subgrid_rows=SUBGRID_ROWS,
            subgrid_cols=SUBGRID_COLS,
            total_cells=SUBGRID_CELLS,
            max_players=MAX_PLAYERS_AMAGI,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT seminars={len(self.seminars)} "
            f"roles_updated={len(self.role_updates)} active_cells={len(active)} "
            f"amagi_bonus={SUBGRID_AMAGI_BONUS}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        active = [c for c in self.cells if c.player_id is not None]
        return {
            "players_placed": len(self.cells),
            "active_cells": len(active),
            "seminars_held": len(self.seminars),
            "roles_updated": len(self.role_updates),
            "results_computed": len(self.results),
            "subgrid_rows": SUBGRID_ROWS,
            "subgrid_cols": SUBGRID_COLS,
            "subgrid_cells": SUBGRID_CELLS,
            "main_grid_size": MAIN_GRID_SIZE,
            "max_players": MAX_PLAYERS_AMAGI,
            "amagi_bonus": SUBGRID_AMAGI_BONUS,
            "amagi_seed": AMAGI_SEED,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "seminars": [r.to_dict() for r in self.seminars],
            "role_updates": [r.to_dict() for r in self.role_updates],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_amagi_subgrid_session(
    session_id: str = "amagi-subgrid-default",
) -> AmagiSubgridSession:
    """
    Default 天城サブグリッドセッション.

    tick=0〜79: プレイヤー×80配置 (宿泊室×80, 20行4列ブロック)
    tick=80: セミナー1 — 企業変革 (ACTION_PHASE) HALL_A 10名
    tick=81: セミナー2 — 業種別 (MEETING_PHASE) HALL_B 6名
    tick=82: セミナー3 — 個別 (UPDATE_CLIENT_ROLE_STATE) BREAKOUT 3名
    tick=83: 役職更新 CameramanJr. → CEO (REASSIGN)
    tick=84: 役職更新 N → CTO (REASSIGN)
    tick=85: 役職更新 Kiral → CMO (REASSIGN)
    tick=86: 結果計算
    Summary: players=80, seminars=3(各フェイズ1つ), roles_updated=3, amagi_bonus=0.820
    """
    s = AmagiSubgridSession(session_id=session_id)

    # tick=0〜79: 80プレイヤー配置 (宿泊室×80, 20列×4ブロック)
    for i in range(MAX_PLAYERS_AMAGI):
        row = i % SUBGRID_ROWS       # 0〜19
        col = (i // SUBGRID_ROWS) * 2  # 0, 2, 4, 6 (4ブロック)
        s.place_player(f"Player_{i+1:03d}", row, col)

    # tick=80: 企業変革セミナー → ACTION_PHASE
    s.start_seminar(
        SeminarType.CORPORATE_REFORM,
        SeminarRoom.HALL_A,
        [f"Player_{i:03d}" for i in range(1, 11)],
    )

    # tick=81: 業種別セミナー → MEETING_PHASE
    s.start_seminar(
        SeminarType.INDUSTRY_SPECIFIC,
        SeminarRoom.HALL_B,
        [f"Player_{i:03d}" for i in range(11, 17)],
    )

    # tick=82: 個別セミナー → UPDATE_CLIENT_ROLE_STATE
    s.start_seminar(
        SeminarType.INDIVIDUAL,
        SeminarRoom.BREAKOUT,
        ["Player_CameramanJr", "Player_N", "Player_Kiral"],
    )

    # tick=83〜85: 役職更新 (エグゼクティブ役職マッピング)
    s.update_role("Player_CameramanJr", "CAMERAMAN_JR", "CEO", RoleUpdateType.REASSIGN)
    s.update_role("Player_N", "N", "CTO", RoleUpdateType.REASSIGN)
    s.update_role("Player_Kiral", "KIRAL", "CMO", RoleUpdateType.REASSIGN)

    # tick=86: 結果計算
    s.compute_subgrid_result()

    return s
