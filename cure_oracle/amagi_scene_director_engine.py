"""cure_oracle/amagi_scene_director_engine.py — Amagi Scene Director Engine.

cure-{era}-r43 — B地点第四十六画面 (Phase AY)
AnimHint.scene × DanceMove.style × BoardPhase × BPM × HDNA統合コントローラー.

AnimHint.scene:
  "trading" → 捜査フェイズ (OPENING, BPM=90)
  "soccer"  → 追跡フェイズ (MIDGAME, BPM=115)
  "live"    → 決着フェイズ (ENDGAME, BPM=140)

DanceMove.style 陣営マッピング:
  ベビーフェイス(リーダー) → TUTTING   (精密・指揮)
  ベビーフェイス(工作員)   → ISOLATION (隠密・観察)
  ベビーフェイス(基本)     → FLOW      (調和・連携)
  ナイトサファリ(キラール) → POWER     (支配・宣告)
  ナイトサファリ(工作員)   → FREEZING  (待伏・奇襲)
  第三陣営                 → BREAKDANCE(奇策・乱入)

HDNA .hdna カード: 盤面フェイズ BPM 開幕90 → 中盤115 → 終盤140.
5v5 HUD: ベビーフェイス vs ナイトサファリ タグオブウォーゲージ.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 43
SPEC_REV: str = "cure-{era}-r43"

SCENE_BPM_TRADING: int = 90      # 捜査フェイズ (OPENING)
SCENE_BPM_SOCCER: int = 115      # 追跡フェイズ (MIDGAME)
SCENE_BPM_LIVE: int = 140        # 決着フェイズ (ENDGAME)
AMAGI_SCENE_BONUS: float = 0.820 # 天城シーンボーナス
AMAGI_SEED: int = 1968
GRID_SIZE: int = 21
HUD_TEAM_SIZE: int = 5           # 5v5 HUD


# ── enums ─────────────────────────────────────────────────────────────────────

class AnimScene(str, Enum):
    TRADING = "trading"  # 捜査フェイズ
    SOCCER  = "soccer"   # 追跡フェイズ
    LIVE    = "live"     # 決着フェイズ


class DanceStyle(str, Enum):
    TUTTING    = "TUTTING"     # ベビーフェイス(リーダー): 精密・指揮
    ISOLATION  = "ISOLATION"   # ベビーフェイス(工作員): 隠密・観察
    FLOW       = "FLOW"        # ベビーフェイス(基本): 調和・連携
    POWER      = "POWER"       # ナイトサファリ(キラール): 支配・宣告
    FREEZING   = "FREEZING"    # ナイトサファリ(工作員): 待伏・奇襲
    BREAKDANCE = "BREAKDANCE"  # 第三陣営: 奇策・乱入


class ScenePhase(str, Enum):
    OPENING  = "OPENING"   # 開幕 BPM=90
    MIDGAME  = "MIDGAME"   # 中盤 BPM=115
    ENDGAME  = "ENDGAME"   # 終盤 BPM=140


class TeamSide(str, Enum):
    BABYFACE     = "BABYFACE"      # ベビーフェイス陣営
    NIGHTSAFARI  = "NIGHTSAFARI"   # ナイトサファリ陣営
    THIRD_PARTY  = "THIRD_PARTY"   # 第三陣営 (メロ&ラブ)


# ── scene → phase / BPM mappings ─────────────────────────────────────────────

_SCENE_PHASE_MAP: dict[AnimScene, ScenePhase] = {
    AnimScene.TRADING: ScenePhase.OPENING,
    AnimScene.SOCCER:  ScenePhase.MIDGAME,
    AnimScene.LIVE:    ScenePhase.ENDGAME,
}

_PHASE_BPM_MAP: dict[ScenePhase, int] = {
    ScenePhase.OPENING: SCENE_BPM_TRADING,
    ScenePhase.MIDGAME: SCENE_BPM_SOCCER,
    ScenePhase.ENDGAME: SCENE_BPM_LIVE,
}

_SCENE_BPM_MAP: dict[AnimScene, int] = {
    AnimScene.TRADING: SCENE_BPM_TRADING,
    AnimScene.SOCCER:  SCENE_BPM_SOCCER,
    AnimScene.LIVE:    SCENE_BPM_LIVE,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class SceneDirectorEntry:
    entry_id: str
    scene: AnimScene
    dance_style: DanceStyle
    team_side: TeamSide
    board_phase: ScenePhase
    bpm: int
    tick: int

    def to_dict(self) -> dict:
        return {
            "entry_id": self.entry_id,
            "scene": self.scene.value,
            "dance_style": self.dance_style.value,
            "team_side": self.team_side.value,
            "board_phase": self.board_phase.value,
            "bpm": self.bpm,
            "tick": self.tick,
        }


@dataclass
class HdnaSceneRecord:
    hdna_id: str
    bpm: int
    scene: AnimScene
    board_phase: ScenePhase
    tick: int

    def to_dict(self) -> dict:
        return {
            "hdna_id": self.hdna_id,
            "bpm": self.bpm,
            "scene": self.scene.value,
            "board_phase": self.board_phase.value,
            "tick": self.tick,
        }


@dataclass
class HudSnapshot:
    snapshot_id: str
    babyface_score: int
    nightsafari_score: int
    tension: float   # 0.0〜1.0 (ベビーフェイス寄りが高い)
    board_phase: ScenePhase
    tick: int

    def to_dict(self) -> dict:
        return {
            "snapshot_id": self.snapshot_id,
            "babyface_score": self.babyface_score,
            "nightsafari_score": self.nightsafari_score,
            "tension": self.tension,
            "board_phase": self.board_phase.value,
            "tick": self.tick,
        }


@dataclass
class SceneDirectorResult:
    result_id: str
    total_entries: int
    hdna_issued: int
    hud_snapshots: int
    amagi_bonus: float
    bpm_range: tuple[int, int]
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "total_entries": self.total_entries,
            "hdna_issued": self.hdna_issued,
            "hud_snapshots": self.hud_snapshots,
            "amagi_bonus": self.amagi_bonus,
            "bpm_min": self.bpm_range[0],
            "bpm_max": self.bpm_range[1],
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class AmagiSceneDirectorSession:
    """AnimHint.scene × DanceMove.style × BoardPhase × BPM × HDNAセッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.entries: list[SceneDirectorEntry] = []
        self.hdna_records: list[HdnaSceneRecord] = []
        self.hud_snapshots: list[HudSnapshot] = []
        self.results: list[SceneDirectorResult] = []
        self._log: list[str] = []

    def direct_scene(
        self,
        scene: AnimScene,
        dance_style: DanceStyle,
        team_side: TeamSide,
    ) -> SceneDirectorEntry:
        """シーンディレクション: AnimHint.scene × DanceMove.style × TeamSide."""
        phase = _SCENE_PHASE_MAP[scene]
        bpm = _SCENE_BPM_MAP[scene]
        entry = SceneDirectorEntry(
            entry_id=f"SCN-{len(self.entries):03d}",
            scene=scene,
            dance_style=dance_style,
            team_side=team_side,
            board_phase=phase,
            bpm=bpm,
            tick=self.tick,
        )
        self.entries.append(entry)
        self._log.append(
            f"[tick={self.tick}] SCENE {scene.value} phase={phase.value} "
            f"style={dance_style.value} team={team_side.value} bpm={bpm}"
        )
        self.tick += 1
        return entry

    def issue_hdna(self, scene: AnimScene) -> HdnaSceneRecord:
        """.hdna カード発行: 盤面フェイズ BPM 開幕90→中盤115→終盤140."""
        phase = _SCENE_PHASE_MAP[scene]
        bpm = _SCENE_BPM_MAP[scene]
        rec = HdnaSceneRecord(
            hdna_id=f"HDNA-{len(self.hdna_records):02d}",
            bpm=bpm,
            scene=scene,
            board_phase=phase,
            tick=self.tick,
        )
        self.hdna_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] HDNA issue hdna_id={rec.hdna_id} "
            f"scene={scene.value} bpm={bpm}"
        )
        self.tick += 1
        return rec

    def update_hud(
        self,
        babyface_score: int,
        nightsafari_score: int,
        board_phase: ScenePhase,
    ) -> HudSnapshot:
        """5v5 HUD タグオブウォーゲージ更新."""
        total = babyface_score + nightsafari_score
        tension = babyface_score / total if total > 0 else 0.5
        snap = HudSnapshot(
            snapshot_id=str(uuid.uuid4()),
            babyface_score=babyface_score,
            nightsafari_score=nightsafari_score,
            tension=round(tension, 4),
            board_phase=board_phase,
            tick=self.tick,
        )
        self.hud_snapshots.append(snap)
        self._log.append(
            f"[tick={self.tick}] HUD bf={babyface_score} ns={nightsafari_score} "
            f"tension={tension:.4f} phase={board_phase.value}"
        )
        self.tick += 1
        return snap

    def compute_scene_result(self) -> SceneDirectorResult:
        """シーンディレクション集計."""
        bpms = [e.bpm for e in self.entries]
        bpm_range = (min(bpms), max(bpms)) if bpms else (90, 140)
        res = SceneDirectorResult(
            result_id=str(uuid.uuid4()),
            total_entries=len(self.entries),
            hdna_issued=len(self.hdna_records),
            hud_snapshots=len(self.hud_snapshots),
            amagi_bonus=AMAGI_SCENE_BONUS,
            bpm_range=bpm_range,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT entries={len(self.entries)} "
            f"hdna={len(self.hdna_records)} hud={len(self.hud_snapshots)} "
            f"bpm={bpm_range[0]}→{bpm_range[1]} amagi_bonus={AMAGI_SCENE_BONUS}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        return {
            "total_entries": len(self.entries),
            "hdna_issued": len(self.hdna_records),
            "hud_snapshots": len(self.hud_snapshots),
            "results_computed": len(self.results),
            "amagi_scene_bonus": AMAGI_SCENE_BONUS,
            "amagi_seed": AMAGI_SEED,
            "grid_size": GRID_SIZE,
            "hud_team_size": HUD_TEAM_SIZE,
            "scene_bpm_trading": SCENE_BPM_TRADING,
            "scene_bpm_soccer": SCENE_BPM_SOCCER,
            "scene_bpm_live": SCENE_BPM_LIVE,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "entries": [e.to_dict() for e in self.entries],
            "hdna_records": [r.to_dict() for r in self.hdna_records],
            "hud_snapshots": [h.to_dict() for h in self.hud_snapshots],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_amagi_scene_director_session(
    session_id: str = "amagi-scene-default",
) -> AmagiSceneDirectorSession:
    """
    Default Amagi Scene Directorセッション.

    tick=0: TRADING × TUTTING × BABYFACE (捜査フェイズ開幕/BPM=90)
    tick=1: TRADING × ISOLATION × BABYFACE (工作員捜査/BPM=90)
    tick=2: SOCCER × POWER × NIGHTSAFARI (追跡フェイズ中盤/BPM=115)
    tick=3: SOCCER × FREEZING × NIGHTSAFARI (待伏/BPM=115)
    tick=4: LIVE × FLOW × BABYFACE (決着フェイズ終盤/BPM=140)
    tick=5: LIVE × BREAKDANCE × THIRD_PARTY (メロ&ラブ乱入/BPM=140)
    tick=6: HDNA TRADING (BPM=90)
    tick=7: HDNA SOCCER (BPM=115)
    tick=8: HDNA LIVE (BPM=140)
    tick=9: HUD OPENING (bf=3, ns=2, tension=0.6)
    tick=10: HUD MIDGAME (bf=4, ns=4, tension=0.5)
    tick=11: HUD ENDGAME (bf=5, ns=3, tension=0.625)
    tick=12: 結果計算
    Summary: entries=6, hdna=3, hud=3, bpm_min=90, bpm_max=140, amagi_bonus=0.820
    """
    s = AmagiSceneDirectorSession(session_id=session_id)

    # tick=0〜5: シーンディレクション×6
    s.direct_scene(AnimScene.TRADING, DanceStyle.TUTTING,    TeamSide.BABYFACE)
    s.direct_scene(AnimScene.TRADING, DanceStyle.ISOLATION,  TeamSide.BABYFACE)
    s.direct_scene(AnimScene.SOCCER,  DanceStyle.POWER,      TeamSide.NIGHTSAFARI)
    s.direct_scene(AnimScene.SOCCER,  DanceStyle.FREEZING,   TeamSide.NIGHTSAFARI)
    s.direct_scene(AnimScene.LIVE,    DanceStyle.FLOW,        TeamSide.BABYFACE)
    s.direct_scene(AnimScene.LIVE,    DanceStyle.BREAKDANCE,  TeamSide.THIRD_PARTY)

    # tick=6〜8: .hdna カード発行 (各フェイズ1枚)
    s.issue_hdna(AnimScene.TRADING)
    s.issue_hdna(AnimScene.SOCCER)
    s.issue_hdna(AnimScene.LIVE)

    # tick=9〜11: 5v5 HUD スナップショット
    s.update_hud(3, 2, ScenePhase.OPENING)
    s.update_hud(4, 4, ScenePhase.MIDGAME)
    s.update_hud(5, 3, ScenePhase.ENDGAME)

    # tick=12: 結果計算
    s.compute_scene_result()

    return s
