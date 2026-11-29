"""cure_oracle/famidance_kit.py — Famidance Kit: AnimHint + DanceMove + 5v5 HUD.

cure-{era}-r18 — B地点第二十一画面 (Phase Z)

PPC × Famidance Kit integration:
  - AnimHint: scene (trading/soccer/live) × role × FIKU shape → BPM-driven hint
  - DanceMove: style (tutting/isolation/flow/power/freezing/breakdance) × duration_beats
  - FikuHud5v5: BabyFace vs NightSafari tag-of-war gauge
  - BPM phases: OPENING(90) → MIDGAME(115) → FINALE(140)
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 18
SPEC_REV: str = f"cure-{{era}}-r{CURRENT_REV}"

BPM_OPENING: int = 90
BPM_MIDGAME: int = 115
BPM_FINALE: int = 140

TEAM_SIZE: int = 5          # 5v5 HUD

PHI: float = (1 + 5 ** 0.5) / 2
MENTE_CONST: float = PHI * (2 ** 0.5)   # ≈ 2.2882

# ── enums ─────────────────────────────────────────────────────────────────────

class DanceStyle(str, Enum):
    TUTTING     = "tutting"       # ベビーフェイス リーダー
    ISOLATION   = "isolation"     # ベビーフェイス 工作員
    FLOW        = "flow"          # ベビーフェイス 基本
    POWER       = "power"         # ナイトサファリ キラール
    FREEZING    = "freezing"      # ナイトサファリ 工作員
    BREAKDANCE  = "breakdance"    # 第三陣営


class AnimScene(str, Enum):
    TRADING = "trading"   # 捜査フェイズ
    SOCCER  = "soccer"    # 追跡フェイズ
    LIVE    = "live"      # 決着フェイズ


class HudPhase(str, Enum):
    OPENING  = "OPENING"    # BPM 90
    MIDGAME  = "MIDGAME"    # BPM 115
    FINALE   = "FINALE"     # BPM 140


class FikuShape(str, Enum):
    LINE     = "LINE"
    CIRCLE   = "CIRCLE"
    CROSS    = "CROSS"
    TRIANGLE = "TRIANGLE"
    SPIRAL   = "SPIRAL"
    KNOT     = "KNOT"
    MOUNTAIN = "MOUNTAIN"


class Team(str, Enum):
    BABYFACE     = "BABYFACE"
    NIGHTSAFARI  = "NIGHTSAFARI"
    THIRD        = "THIRD"


# ── role → style mapping ──────────────────────────────────────────────────────

_ROLE_STYLE: dict[str, DanceStyle] = {
    "L":            DanceStyle.TUTTING,
    "N":            DanceStyle.TUTTING,
    "ACTIVIST":     DanceStyle.ISOLATION,
    "SUPER_METAL":  DanceStyle.ISOLATION,
    "HONEY_BUNNY":  DanceStyle.FLOW,
    "KIRAL":        DanceStyle.POWER,
    "CLONE_KIRAL":  DanceStyle.POWER,
    "SUPER_NINJA":  DanceStyle.FREEZING,
    "SPY":          DanceStyle.FREEZING,
    "MELLO":        DanceStyle.BREAKDANCE,
    "LOVE":         DanceStyle.BREAKDANCE,
}

_ROLE_TEAM: dict[str, Team] = {
    "L":            Team.BABYFACE,
    "N":            Team.BABYFACE,
    "ACTIVIST":     Team.BABYFACE,
    "SUPER_METAL":  Team.BABYFACE,
    "HONEY_BUNNY":  Team.BABYFACE,
    "KIRAL":        Team.NIGHTSAFARI,
    "CLONE_KIRAL":  Team.NIGHTSAFARI,
    "SUPER_NINJA":  Team.NIGHTSAFARI,
    "SPY":          Team.NIGHTSAFARI,
    "MELLO":        Team.THIRD,
    "LOVE":         Team.THIRD,
}

_PHASE_BPM: dict[HudPhase, int] = {
    HudPhase.OPENING: BPM_OPENING,
    HudPhase.MIDGAME: BPM_MIDGAME,
    HudPhase.FINALE:  BPM_FINALE,
}

_SCENE_PHASE: dict[AnimScene, HudPhase] = {
    AnimScene.TRADING: HudPhase.OPENING,
    AnimScene.SOCCER:  HudPhase.MIDGAME,
    AnimScene.LIVE:    HudPhase.FINALE,
}

# ── style → fiku shape affinity ───────────────────────────────────────────────

_STYLE_SHAPE: dict[DanceStyle, FikuShape] = {
    DanceStyle.TUTTING:    FikuShape.TRIANGLE,
    DanceStyle.ISOLATION:  FikuShape.SPIRAL,
    DanceStyle.FLOW:       FikuShape.CIRCLE,
    DanceStyle.POWER:      FikuShape.MOUNTAIN,
    DanceStyle.FREEZING:   FikuShape.CROSS,
    DanceStyle.BREAKDANCE: FikuShape.KNOT,
}


def role_to_style(ppc_role: str) -> DanceStyle:
    return _ROLE_STYLE.get(ppc_role.upper(), DanceStyle.FLOW)


def role_to_team(ppc_role: str) -> Team:
    return _ROLE_TEAM.get(ppc_role.upper(), Team.BABYFACE)


def phase_bpm(phase: HudPhase) -> int:
    return _PHASE_BPM[phase]


# ── AnimHint ──────────────────────────────────────────────────────────────────

@dataclass
class AnimHint:
    hint_id:    str
    scene:      AnimScene
    role:       str
    style:      DanceStyle
    fiku_shape: FikuShape
    bpm:        int
    phase:      HudPhase
    description: str = ""

    @property
    def beats_per_bar(self) -> float:
        return 60.0 / self.bpm * 4

    def to_hint_dict(self) -> dict:
        return {
            "hint_id":      self.hint_id,
            "scene":        self.scene.value,
            "role":         self.role,
            "style":        self.style.value,
            "fiku_shape":   self.fiku_shape.value,
            "bpm":          self.bpm,
            "phase":        self.phase.value,
            "beats_per_bar": round(self.beats_per_bar, 4),
            "description":  self.description,
        }


def build_anim_hint(role: str, scene: AnimScene, hint_id: str = "") -> AnimHint:
    style = role_to_style(role)
    phase = _SCENE_PHASE[scene]
    bpm   = phase_bpm(phase)
    shape = _STYLE_SHAPE[style]
    if not hint_id:
        hint_id = hashlib.sha256(f"{role}:{scene.value}".encode()).hexdigest()[:8]
    desc = f"{style.value} × {shape.value} @ BPM {bpm} ({scene.value})"
    return AnimHint(
        hint_id=hint_id,
        scene=scene,
        role=role,
        style=style,
        fiku_shape=shape,
        bpm=bpm,
        phase=phase,
        description=desc,
    )


# ── DanceMove ─────────────────────────────────────────────────────────────────

@dataclass
class DanceMove:
    move_id:        str
    style:          DanceStyle
    duration_beats: int
    fiku_shape:     FikuShape
    scene:          AnimScene
    is_special:     bool = False

    @property
    def duration_seconds(self) -> float:
        bpm = phase_bpm(_SCENE_PHASE[self.scene])
        return self.duration_beats * (60.0 / bpm)

    def to_move_dict(self) -> dict:
        return {
            "move_id":          self.move_id,
            "style":            self.style.value,
            "duration_beats":   self.duration_beats,
            "fiku_shape":       self.fiku_shape.value,
            "scene":            self.scene.value,
            "is_special":       self.is_special,
            "duration_seconds": round(self.duration_seconds, 3),
        }


def build_dance_move(
    style: DanceStyle,
    scene: AnimScene,
    duration_beats: int = 8,
    is_special: bool = False,
) -> DanceMove:
    shape   = _STYLE_SHAPE[style]
    move_id = hashlib.sha256(
        f"{style.value}:{scene.value}:{duration_beats}".encode()
    ).hexdigest()[:8]
    return DanceMove(
        move_id=move_id,
        style=style,
        duration_beats=duration_beats,
        fiku_shape=shape,
        scene=scene,
        is_special=is_special,
    )


# ── FikuHud5v5 ────────────────────────────────────────────────────────────────

@dataclass
class FikuHudEntry:
    player_id:          str
    ppc_role:           str
    team:               Team
    style:              DanceStyle
    gauge_contribution: float = 1.0

    def to_entry(self) -> dict:
        return {
            "player_id":          self.player_id,
            "ppc_role":           self.ppc_role,
            "team":               self.team.value,
            "style":              self.style.value,
            "gauge_contribution": round(self.gauge_contribution, 4),
        }


@dataclass
class FikuHud5v5:
    hud_id:              str
    phase:               HudPhase
    babyface_entries:    list[FikuHudEntry] = field(default_factory=list)
    nightsafari_entries: list[FikuHudEntry] = field(default_factory=list)
    tick:                int = 0

    @property
    def bpm(self) -> int:
        return _PHASE_BPM[self.phase]

    def add_entry(self, player_id: str, ppc_role: str) -> FikuHudEntry:
        team  = role_to_team(ppc_role)
        style = role_to_style(ppc_role)
        entry = FikuHudEntry(
            player_id=player_id,
            ppc_role=ppc_role,
            team=team,
            style=style,
        )
        if team == Team.BABYFACE:
            self.babyface_entries.append(entry)
        else:
            self.nightsafari_entries.append(entry)
        return entry

    def get_gauge(self) -> dict:
        bf_total  = sum(e.gauge_contribution for e in self.babyface_entries)
        ns_total  = sum(e.gauge_contribution for e in self.nightsafari_entries)
        grand     = bf_total + ns_total or 1.0
        bf_pct    = bf_total / grand
        ns_pct    = ns_total / grand
        if bf_pct > ns_pct:
            leader = Team.BABYFACE.value
        elif ns_pct > bf_pct:
            leader = Team.NIGHTSAFARI.value
        else:
            leader = "DRAW"
        return {
            "babyface_pct":    round(bf_pct, 4),
            "nightsafari_pct": round(ns_pct, 4),
            "leader":          leader,
            "babyface_count":  len(self.babyface_entries),
            "nightsafari_count": len(self.nightsafari_entries),
        }

    def advance_phase(self) -> HudPhase:
        order = [HudPhase.OPENING, HudPhase.MIDGAME, HudPhase.FINALE]
        idx   = order.index(self.phase)
        if idx < len(order) - 1:
            self.phase = order[idx + 1]
        self.tick += 1
        return self.phase

    def to_dict(self) -> dict:
        return {
            "spec_rev":           SPEC_REV,
            "rev":                CURRENT_REV,
            "hud_id":             self.hud_id,
            "phase":              self.phase.value,
            "bpm":                self.bpm,
            "tick":               self.tick,
            "gauge":              self.get_gauge(),
            "babyface_entries":   [e.to_entry() for e in self.babyface_entries],
            "nightsafari_entries":[e.to_entry() for e in self.nightsafari_entries],
        }


# ── FamidanceSession ──────────────────────────────────────────────────────────

@dataclass
class FamidanceSession:
    session_id:  str
    hud:         FikuHud5v5
    anim_hints:  list[AnimHint]  = field(default_factory=list)
    dance_moves: list[DanceMove] = field(default_factory=list)
    kit_log:     list[str]       = field(default_factory=list)

    def add_hint(self, role: str, scene: AnimScene) -> AnimHint:
        hint = build_anim_hint(role, scene)
        self.anim_hints.append(hint)
        self.kit_log.append(f"[hint] {role}×{scene.value}→{hint.style.value}@{hint.bpm}BPM")
        return hint

    def add_move(
        self,
        style: DanceStyle,
        scene: AnimScene,
        duration_beats: int = 8,
        is_special: bool = False,
    ) -> DanceMove:
        move = build_dance_move(style, scene, duration_beats, is_special)
        self.dance_moves.append(move)
        self.kit_log.append(
            f"[move] {style.value}×{scene.value} {duration_beats}beats"
            f"{'(special)' if is_special else ''}"
        )
        return move

    def get_all_styles(self) -> list[str]:
        return sorted({m.style.value for m in self.dance_moves})

    def get_bpm_sequence(self) -> list[dict]:
        return [
            {"phase": p.value, "bpm": b}
            for p, b in _PHASE_BPM.items()
        ]

    def to_dict(self) -> dict:
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "session_id":  self.session_id,
            "hud":         self.hud.to_dict(),
            "anim_hints":  [h.to_hint_dict() for h in self.anim_hints],
            "dance_moves": [m.to_move_dict() for m in self.dance_moves],
            "bpm_sequence": self.get_bpm_sequence(),
            "kit_log":     self.kit_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

def default_famidance_session(session_id: str = "famidance-default") -> FamidanceSession:
    hud = FikuHud5v5(hud_id=f"hud-{session_id}", phase=HudPhase.OPENING)

    # 5v5 BabyFace entries
    for pid, role in [
        ("BF_01", "L"),
        ("BF_02", "N"),
        ("BF_03", "ACTIVIST"),
        ("BF_04", "SUPER_METAL"),
        ("BF_05", "HONEY_BUNNY"),
    ]:
        hud.add_entry(pid, role)

    # 5v5 NightSafari entries
    for pid, role in [
        ("NS_01", "KIRAL"),
        ("NS_02", "CLONE_KIRAL"),
        ("NS_03", "SUPER_NINJA"),
        ("NS_04", "SPY"),
        ("NS_05", "MELLO"),   # third camp — goes to nightsafari bucket for HUD balance
    ]:
        hud.add_entry(pid, role)

    session = FamidanceSession(session_id=session_id, hud=hud)

    # Seed AnimHints — one per style × scene
    for role, scene in [
        ("L",            AnimScene.TRADING),
        ("N",            AnimScene.TRADING),
        ("KIRAL",        AnimScene.SOCCER),
        ("SUPER_NINJA",  AnimScene.SOCCER),
        ("HONEY_BUNNY",  AnimScene.TRADING),
        ("MELLO",        AnimScene.LIVE),
    ]:
        session.add_hint(role, scene)

    # Seed DanceMoves — all 6 styles across scenes
    for style, scene, beats, special in [
        (DanceStyle.TUTTING,    AnimScene.TRADING, 8,  False),
        (DanceStyle.ISOLATION,  AnimScene.TRADING, 8,  False),
        (DanceStyle.FLOW,       AnimScene.TRADING, 16, False),
        (DanceStyle.POWER,      AnimScene.SOCCER,  8,  False),
        (DanceStyle.FREEZING,   AnimScene.SOCCER,  4,  True),   # 待伏: half-beat freeze
        (DanceStyle.BREAKDANCE, AnimScene.LIVE,    32, True),   # 乱入: super_metal recall
    ]:
        session.add_move(style, scene, beats, special)

    session.kit_log.append(
        f"[init] famidance kit loaded — 6 styles, {len(session.anim_hints)} hints, "
        f"{len(session.dance_moves)} moves, BPM {BPM_OPENING}→{BPM_MIDGAME}→{BPM_FINALE}"
    )
    return session
