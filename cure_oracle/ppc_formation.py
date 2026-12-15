"""cure_oracle/ppc_formation.py — PPC Board Formation Engine.

cure-{era}-r23 — B地点第二十六画面 (Phase AE)

FIKU形状 → PPC盤面陣形シミュレーター
  21×21グリッド (天城 69,300㎡ / 21,000坪 → 21×21 = 441セル)
  AMAGI_SEED = 1968 (天城設立年)
  MAX_PLAYERS = 80  (天城宿泊室数)
  5v5 テンションゲージ: ベビーフェイス陣営 vs ナイトサファリ陣営
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 23
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

GRID_SIDE: int   = 21          # 天城 21,000坪 → 21×21
MAX_PLAYERS: int = 80          # 天城宿泊室数
AMAGI_SEED: int  = 1968        # 天城設立年（乱数シード候補）
TENSION_MAX: float = 100.0

# minimum slots to consider a formation complete per shape
_SHAPE_MIN_SLOTS: dict[str, int] = {
    "LINE":     3,
    "CIRCLE":   4,
    "CROSS":    5,
    "TRIANGLE": 3,
    "SPIRAL":   4,
    "KNOT":     4,
    "MOUNTAIN": 5,   # 頂点1 + 裾野4
}

# ── enums ─────────────────────────────────────────────────────────────────────

class FikuShape(str, Enum):
    LINE     = "LINE"
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL   = "SPIRAL"
    KNOT     = "KNOT"
    MOUNTAIN = "MOUNTAIN"


class TeamSide(str, Enum):
    BABYFACE     = "BABYFACE"       # ベビーフェイス陣営
    NIGHT_SAFARI = "NIGHT_SAFARI"   # ナイトサファリ陣営
    THIRD_PARTY  = "THIRD_PARTY"    # 第三陣営 / 第四陣営


class FormationEffect(str, Enum):
    NONE          = "NONE"
    ENCIRCLEMENT  = "ENCIRCLEMENT"   # CIRCLE → 包囲陣形
    CHECKPOINT    = "CHECKPOINT"     # CROSS  → 十字封鎖
    CHASE         = "CHASE"          # SPIRAL → 追跡螺旋
    TRIANGLE_LINK = "TRIANGLE_LINK"  # TRIANGLE → トランシーバー三角
    SUMMIT        = "SUMMIT"         # MOUNTAIN → 天裁射程全列
    INTRUSION     = "INTRUSION"      # KNOT → 陣営交差点


_SHAPE_EFFECT: dict[FikuShape, FormationEffect] = {
    FikuShape.LINE:     FormationEffect.NONE,
    FikuShape.CIRCLE:   FormationEffect.ENCIRCLEMENT,
    FikuShape.CROSS:    FormationEffect.CHECKPOINT,
    FikuShape.TRIANGLE: FormationEffect.TRIANGLE_LINK,
    FikuShape.SPIRAL:   FormationEffect.CHASE,
    FikuShape.KNOT:     FormationEffect.INTRUSION,
    FikuShape.MOUNTAIN: FormationEffect.SUMMIT,
}

# tension delta per complete formation, by team
_TENSION_DELTA: dict[FikuShape, float] = {
    FikuShape.LINE:     5.0,
    FikuShape.CIRCLE:   8.0,
    FikuShape.CROSS:    7.0,
    FikuShape.TRIANGLE: 10.0,
    FikuShape.SPIRAL:   9.0,
    FikuShape.KNOT:     6.0,
    FikuShape.MOUNTAIN: 15.0,   # 天裁 — highest impact
}

# ── GridCoord ─────────────────────────────────────────────────────────────────

@dataclass
class GridCoord:
    col: int   # 0–20
    row: int   # 0–20

    def __post_init__(self) -> None:
        if not (0 <= self.col < GRID_SIDE and 0 <= self.row < GRID_SIDE):
            raise ValueError(
                f"GridCoord({self.col},{self.row}) out of range 0–{GRID_SIDE - 1}"
            )

    def distance_to(self, other: GridCoord) -> float:
        return ((self.col - other.col) ** 2 + (self.row - other.row) ** 2) ** 0.5

    def to_dict(self) -> dict:
        return {"col": self.col, "row": self.row}


# ── FormationSlot ─────────────────────────────────────────────────────────────

@dataclass
class FormationSlot:
    player_id:          str
    ppc_role:           str
    team:               TeamSide
    coord:              GridCoord
    shape_contribution: float = 1.0    # weight of this slot in the formation

    def to_dict(self) -> dict:
        return {
            "player_id":          self.player_id,
            "ppc_role":           self.ppc_role,
            "team":               self.team.value,
            "coord":              self.coord.to_dict(),
            "shape_contribution": round(self.shape_contribution, 4),
        }


# ── FikuFormation ─────────────────────────────────────────────────────────────

@dataclass
class FikuFormation:
    formation_id: str
    shape:        FikuShape
    slots:        list[FormationSlot] = field(default_factory=list)
    tick_applied: int                 = 0
    notes:        str                 = ""

    @property
    def effect(self) -> FormationEffect:
        return _SHAPE_EFFECT[self.shape]

    def center_coord(self) -> Optional[GridCoord]:
        if not self.slots:
            return None
        avg_col = sum(s.coord.col for s in self.slots) / len(self.slots)
        avg_row = sum(s.coord.row for s in self.slots) / len(self.slots)
        return GridCoord(
            col=min(GRID_SIDE - 1, max(0, round(avg_col))),
            row=min(GRID_SIDE - 1, max(0, round(avg_row))),
        )

    def is_complete(self) -> bool:
        min_slots = _SHAPE_MIN_SLOTS.get(self.shape.value, 3)
        return len(self.slots) >= min_slots

    def team_sides(self) -> set[TeamSide]:
        return {s.team for s in self.slots}

    def tension_delta(self) -> float:
        if not self.is_complete():
            return 0.0
        return _TENSION_DELTA.get(self.shape, 5.0)

    def to_dict(self) -> dict:
        center = self.center_coord()
        return {
            "formation_id": self.formation_id,
            "shape":        self.shape.value,
            "effect":       self.effect.value,
            "slot_count":   len(self.slots),
            "is_complete":  self.is_complete(),
            "tick_applied": self.tick_applied,
            "center":       center.to_dict() if center else None,
            "tension_delta": round(self.tension_delta(), 4),
            "team_sides":   [t.value for t in sorted(self.team_sides(), key=lambda t: t.value)],
            "notes":        self.notes,
            "slots":        [s.to_dict() for s in self.slots],
        }


# ── TensionGauge ──────────────────────────────────────────────────────────────

@dataclass
class TensionGauge:
    babyface_score:     float = 0.0
    night_safari_score: float = 0.0
    third_party_score:  float = 0.0

    def update(self, side: TeamSide, delta: float) -> None:
        if side == TeamSide.BABYFACE:
            self.babyface_score = min(TENSION_MAX, self.babyface_score + delta)
        elif side == TeamSide.NIGHT_SAFARI:
            self.night_safari_score = min(TENSION_MAX, self.night_safari_score + delta)
        else:
            self.third_party_score = min(TENSION_MAX, self.third_party_score + delta)

    def total(self) -> float:
        return self.babyface_score + self.night_safari_score + self.third_party_score

    def progress(self, side: TeamSide) -> float:
        t = self.total()
        if t == 0.0:
            return 0.0
        if side == TeamSide.BABYFACE:
            return self.babyface_score / t
        if side == TeamSide.NIGHT_SAFARI:
            return self.night_safari_score / t
        return self.third_party_score / t

    def is_leading(self, side: TeamSide) -> bool:
        scores = {
            TeamSide.BABYFACE:     self.babyface_score,
            TeamSide.NIGHT_SAFARI: self.night_safari_score,
            TeamSide.THIRD_PARTY:  self.third_party_score,
        }
        max_score = max(scores.values())
        return scores[side] == max_score and max_score > 0.0

    def to_dict(self) -> dict:
        return {
            "babyface_score":     round(self.babyface_score, 4),
            "night_safari_score": round(self.night_safari_score, 4),
            "third_party_score":  round(self.third_party_score, 4),
            "total":              round(self.total(), 4),
            "babyface_progress":  round(self.progress(TeamSide.BABYFACE), 4),
            "night_safari_progress": round(self.progress(TeamSide.NIGHT_SAFARI), 4),
            "babyface_leading":   self.is_leading(TeamSide.BABYFACE),
        }


# ── PPCFormationSession ───────────────────────────────────────────────────────

@dataclass
class PPCFormationSession:
    session_id:  str
    formations:  list[FikuFormation]  = field(default_factory=list)
    tension:     TensionGauge         = field(default_factory=TensionGauge)
    tick:        int                  = 0
    rng_seed:    int                  = AMAGI_SEED
    formation_log: list[str]          = field(default_factory=list)

    def place_formation(
        self,
        shape: FikuShape,
        slots: list[FormationSlot],
        notes: str = "",
    ) -> FikuFormation:
        fid = hashlib.sha256(
            f"{self.session_id}:{shape.value}:{self.tick}:{len(self.formations)}".encode()
        ).hexdigest()[:8]
        f = FikuFormation(
            formation_id=fid,
            shape=shape,
            slots=slots,
            tick_applied=self.tick,
            notes=notes,
        )
        self.formations.append(f)
        # update tension by majority team in formation
        if f.is_complete() and f.slots:
            team_counts: dict[TeamSide, int] = {}
            for s in f.slots:
                team_counts[s.team] = team_counts.get(s.team, 0) + 1
            dominant = max(team_counts, key=lambda t: team_counts[t])
            self.tension.update(dominant, f.tension_delta())
        self.formation_log.append(
            f"[formation] {shape.value}/{fid} placed @tick{self.tick} "
            f"complete={f.is_complete()} effect={f.effect.value}"
        )
        return f

    def advance_tick(self) -> int:
        self.tick += 1
        self.formation_log.append(f"[tick] → {self.tick}")
        return self.tick

    def get_formation_summary(self) -> dict:
        complete = sum(1 for f in self.formations if f.is_complete())
        shapes_used = {f.shape.value for f in self.formations}
        mountain_present = FikuShape.MOUNTAIN.value in shapes_used
        return {
            "total_formations":    len(self.formations),
            "complete_formations": complete,
            "shapes_used":         sorted(shapes_used),
            "mountain_present":    mountain_present,
            "grid_side":           GRID_SIDE,
            "grid_cells":          GRID_SIDE * GRID_SIDE,
            "amagi_seed":          self.rng_seed,
            "max_players":         MAX_PLAYERS,
            "tension":             self.tension.to_dict(),
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev":        SPEC_REV,
            "rev":             CURRENT_REV,
            "session_id":      self.session_id,
            "tick":            self.tick,
            "formation_summary": self.get_formation_summary(),
            "formations":      [f.to_dict() for f in self.formations],
            "formation_log":   self.formation_log,
        }


# ── factory helpers ───────────────────────────────────────────────────────────

def _slot(player_id: str, role: str, team: TeamSide, col: int, row: int,
          contrib: float = 1.0) -> FormationSlot:
    return FormationSlot(
        player_id=player_id,
        ppc_role=role,
        team=team,
        coord=GridCoord(col=col, row=row),
        shape_contribution=contrib,
    )


# ── factory ───────────────────────────────────────────────────────────────────

def default_formation_session(session_id: str = "formation-default") -> PPCFormationSession:
    s = PPCFormationSession(session_id=session_id, rng_seed=AMAGI_SEED)

    # ── tick 1: TRIANGLE (N + activist + CameramanJr.) ──────────────────────
    # トランシーバー三角 — ベビーフェイス陣営
    s.tick = 1
    triangle_slots = [
        _slot("Player_CameramanJr", "L",        TeamSide.BABYFACE,  5, 10),
        _slot("Player_N",           "N",        TeamSide.BABYFACE,  10,  5),
        _slot("Player_Activist",    "ACTIVIST", TeamSide.BABYFACE,  10, 15),
    ]
    s.place_formation(
        FikuShape.TRIANGLE, triangle_slots,
        notes="N + activist + CameramanJr. トランシーバー三角"
    )

    # ── tick 2: LINE (キラール escape route) ───────────────────────────────
    # 一列縦隊 — ナイトサファリ陣営
    s.tick = 2
    line_slots = [
        _slot("Player_Kiral",       "KIRAL",        TeamSide.NIGHT_SAFARI, 15,  5),
        _slot("Player_SuperNinja",  "SUPER_NINJA",  TeamSide.NIGHT_SAFARI, 15, 10),
        _slot("Player_Spy",         "GHOST_SPY",    TeamSide.NIGHT_SAFARI, 15, 15),
    ]
    s.place_formation(
        FikuShape.LINE, line_slots,
        notes="キラール逃走路 — 一列縦隊"
    )

    # ── tick 3: MOUNTAIN (Kiral 天裁 — 頂点1駒 + 裾野4駒) ──────────────────
    # FIKU MOUNTAIN: センター高地 S4 (q ≥ 0.75) → 天裁射程全列
    s.tick = 3
    mountain_slots = [
        # 頂点 (peak — S4 zone col=10 center, top of grid)
        _slot("Player_Kiral",       "KIRAL",         TeamSide.NIGHT_SAFARI, 10,  0, contrib=2.0),
        # 裾野4駒 (base)
        _slot("Player_CloneKiral",  "CLONE_KIRAL",   TeamSide.NIGHT_SAFARI,  7,  4),
        _slot("Player_SuperNinja",  "SUPER_NINJA",   TeamSide.NIGHT_SAFARI, 10,  5),
        _slot("Player_Spy",         "GHOST_SPY",     TeamSide.NIGHT_SAFARI, 13,  4),
        _slot("Player_XKiral",      "X_KIRAL",       TeamSide.NIGHT_SAFARI, 10,  7),
    ]
    s.place_formation(
        FikuShape.MOUNTAIN, mountain_slots,
        notes="天裁コマンド — FIKU MOUNTAIN (頂点1 + 裾野4) 射程全列拡張"
    )

    # ── tick 4: CROSS (スーパーメタル 緊急会議招集) ──────────────────────────
    s.tick = 4
    cross_slots = [
        _slot("Player_SuperMetal",  "SUPER_METAL", TeamSide.BABYFACE,  10, 10, contrib=1.5),
        _slot("Player_HoneyBunny",  "HONEY_BUNNY", TeamSide.BABYFACE,  10,  8),
        _slot("Player_HoneyBunny2", "HONEY_BUNNY", TeamSide.BABYFACE,  10, 12),
        _slot("Player_Activist",    "ACTIVIST",    TeamSide.BABYFACE,   8, 10),
        _slot("Player_N",           "N",           TeamSide.BABYFACE,  12, 10),
    ]
    s.place_formation(
        FikuShape.CROSS, cross_slots,
        notes="スーパーメタル 緊急会議招集ポイント — CROSS十字封鎖"
    )

    s.formation_log.append(
        f"[init] formation session ready — {len(s.formations)} formations, "
        f"babyface_leading={s.tension.is_leading(TeamSide.BABYFACE)}, "
        f"tension_total={s.tension.total():.1f}"
    )
    return s
