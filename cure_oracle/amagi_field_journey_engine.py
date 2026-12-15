"""cure_oracle/amagi_field_journey_engine.py — Amagi Field Journey Engine.

cure-{era}-r33 — B地点第三十六画面 (Phase AO)
IBM量子キャンペーン → 天城越えフィールド接続エンジン.

博士または教団幹部による初回デバイス選択（ホワイトペーパー/パワーポイント）から
天城合宿場フィールドへの探索旅、四天王座標系 S1→S2→S3→S4 への道のりを管理.

サッカー予測市場 × DRAW_SYMPHONY モード（HOME/AWAY/DRAW 三元音楽体験）統合.

「いったい何処へ向かえば天城越えへと辿りつけるのだろうか
 ——きっと本物の数学者しか辿りつけない桃源郷があるのだろうか」
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 33
SPEC_REV: str = "cure-{era}-r33"

AMAGI_ALTITUDE: int = 820           # 天城標高 820m
AMAGI_GRID_SIZE: int = 21           # 21×21 盤面グリッド（21,000坪）
AMAGI_SEED: int = 1968              # 天城設立年 — ランダムシード
MAX_PLAYERS: int = 80               # 最大プレイヤー数（80室）
S4_Q_MIN: float = 0.75              # 四天王S4ゾーン最小q値
DRAW_SYMPHONY_THRESHOLD: float = 0.35  # DRAW確率 ≥ 0.35 → DRAW_SYMPHONY モード


# ── enums ─────────────────────────────────────────────────────────────────────

class DeviceType(str, Enum):
    WHITEPAPER_A = "WHITEPAPER_A"   # 初回ホワイトペーパーA: SonetScoreAPI拡張
    WHITEPAPER_B = "WHITEPAPER_B"   # ホワイトペーパーB: GeminiCandyFlashAPI増設
    WHITEPAPER_C = "WHITEPAPER_C"   # ホワイトペーパーC: 天城フィールド理論
    WHITEPAPER_D = "WHITEPAPER_D"   # ホワイトペーパーD: 四天王座標系仕様
    POWERPOINT_A = "POWERPOINT_A"   # パワーポイントA: SonetScoreAPI拡張作業
    POWERPOINT_B = "POWERPOINT_B"   # パワーポイントB: GeminiCandyFlashAPI鍵増設


class DeviceIssuer(str, Enum):
    DOCTOR = "DOCTOR"               # 博士（カメラマンJr.系）
    CULT_LEADER = "CULT_LEADER"     # 教団幹部（キラール系）
    EXECUTIVE = "EXECUTIVE"         # エグゼクティブ（天城モード）


class JourneyStage(str, Enum):
    IBM_QUANTUM_CAMPAIGN = "IBM_QUANTUM_CAMPAIGN"   # 出発点: IBM量子キャンペーン
    AMAGI_APPROACH = "AMAGI_APPROACH"               # 天城へのアプローチ
    AMAGI_CAMP = "AMAGI_CAMP"                       # 天城合宿場フィールド
    SHITEN_PATH = "SHITEN_PATH"                     # 四天王への道
    FOUR_KINGS_GATE = "FOUR_KINGS_GATE"             # 四天王の門（S4 q≥0.75）


class DialogFlag(str, Enum):
    DOCTOR_INTRO = "DOCTOR_INTRO"
    AMAGI_TEASE = "AMAGI_TEASE"           # 「天城越え」煽りフラグ
    FIELD_BONUS_ACTIVE = "FIELD_BONUS_ACTIVE"
    MATHEMATICIAN_GATE = "MATHEMATICIAN_GATE"
    PARADISE_BEYOND = "PARADISE_BEYOND"   # 「天城のそのむこう」桃源郷フラグ


class MenteSlot(str, Enum):
    S1 = "S1"   # q ∈ [0.00, 0.25)
    S2 = "S2"   # q ∈ [0.25, 0.50)
    S3 = "S3"   # q ∈ [0.50, 0.75)
    S4 = "S4"   # q ∈ [0.75, 1.00] — 四天王頂点


class SoccerMode(str, Enum):
    HOME_ATTACK = "HOME_ATTACK"         # ホーム攻撃に反応
    AWAY_COUNTER = "AWAY_COUNTER"       # アウェイの反撃に反応
    DRAW_SYMPHONY = "DRAW_SYMPHONY"     # 引き分け専用融合音楽（天城越えコンセプト核心）
    FINAL_MINUTES = "FINAL_MINUTES"     # 終盤の緊張感演出


# ── dialog library ────────────────────────────────────────────────────────────

DIALOG_TEXT: dict[DialogFlag, str] = {
    DialogFlag.DOCTOR_INTRO: (
        "博士：「IBM量子キャンペーンの扉を開いた者よ——"
        "天城フィールドへの道を歩め。デバイスを選べ。」"
    ),
    DialogFlag.AMAGI_TEASE: (
        "「いったい何処へ向かえば天城越えへと辿りつけるのだろうか——"
        "きっと本物の数学者しか辿りつけない桃源郷があるのだろうか。」"
        " ※天城フィールド高地ボーナス: +0.820/tick"
    ),
    DialogFlag.FIELD_BONUS_ACTIVE: (
        "天城合宿場フィールド接続完了。標高820m——"
        "AMAGI_FIELD_BONUS=0.820 が有効化された。"
        "「斬新な発想は自然豊かな環境から。」"
    ),
    DialogFlag.MATHEMATICIAN_GATE: (
        "四天王への道は数学者のみが歩める。"
        "S1→S2→S3——そしてS4(q≥0.75)の彼方へ。"
        "IBM QPU Node AMA-820 が天城ホームステッドと共鳴する。"
    ),
    DialogFlag.PARADISE_BEYOND: (
        "天城のそのむこうに、真の桃源郷が待っている。"
        "S4(q≥0.75)の座標系——四天王の頂点に立つ者のみが"
        "MOUNTAIN陣形の全列射程を解放できる。"
    ),
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class DeviceCard:
    device_id: str
    device_type: DeviceType
    issued_by: DeviceIssuer
    dialog: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "device_id": self.device_id,
            "device_type": self.device_type.value,
            "issued_by": self.issued_by.value,
            "dialog": self.dialog,
            "tick": self.tick,
        }


@dataclass
class JourneyRecord:
    journey_id: str
    stage: JourneyStage
    dialog_flags: list[DialogFlag]
    dialog_texts: list[str]
    field_bonus: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "journey_id": self.journey_id,
            "stage": self.stage.value,
            "dialog_flags": [f.value for f in self.dialog_flags],
            "dialog_texts": self.dialog_texts,
            "field_bonus": self.field_bonus,
            "tick": self.tick,
        }


@dataclass
class FourKingsRecord:
    king_id: str
    slot: MenteSlot
    q_value: float
    is_decisive: bool    # q ≥ S4_Q_MIN → 四天王頂点到達
    tick: int

    def to_dict(self) -> dict:
        return {
            "king_id": self.king_id,
            "slot": self.slot.value,
            "q_value": round(self.q_value, 6),
            "is_decisive": self.is_decisive,
            "tick": self.tick,
        }


@dataclass
class SoccerMusicRecord:
    music_id: str
    mode: SoccerMode
    home_prob: float    # HOME勝利確率
    away_prob: float    # AWAY勝利確率
    draw_prob: float    # DRAW確率
    bpm: int
    is_draw_symphony: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "music_id": self.music_id,
            "mode": self.mode.value,
            "home_prob": round(self.home_prob, 4),
            "away_prob": round(self.away_prob, 4),
            "draw_prob": round(self.draw_prob, 4),
            "bpm": self.bpm,
            "is_draw_symphony": self.is_draw_symphony,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class AmagiFieldJourneySession:
    """天城フィールド探索セッション — IBM量子キャンペーン→四天王への道."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.current_stage: JourneyStage = JourneyStage.IBM_QUANTUM_CAMPAIGN
        self.devices: list[DeviceCard] = []
        self.journey_records: list[JourneyRecord] = []
        self.four_kings: list[FourKingsRecord] = []
        self.soccer_records: list[SoccerMusicRecord] = []
        self._log: list[str] = []

    def select_device(
        self,
        device_type: DeviceType,
        issued_by: DeviceIssuer = DeviceIssuer.DOCTOR,
    ) -> DeviceCard:
        """博士/教団幹部からデバイス（ホワイトペーパー/パワーポイント）を受け取る."""
        dialog = DIALOG_TEXT[DialogFlag.DOCTOR_INTRO]
        card = DeviceCard(
            device_id=str(uuid.uuid4()),
            device_type=device_type,
            issued_by=issued_by,
            dialog=dialog,
            tick=self.tick,
        )
        self.devices.append(card)
        self._log.append(
            f"[tick={self.tick}] DEVICE_SELECT {issued_by.value}→{device_type.value}"
        )
        self.tick += 1
        return card

    def advance_stage(
        self,
        to_stage: JourneyStage,
        dialog_flags: list[DialogFlag],
        field_bonus: float = 0.0,
    ) -> JourneyRecord:
        """ステージ遷移 — 旅の進行と対話フラグを記録."""
        texts = [DIALOG_TEXT[f] for f in dialog_flags]
        rec = JourneyRecord(
            journey_id=str(uuid.uuid4()),
            stage=to_stage,
            dialog_flags=dialog_flags,
            dialog_texts=texts,
            field_bonus=field_bonus,
            tick=self.tick,
        )
        self.journey_records.append(rec)
        self.current_stage = to_stage
        self._log.append(
            f"[tick={self.tick}] STAGE→{to_stage.value} flags={[f.value for f in dialog_flags]}"
        )
        self.tick += 1
        return rec

    def approach_four_kings(self, slot: MenteSlot, q_value: float) -> FourKingsRecord:
        """四天王座標系へのアプローチ — S1→S2→S3→S4."""
        is_decisive = q_value >= S4_Q_MIN
        rec = FourKingsRecord(
            king_id=str(uuid.uuid4()),
            slot=slot,
            q_value=q_value,
            is_decisive=is_decisive,
            tick=self.tick,
        )
        self.four_kings.append(rec)
        self._log.append(
            f"[tick={self.tick}] FOUR_KINGS {slot.value} q={q_value:.3f}"
            + (" [DECISIVE]" if is_decisive else "")
        )
        self.tick += 1
        return rec

    def activate_soccer_mode(
        self,
        mode: SoccerMode,
        home_prob: float,
        away_prob: float,
        draw_prob: float,
        bpm: int = 115,
    ) -> SoccerMusicRecord:
        """サッカー予測市場 × 音楽モードを起動.
        DRAW_SYMPHONY: draw_prob ≥ DRAW_SYMPHONY_THRESHOLD で自動判定."""
        is_draw_symphony = (
            mode == SoccerMode.DRAW_SYMPHONY or draw_prob >= DRAW_SYMPHONY_THRESHOLD
        )
        rec = SoccerMusicRecord(
            music_id=str(uuid.uuid4()),
            mode=mode,
            home_prob=home_prob,
            away_prob=away_prob,
            draw_prob=draw_prob,
            bpm=bpm,
            is_draw_symphony=is_draw_symphony,
            tick=self.tick,
        )
        self.soccer_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] SOCCER_MODE {mode.value} "
            f"home={home_prob:.0%} draw={draw_prob:.0%} away={away_prob:.0%} bpm={bpm}"
            + (" [DRAW_SYMPHONY]" if is_draw_symphony else "")
        )
        self.tick += 1
        return rec

    def get_session_summary(self) -> dict:
        decisive_kings = [k for k in self.four_kings if k.is_decisive]
        draw_modes = [r for r in self.soccer_records if r.is_draw_symphony]
        return {
            "total_devices": len(self.devices),
            "stages_advanced": len(self.journey_records),
            "four_kings_total": len(self.four_kings),
            "four_kings_decisive": len(decisive_kings),
            "soccer_modes": len(self.soccer_records),
            "draw_symphony_activations": len(draw_modes),
            "current_stage": self.current_stage.value,
            "amagi_altitude": AMAGI_ALTITUDE,
            "amagi_seed": AMAGI_SEED,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "current_stage": self.current_stage.value,
            "session_summary": self.get_session_summary(),
            "devices": [d.to_dict() for d in self.devices],
            "journey_records": [j.to_dict() for j in self.journey_records],
            "four_kings": [k.to_dict() for k in self.four_kings],
            "soccer_records": [s.to_dict() for s in self.soccer_records],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_amagi_field_journey_session(
    session_id: str = "amagi-journey-default",
) -> AmagiFieldJourneySession:
    """
    Default 天城フィールド探索セッション.

    tick=0: 博士が WHITEPAPER_A デバイスを発行（SonetScoreAPI拡張）
    tick=1: IBM_QUANTUM_CAMPAIGN → AMAGI_APPROACH
            [DOCTOR_INTRO + AMAGI_TEASE 煽りフラグ]
    tick=2: AMAGI_APPROACH → AMAGI_CAMP [FIELD_BONUS_ACTIVE +0.820]
    tick=3: 四天王 S1 (q=0.20)
    tick=4: 四天王 S2 (q=0.45)
    tick=5: DRAW_SYMPHONY サッカーモード
            (HOME=35%, DRAW=40%, AWAY=25% — 1対1後半30分想定)
    tick=6: 四天王 S3 (q=0.65)
    tick=7: AMAGI_CAMP → SHITEN_PATH [MATHEMATICIAN_GATE + PARADISE_BEYOND]
    tick=8: 四天王 S4 (q=0.82) — DECISIVE 四天王頂点到達
    Summary: devices=1, stages=3, four_kings=4 (decisive=1), soccer=1, draw_symphony=1
    """
    s = AmagiFieldJourneySession(session_id=session_id)

    # tick=0: 博士からデバイス発行
    s.select_device(DeviceType.WHITEPAPER_A, DeviceIssuer.DOCTOR)
    # tick=1: IBM量子キャンペーン → 天城アプローチ（天城越え煽りフラグ）
    s.advance_stage(
        JourneyStage.AMAGI_APPROACH,
        [DialogFlag.DOCTOR_INTRO, DialogFlag.AMAGI_TEASE],
        field_bonus=0.0,
    )
    # tick=2: 天城アプローチ → 天城合宿場フィールド（高地ボーナス有効化）
    s.advance_stage(
        JourneyStage.AMAGI_CAMP,
        [DialogFlag.FIELD_BONUS_ACTIVE],
        field_bonus=0.820,
    )
    # tick=3〜4: S1→S2 四天王への道
    s.approach_four_kings(MenteSlot.S1, q_value=0.20)
    s.approach_four_kings(MenteSlot.S2, q_value=0.45)
    # tick=5: DRAW_SYMPHONY サッカーモード（HOME35%/DRAW40%/AWAY25%）
    s.activate_soccer_mode(
        SoccerMode.DRAW_SYMPHONY,
        home_prob=0.35, away_prob=0.25, draw_prob=0.40,
        bpm=115,
    )
    # tick=6: S3 四天王への道
    s.approach_four_kings(MenteSlot.S3, q_value=0.65)
    # tick=7: 天城合宿場 → 四天王の道（桃源郷フラグ）
    s.advance_stage(
        JourneyStage.SHITEN_PATH,
        [DialogFlag.MATHEMATICIAN_GATE, DialogFlag.PARADISE_BEYOND],
        field_bonus=0.820,
    )
    # tick=8: S4 四天王頂点到達（q=0.82 ≥ 0.75 → DECISIVE）
    s.approach_four_kings(MenteSlot.S4, q_value=0.82)

    return s
