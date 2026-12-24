"""cure_oracle/fiku_mountain_engine.py — FIKU Mountain Formation Engine.

cure-{era}-r36 — B地点第三十九画面 (Phase AR)
FIKU_MOUNTAIN 新形状 (Phase X 実装).

富士山型陣形（頂点1駒+裾野4駒）→ キラール天裁全列射程拡張 →
天城エグゼクティブ役職マッピング(CEO/CTO/CMO) →
S4四天王ゾーン(q≥0.75)高地ボーナス.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 36
SPEC_REV: str = "cure-{era}-r36"

MOUNTAIN_APEX_COUNT: int = 1        # 頂点駒数（富士山頂）
MOUNTAIN_BASE_COUNT: int = 4        # 裾野駒数
MOUNTAIN_TOTAL: int = 5             # MOUNTAIN陣形合計駒数
AMAGI_ALTITUDE: int = 820           # 標高820m 高地ボーナス係数ベース
AMAGI_FIELD_BONUS: float = 0.820    # 高地ボーナス係数 ×0.820
S4_Q_MIN: float = 0.75              # 四天王ゾーン下限
GRID_SIZE: int = 21                 # 天城21×21グリッド（21,000坪）
TENCHI_BASE_RANGE: int = 3          # キラール天裁 通常射程（列数）


# ── enums ─────────────────────────────────────────────────────────────────────

class MountainZone(str, Enum):
    APEX = "APEX"               # 頂点（S4四天王ゾーン）
    UPPER_SLOPE = "UPPER_SLOPE"  # 上斜面（S3）
    BASE = "BASE"               # 裾野（S1/S2）
    FIELD = "FIELD"             # 平地（S1未満）


class FikuShape(str, Enum):
    LINE = "LINE"
    CIRCLE = "CIRCLE"
    CROSS = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL = "SPIRAL"
    KNOT = "KNOT"
    MOUNTAIN = "MOUNTAIN"       # 新形状 Phase X 実装


class ExecutiveRole(str, Enum):
    CEO = "CEO"       # カメラマンJr. → CEO
    CTO = "CTO"       # N → CTO
    CMO = "CMO"       # キラール → CMO
    CFO = "CFO"       # スーパーメタル → CFO
    COO = "COO"       # ハニーバニー → COO
    ADVISOR = "ADVISOR"   # その他役職 → ADVISOR


class PpcRole(str, Enum):
    CAMERAMAN_JR = "CAMERAMAN_JR"
    N = "N"
    ACTIVIST = "ACTIVIST"
    SUPER_METAL = "SUPER_METAL"
    HONEY_BUNNY = "HONEY_BUNNY"
    KIRAL = "KIRAL"
    KIRAL_CLONE = "KIRAL_CLONE"
    SUPER_NINJA = "SUPER_NINJA"
    PHANTOM_SPY = "PHANTOM_SPY"
    MELLO = "MELLO"
    LOVE = "LOVE"


class FormationEffect(str, Enum):
    TENCHI_ALL_ROWS = "TENCHI_ALL_ROWS"       # MOUNTAIN: キラール天裁全列射程
    HIGH_ALTITUDE_BONUS = "HIGH_ALTITUDE_BONUS"  # 高地ボーナス ×0.820
    ENCIRCLE = "ENCIRCLE"                     # CIRCLE: 包囲
    TRIANGLE_COMMS = "TRIANGLE_COMMS"         # TRIANGLE: トランシーバー三角
    SPIRAL_PURSUIT = "SPIRAL_PURSUIT"          # SPIRAL: 追跡螺旋
    KNOT_INTRUSION = "KNOT_INTRUSION"         # KNOT: 乱入
    STANDARD = "STANDARD"                     # 標準


# ── shape → effect mapping ────────────────────────────────────────────────────

_SHAPE_EFFECT: dict[FikuShape, FormationEffect] = {
    FikuShape.LINE:     FormationEffect.STANDARD,
    FikuShape.CIRCLE:   FormationEffect.ENCIRCLE,
    FikuShape.CROSS:    FormationEffect.STANDARD,
    FikuShape.TRIANGLE: FormationEffect.TRIANGLE_COMMS,
    FikuShape.SPIRAL:   FormationEffect.SPIRAL_PURSUIT,
    FikuShape.KNOT:     FormationEffect.KNOT_INTRUSION,
    FikuShape.MOUNTAIN: FormationEffect.TENCHI_ALL_ROWS,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class MountainPiece:
    piece_id: str
    player_id: str
    role: PpcRole
    zone: MountainZone
    grid_x: int
    grid_y: int
    q_value: float
    is_apex: bool

    @property
    def is_s4(self) -> bool:
        return self.q_value >= S4_Q_MIN

    def to_dict(self) -> dict:
        return {
            "piece_id": self.piece_id,
            "player_id": self.player_id,
            "role": self.role.value,
            "zone": self.zone.value,
            "grid_x": self.grid_x,
            "grid_y": self.grid_y,
            "q_value": self.q_value,
            "is_apex": self.is_apex,
            "is_s4": self.is_s4,
        }


@dataclass
class ExecutiveMappingRecord:
    mapping_id: str
    ppc_role: PpcRole
    executive_role: ExecutiveRole
    player_id: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "mapping_id": self.mapping_id,
            "ppc_role": self.ppc_role.value,
            "executive_role": self.executive_role.value,
            "player_id": self.player_id,
            "tick": self.tick,
        }


@dataclass
class FormationRecord:
    formation_id: str
    shape: FikuShape
    effect: FormationEffect
    piece_count: int
    amagi_bonus: float
    active: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "formation_id": self.formation_id,
            "shape": self.shape.value,
            "effect": self.effect.value,
            "piece_count": self.piece_count,
            "amagi_bonus": self.amagi_bonus,
            "active": self.active,
            "tick": self.tick,
        }


@dataclass
class TenchiCommand:
    command_id: str
    issuer_id: str
    issuer_role: str
    target_row: int
    effective_range: int    # 通常=TENCHI_BASE_RANGE, MOUNTAIN=全列(GRID_SIZE)
    range_extended: bool    # MOUNTAIN陣形による全列拡張フラグ
    tick: int

    def to_dict(self) -> dict:
        return {
            "command_id": self.command_id,
            "issuer_id": self.issuer_id,
            "issuer_role": self.issuer_role,
            "target_row": self.target_row,
            "effective_range": self.effective_range,
            "range_extended": self.range_extended,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class FikuMountainSession:
    """FIKU_MOUNTAIN陣形/天城エグゼクティブセッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.pieces: list[MountainPiece] = []
        self.executive_mappings: list[ExecutiveMappingRecord] = []
        self.formations: list[FormationRecord] = []
        self.tenchi_commands: list[TenchiCommand] = []
        self._log: list[str] = []
        self._active_formation: Optional[FormationRecord] = None

    def place_piece(
        self,
        player_id: str,
        role: PpcRole,
        zone: MountainZone,
        grid_x: int,
        grid_y: int,
        q_value: float,
    ) -> MountainPiece:
        """駒を盤面に配置する."""
        is_apex = zone == MountainZone.APEX
        piece = MountainPiece(
            piece_id=str(uuid.uuid4()),
            player_id=player_id,
            role=role,
            zone=zone,
            grid_x=min(max(grid_x, 0), GRID_SIZE - 1),
            grid_y=min(max(grid_y, 0), GRID_SIZE - 1),
            q_value=q_value,
            is_apex=is_apex,
        )
        self.pieces.append(piece)
        self._log.append(
            f"[tick={self.tick}] PLACE {role.value} zone={zone.value} "
            f"({grid_x},{grid_y}) q={q_value:.2f} apex={is_apex}"
        )
        self.tick += 1
        return piece

    def map_executive_role(
        self,
        ppc_role: PpcRole,
        executive_role: ExecutiveRole,
        player_id: str,
    ) -> ExecutiveMappingRecord:
        """PPC役職 → 天城エグゼクティブ役職 マッピング."""
        rec = ExecutiveMappingRecord(
            mapping_id=str(uuid.uuid4()),
            ppc_role=ppc_role,
            executive_role=executive_role,
            player_id=player_id,
            tick=self.tick,
        )
        self.executive_mappings.append(rec)
        self._log.append(
            f"[tick={self.tick}] EXEC_MAP {ppc_role.value}→{executive_role.value}"
        )
        self.tick += 1
        return rec

    def activate_formation(self, shape: FikuShape) -> FormationRecord:
        """陣形を発動する."""
        effect = _SHAPE_EFFECT[shape]
        amagi_bonus = AMAGI_FIELD_BONUS if shape == FikuShape.MOUNTAIN else 0.0
        rec = FormationRecord(
            formation_id=str(uuid.uuid4()),
            shape=shape,
            effect=effect,
            piece_count=len(self.pieces),
            amagi_bonus=amagi_bonus,
            active=True,
            tick=self.tick,
        )
        self.formations.append(rec)
        self._active_formation = rec
        self._log.append(
            f"[tick={self.tick}] FORMATION {shape.value} effect={effect.value} "
            f"amagi_bonus={amagi_bonus}"
        )
        self.tick += 1
        return rec

    def issue_tenchi_command(
        self,
        issuer_id: str,
        issuer_role: str,
        target_row: int,
    ) -> TenchiCommand:
        """キラール天裁コマンドを発行する.

        MOUNTAIN陣形が有効な場合、射程が全列(GRID_SIZE)に拡張される.
        """
        mountain_active = (
            self._active_formation is not None
            and self._active_formation.shape == FikuShape.MOUNTAIN
            and self._active_formation.active
        )
        range_extended = mountain_active
        effective_range = GRID_SIZE if range_extended else TENCHI_BASE_RANGE

        cmd = TenchiCommand(
            command_id=str(uuid.uuid4()),
            issuer_id=issuer_id,
            issuer_role=issuer_role,
            target_row=target_row,
            effective_range=effective_range,
            range_extended=range_extended,
            tick=self.tick,
        )
        self.tenchi_commands.append(cmd)
        self._log.append(
            f"[tick={self.tick}] TENCHI {issuer_role} row={target_row} "
            f"range={effective_range} extended={range_extended}"
        )
        self.tick += 1
        return cmd

    def get_session_summary(self) -> dict:
        apex_pieces = [p for p in self.pieces if p.is_apex]
        base_pieces = [p for p in self.pieces if not p.is_apex]
        s4_pieces = [p for p in self.pieces if p.is_s4]
        mountain_formations = [f for f in self.formations if f.shape == FikuShape.MOUNTAIN]
        extended_commands = [c for c in self.tenchi_commands if c.range_extended]
        return {
            "total_pieces": len(self.pieces),
            "apex_pieces": len(apex_pieces),
            "base_pieces": len(base_pieces),
            "s4_zone_pieces": len(s4_pieces),
            "executive_mappings": len(self.executive_mappings),
            "formations_activated": len(self.formations),
            "mountain_formations": len(mountain_formations),
            "tenchi_commands": len(self.tenchi_commands),
            "range_extended_commands": len(extended_commands),
            "amagi_altitude": AMAGI_ALTITUDE,
            "amagi_field_bonus": AMAGI_FIELD_BONUS,
            "grid_size": GRID_SIZE,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "active_formation": (
                self._active_formation.to_dict()
                if self._active_formation else None
            ),
            "session_summary": self.get_session_summary(),
            "pieces": [p.to_dict() for p in self.pieces],
            "executive_mappings": [m.to_dict() for m in self.executive_mappings],
            "formations": [f.to_dict() for f in self.formations],
            "tenchi_commands": [c.to_dict() for c in self.tenchi_commands],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_fiku_mountain_session(
    session_id: str = "fiku-mountain-default",
) -> FikuMountainSession:
    """
    Default FIKU_MOUNTAIN陣形セッション.

    tick=0: Kiral 頂点配置 (APEX, q=0.82, S4四天王ゾーン)
    tick=1〜4: 裾野4駒配置 (N/HoneyBunny/SuperNinja/PhantomSpy, BASE/FIELD)
    tick=5〜9: エグゼクティブ役職マッピング ×5
      (CameramanJr→CEO, N→CTO, Kiral→CMO, SuperMetal→CFO, HoneyBunny→COO)
    tick=10: MOUNTAIN陣形発動 → effect=TENCHI_ALL_ROWS, amagi_bonus=0.820
    tick=11: Kiral 天裁コマンド発行 → range_extended=True (射程=21全列)
    Summary: pieces=5, apex=1, base=4, executive_mappings=5,
             mountain_formations=1, range_extended_commands=1
    """
    s = FikuMountainSession(session_id=session_id)

    # tick=0: Kiral 頂点（富士山頂 = S4ゾーン q=0.82）
    s.place_piece(
        "Player_Kiral", PpcRole.KIRAL,
        MountainZone.APEX, grid_x=10, grid_y=20, q_value=0.82,
    )

    # tick=1〜4: 裾野4駒（富士山裾野）
    s.place_piece("Player_N", PpcRole.N, MountainZone.BASE, 7, 15, 0.60)
    s.place_piece("Player_HoneyBunny", PpcRole.HONEY_BUNNY, MountainZone.BASE, 10, 15, 0.55)
    s.place_piece("Player_SuperNinja", PpcRole.SUPER_NINJA, MountainZone.BASE, 13, 15, 0.58)
    s.place_piece("Player_PhantomSpy", PpcRole.PHANTOM_SPY, MountainZone.FIELD, 10, 10, 0.30)

    # tick=5〜9: エグゼクティブ役職マッピング（天城エグゼクティブ・モード）
    s.map_executive_role(PpcRole.CAMERAMAN_JR, ExecutiveRole.CEO, "Player_CameramanJr")
    s.map_executive_role(PpcRole.N, ExecutiveRole.CTO, "Player_N")
    s.map_executive_role(PpcRole.KIRAL, ExecutiveRole.CMO, "Player_Kiral")
    s.map_executive_role(PpcRole.SUPER_METAL, ExecutiveRole.CFO, "Player_SuperMetal")
    s.map_executive_role(PpcRole.HONEY_BUNNY, ExecutiveRole.COO, "Player_HoneyBunny")

    # tick=10: MOUNTAIN陣形発動 → 天裁コマンド全列射程拡張
    s.activate_formation(FikuShape.MOUNTAIN)

    # tick=11: 天裁コマンド（MOUNTAIN発動中 → range_extended=True, 全21列）
    s.issue_tenchi_command("Player_Kiral", "KIRAL", target_row=10)

    return s
