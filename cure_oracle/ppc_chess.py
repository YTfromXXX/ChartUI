"""cure_oracle/ppc_chess.py — Physical Prompt Chess × Famidance Kit engine.

CURRENT_REV = 14 — B地点第十七画面 (Phase V)

PPC (Physical Prompt Chess) board engine integrating Famidance Kit:
  - 3 factions × 10 roles → Famidance style + DanceMove mapping
  - FIKU shape prediction (LINE/CIRCLE/CROSS/TRIANGLE/SPIRAL/KNOT)
  - .hdna BPM/scene parameter generation per board phase
  - 5v5-compatible tug-of-war HUD (Babyface vs Night Safari)

Factions
--------
  babyface     — investigator side (Cameraman Jr. / Near / activist /
                 Super Metal / Honey Bunny)
  night_safari — Kira side (Kirall / Duplicate Kirall / Super Ninja /
                 Phantom Spy)
  third_fourth — wild card (Mello & Love)

FIKU shape → board formation
----------------------------
  LINE     → 一列縦隊    (包囲網・逃走路)
  CROSS    → 十字封鎖    (緊急会議招集ポイント)
  CIRCLE   → 包囲陣形    (証拠収集ゾーン)
  TRIANGLE → 三角連携    (トランシーバー三角)
  SPIRAL   → 追跡螺旋    (身分証盗み動線)
  KNOT     → 陣営交差点  (第三陣営侵入路)

Board phase → scene / BPM
--------------------------
  opening  (turn ≤10)  → trading  / 90 BPM
  midgame  (turn ≤25)  → soccer   / 115 BPM
  chase    (turn ≤35)  → surfing  / 130 BPM
  endgame  (turn > 35) → live     / 140 BPM
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 14
SPEC_REV:    str = "1.0"

_FILES = "abcdefgh"


# ── enums ─────────────────────────────────────────────────────────────────────

class Faction(str, Enum):
    BABYFACE     = "babyface"
    NIGHT_SAFARI = "night_safari"
    THIRD_FOURTH = "third_fourth"


class RoleId(str, Enum):
    CAMERAMAN_JR      = "cameraman_jr"
    NEAR              = "near"
    ACTIVIST          = "activist"
    SUPER_METAL       = "super_metal"
    HONEY_BUNNY       = "honey_bunny"
    KIRALL            = "kirall"
    DUPLICATE_KIRALL  = "duplicate_kirall"
    SUPER_NINJA       = "super_ninja"
    PHANTOM_SPY       = "phantom_spy"
    MELLO_LOVE        = "mello_love"


class FikuShape(str, Enum):
    LINE     = "LINE"
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL   = "SPIRAL"
    KNOT     = "KNOT"


class BoardPhase(str, Enum):
    OPENING = "opening"   # turns  0–10
    MIDGAME = "midgame"   # turns 11–25
    CHASE   = "chase"     # turns 26–35
    ENDGAME = "endgame"   # turns 36+


# ── role registry ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RoleSpec:
    role_id:      RoleId
    faction:      Faction
    motif_char:   str
    dance_style:  str    # tutting / isolation / flow / power / freezing / breakdance
    motion_class: str    # peak / steady / build
    step_pattern: tuple[str, ...]
    abilities:    tuple[str, ...]
    energy_level: float  # 0.0–1.0


_ROLE_SPECS: dict[RoleId, RoleSpec] = {
    RoleId.CAMERAMAN_JR: RoleSpec(
        RoleId.CAMERAMAN_JR, Faction.BABYFACE, "カメラマンJr.",
        "tutting", "peak",
        ("survey", "command", "frame"),
        ("command_card", "surveillance_camera", "investigation_lead"),
        0.85,
    ),
    RoleId.NEAR: RoleSpec(
        RoleId.NEAR, Faction.BABYFACE, "ニア",
        "tutting", "steady",
        ("analyze", "deduce", "conclude"),
        ("spk_tail", "dollar_confusion"),
        0.78,
    ),
    RoleId.ACTIVIST: RoleSpec(
        RoleId.ACTIVIST, Faction.BABYFACE, "activist",
        "isolation", "build",
        ("shadow", "monitor", "report"),
        ("transceiver_link", "identity_known_to_cameraman"),
        0.72,
    ),
    RoleId.SUPER_METAL: RoleSpec(
        RoleId.SUPER_METAL, Faction.BABYFACE, "スーパーメタル",
        "isolation", "peak",
        ("guard", "interrupt", "rally"),
        ("emergency_meeting_1x",),
        0.90,
    ),
    RoleId.HONEY_BUNNY: RoleSpec(
        RoleId.HONEY_BUNNY, Faction.BABYFACE, "ハニーバニー",
        "flow", "build",
        ("gather", "follow", "collect"),
        ("task_evidence", "investigation_progress"),
        0.65,
    ),
    RoleId.KIRALL: RoleSpec(
        RoleId.KIRALL, Faction.NIGHT_SAFARI, "キラール",
        "power", "peak",
        ("judge", "execute", "condemn"),
        ("stolen_id_judgment", "notebook_transfer"),
        0.95,
    ),
    RoleId.DUPLICATE_KIRALL: RoleSpec(
        RoleId.DUPLICATE_KIRALL, Faction.NIGHT_SAFARI, "複製キラール",
        "power", "steady",
        ("infiltrate", "convert", "control"),
        ("meeting_convert",),
        0.88,
    ),
    RoleId.SUPER_NINJA: RoleSpec(
        RoleId.SUPER_NINJA, Faction.NIGHT_SAFARI, "スーパーニンジャ",
        "freezing", "build",
        ("stalk", "steal", "vanish"),
        ("id_theft", "transceiver_kira"),
        0.80,
    ),
    RoleId.PHANTOM_SPY: RoleSpec(
        RoleId.PHANTOM_SPY, Faction.NIGHT_SAFARI, "怪盗スパイ/将軍",
        "freezing", "steady",
        ("deceive", "distract", "escape"),
        ("id_seizure", "info_disruption"),
        0.75,
    ),
    RoleId.MELLO_LOVE: RoleSpec(
        RoleId.MELLO_LOVE, Faction.THIRD_FOURTH, "メロ＆ラブ",
        "breakdance", "peak",
        ("ambush", "disrupt", "escape"),
        ("gun_assault", "meeting_manipulation"),
        0.92,
    ),
}

_PHASE_CONFIG: dict[BoardPhase, tuple[str, int]] = {
    BoardPhase.OPENING: ("trading",  90),
    BoardPhase.MIDGAME: ("soccer",  115),
    BoardPhase.CHASE:   ("surfing", 130),
    BoardPhase.ENDGAME: ("live",    140),
}

_FIKU_DESCRIPTION: dict[FikuShape, str] = {
    FikuShape.LINE:     "一列縦隊 — 包囲網・逃走路",
    FikuShape.CROSS:    "十字封鎖 — 緊急会議招集ポイント",
    FikuShape.CIRCLE:   "包囲陣形 — 証拠収集ゾーン",
    FikuShape.TRIANGLE: "三角連携 — トランシーバー三角",
    FikuShape.SPIRAL:   "追跡螺旋 — 身分証盗み動線",
    FikuShape.KNOT:     "陣営交差点 — 第三陣営侵入路",
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PpcPiece:
    """One piece on the PPC board."""
    role_id:     RoleId
    file_idx:    int        # 0–7  (a–h)
    rank_idx:    int        # 0–7  (ranks 1–8)
    is_captured: bool = False
    custom_name: str  = ""

    @property
    def faction(self) -> Faction:
        return _ROLE_SPECS[self.role_id].faction

    @property
    def position_value(self) -> int:
        """Heuristic position score (centre control + advancement)."""
        fi, ri = self.file_idx, self.rank_idx
        centre_bonus = max(0, 2 - abs(fi - 3) - abs(ri - 3))
        if self.faction == Faction.BABYFACE:
            advance = ri                  # higher rank = deeper infiltration
        elif self.faction == Faction.NIGHT_SAFARI:
            advance = 7 - ri              # lower rank = deeper infiltration
        else:                             # THIRD_FOURTH: chaotic middle
            advance = 3 - abs(ri - 3)
        return int(centre_bonus) + max(0, advance)

    def to_dict(self) -> dict:
        spec = _ROLE_SPECS[self.role_id]
        return {
            "role_id":        self.role_id.value,
            "faction":        self.faction.value,
            "motif_char":     spec.motif_char,
            "file":           _FILES[self.file_idx],
            "rank":           self.rank_idx + 1,
            "position":       f"{_FILES[self.file_idx]}{self.rank_idx + 1}",
            "position_value": self.position_value,
            "is_captured":    self.is_captured,
            "display_name":   self.custom_name or spec.motif_char,
        }


@dataclass
class PpcSimResult:
    """Full simulation output for one PPC board state."""
    spec_rev:         str
    rev:              int
    phase:            str
    scene:            str
    bpm:              int
    fiku_shape:       str
    fiku_description: str
    pieces:           list[dict]
    faction_scores:   dict[str, float]
    tug_of_war_pct:   dict[str, float]
    dance_moves:      list[dict]
    compact_hud:      str
    hdna_params:      dict

    def to_dict(self) -> dict:
        return {
            "spec_rev":         self.spec_rev,
            "rev":              self.rev,
            "phase":            self.phase,
            "scene":            self.scene,
            "bpm":              self.bpm,
            "fiku_shape":       self.fiku_shape,
            "fiku_description": self.fiku_description,
            "pieces":           self.pieces,
            "faction_scores":   self.faction_scores,
            "tug_of_war_pct":   self.tug_of_war_pct,
            "dance_moves":      self.dance_moves,
            "compact_hud":      self.compact_hud,
            "hdna_params":      self.hdna_params,
        }


# ── helpers ───────────────────────────────────────────────────────────────────

def get_board_phase(turn_count: int) -> BoardPhase:
    if turn_count <= 10:
        return BoardPhase.OPENING
    if turn_count <= 25:
        return BoardPhase.MIDGAME
    if turn_count <= 35:
        return BoardPhase.CHASE
    return BoardPhase.ENDGAME


def predict_fiku_shape(pieces: list[PpcPiece]) -> FikuShape:
    """Predict FIKU formation shape from active piece positions on the board."""
    active = [p for p in pieces if not p.is_captured]
    if len(active) < 2:
        return FikuShape.KNOT

    positions = [(p.file_idx, p.rank_idx) for p in active]
    files = [pos[0] for pos in positions]
    ranks = [pos[1] for pos in positions]

    file_range = max(files) - min(files)
    rank_range = max(ranks) - min(ranks)

    # LINE: narrow extent in one dimension
    if file_range <= 1 or rank_range <= 1:
        return FikuShape.LINE

    cx = sum(files) / len(files)
    cy = sum(ranks) / len(ranks)

    # CROSS: pieces occupy all four quadrants around the centroid
    quads = {(int(f >= cx), int(r >= cy)) for f, r in positions}
    if len(quads) == 4 and len(active) >= 4:
        return FikuShape.CROSS

    # TRIANGLE: exactly 3 active pieces
    if len(active) == 3:
        return FikuShape.TRIANGLE

    # CIRCLE: low coefficient of variation in distances from centroid
    distances = [math.sqrt((f - cx) ** 2 + (r - cy) ** 2) for f, r in positions]
    mean_d = sum(distances) / len(distances)
    if mean_d > 0:
        cv = sum(abs(d - mean_d) for d in distances) / len(distances) / mean_d
        if cv < 0.35:
            return FikuShape.CIRCLE

    # SPIRAL: when sorted by angle, distances increase monotonically ≥ 60 %
    if len(active) >= 4:
        angles  = [math.atan2(r - cy, f - cx) for f, r in positions]
        ordered = sorted(zip(angles, distances))
        d_seq   = [d for _, d in ordered]
        inc = sum(1 for i in range(len(d_seq) - 1) if d_seq[i + 1] > d_seq[i])
        if inc >= len(d_seq) * 0.6:
            return FikuShape.SPIRAL

    return FikuShape.KNOT


def get_role_dance_move(role_id: RoleId, bpm: int) -> dict:
    """Return a DanceMove-compatible dict for a given role."""
    spec = _ROLE_SPECS[role_id]
    return {
        "role_id":        role_id.value,
        "move_name":      f"{spec.dance_style}_{role_id.value}",
        "motion_class":   spec.motion_class,
        "style":          spec.dance_style,
        "step_pattern":   list(spec.step_pattern),
        "bpm_sync":       bpm,
        "energy_level":   spec.energy_level,
        "mirror_hint":    spec.faction == Faction.NIGHT_SAFARI,
        "hint_str":       f"[ppc:{role_id.value}:{bpm}]",
        "abilities":      list(spec.abilities),
    }


def _compute_scores(pieces: list[PpcPiece]) -> tuple[dict[str, float], dict[str, float]]:
    scores: dict[str, float] = {f.value: 0.0 for f in Faction}
    for p in pieces:
        if not p.is_captured:
            scores[p.faction.value] += p.position_value

    bf = scores[Faction.BABYFACE.value]
    ns = scores[Faction.NIGHT_SAFARI.value]
    total = bf + ns
    if total > 0:
        tug = {
            "babyface":     round(100.0 * bf / total, 1),
            "night_safari": round(100.0 * ns / total, 1),
        }
    else:
        tug = {"babyface": 50.0, "night_safari": 50.0}
    return scores, tug


def _render_hud(
    pieces: list[PpcPiece],
    phase: BoardPhase,
    tug: dict[str, float],
    fiku: FikuShape,
) -> str:
    bf = sum(1 for p in pieces if p.faction == Faction.BABYFACE     and not p.is_captured)
    ns = sum(1 for p in pieces if p.faction == Faction.NIGHT_SAFARI and not p.is_captured)
    t3 = sum(1 for p in pieces if p.faction == Faction.THIRD_FOURTH and not p.is_captured)

    W = 32  # inner width (between ║ chars)
    gauge_w = 18
    bf_len  = round(tug["babyface"] / 100 * gauge_w)
    ns_len  = gauge_w - bf_len
    gauge   = "█" * bf_len + "░" * ns_len

    def row(text: str) -> str:
        return f"║ {text:<{W - 2}} ║"

    lines = [
        "╔" + "═" * W + "╗",
        row("PPC CHESS × FAMIDANCE KIT"),
        row(f"PHASE: {phase.value.upper():<10}  FIKU: {fiku.value}"),
        "╠" + "═" * W + "╣",
        row(f"BABYFACE    [{bf:>2}p]  {tug['babyface']:>5.1f}%"),
        row(f"[{gauge}]"),
        row(f"NIGHT_SAFARI[{ns:>2}p]  {tug['night_safari']:>5.1f}%"),
        "╠" + "═" * W + "╣",
        row(f"THIRD_FOURTH[{t3:>2}p]  (wildcard)"),
        "╚" + "═" * W + "╝",
    ]
    return "\n".join(lines)


# ── public API ────────────────────────────────────────────────────────────────

def simulate_board(
    pieces: list[PpcPiece],
    turn_count: int = 0,
) -> PpcSimResult:
    """Simulate one PPC board state and return a full Famidance Kit result."""
    phase        = get_board_phase(turn_count)
    scene, bpm   = _PHASE_CONFIG[phase]
    fiku         = predict_fiku_shape(pieces)
    scores, tug  = _compute_scores(pieces)
    dance_moves  = [
        get_role_dance_move(p.role_id, bpm)
        for p in pieces
        if not p.is_captured
    ]
    hud = _render_hud(pieces, phase, tug, fiku)

    return PpcSimResult(
        spec_rev         = SPEC_REV,
        rev              = CURRENT_REV,
        phase            = phase.value,
        scene            = scene,
        bpm              = bpm,
        fiku_shape       = fiku.value,
        fiku_description = _FIKU_DESCRIPTION[fiku],
        pieces           = [p.to_dict() for p in pieces],
        faction_scores   = {k: round(v, 1) for k, v in scores.items()},
        tug_of_war_pct   = tug,
        dance_moves      = dance_moves,
        compact_hud      = hud,
        hdna_params      = {
            "scene":            scene,
            "bpm_hint":         bpm,
            "fiku_shape":       fiku.value,
            "turn":             turn_count,
            "babyface_score":   round(scores[Faction.BABYFACE.value],     1),
            "night_safari_score": round(scores[Faction.NIGHT_SAFARI.value], 1),
        },
    )


def canonical_board(
    babyface_roles:    list[RoleId] | None = None,
    night_safari_roles: list[RoleId] | None = None,
    include_third: bool = True,
) -> list[PpcPiece]:
    """Build a canonical opening-position PPC board.

    Babyface pieces start on ranks 1–2 (rank_idx 0–1).
    Night Safari pieces start on ranks 7–8 (rank_idx 6–7).
    Third faction starts at centre (d4 = file_idx 3, rank_idx 3).
    """
    bf_roles = babyface_roles or [
        RoleId.CAMERAMAN_JR, RoleId.NEAR, RoleId.ACTIVIST,
        RoleId.SUPER_METAL, RoleId.HONEY_BUNNY,
    ]
    ns_roles = night_safari_roles or [
        RoleId.KIRALL, RoleId.DUPLICATE_KIRALL,
        RoleId.SUPER_NINJA, RoleId.PHANTOM_SPY,
    ]

    pieces: list[PpcPiece] = []

    # Babyface leaders on rank 1, pawns on rank 2
    for i, r in enumerate(bf_roles):
        rank = 0 if i == 0 else 1
        pieces.append(PpcPiece(r, file_idx=min(i + 1, 7), rank_idx=rank))

    # Night Safari leaders on rank 8, pawns on rank 7
    for i, r in enumerate(ns_roles):
        rank = 7 if i == 0 else 6
        pieces.append(PpcPiece(r, file_idx=min(i + 1, 7), rank_idx=rank))

    if include_third:
        pieces.append(PpcPiece(RoleId.MELLO_LOVE, file_idx=3, rank_idx=3))

    return pieces


def parse_role_list(raw: str) -> list[RoleId]:
    """Parse a comma-separated role-id string into a list of RoleIds."""
    valid = {r.value for r in RoleId}
    result: list[RoleId] = []
    for token in raw.split(","):
        t = token.strip().lower()
        if t in valid:
            result.append(RoleId(t))
    return result
