"""cure_oracle/mente_dual_ppt_engine.py — MENTE Dual Powerpoint Engine.

cure-{era}-r45 — B地点第四十八画面 (Phase BA)
MENTEパワーポイントA:B × PinkPopOS新規デバイス × 量子暗号(シグ暗号)セキュリティ会議.

MENTEパワーポイントA:B (超重要):
  Track A → 攻撃的戦略発表 (AdCouncil攻め / 広告拡張)
  Track B → 防御的実装発表 (セキュリティ強化 / 量子暗号)
  A:B バランスで次フェーズ遷移を決定.

PinkPopOS:
  新規デバイス — 学生服の世代が好む GUI デザイン優先
  デバイス種別: PINKPOP_OS / STANDARD / QUANTUM

量子暗号(シグ暗号)セキュリティ会議:
  シグ暗号ラウンド: BASIC(r<=20) / ADVANCED(r<=40) / QUANTUM(r<=60)
  暗号化対象: 役職ID / セッションキー / 陣営マニフェスト
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 45
SPEC_REV: str = "cure-{era}-r45"

MENTE_PPT_TRACKS: int = 2             # A:B デュアルトラック
PINKPOP_OS_VERSION: str = "1.0"       # PinkPopOS バージョン
SIG_CIPHER_ROUNDS: int = 45           # 量子暗号ラウンド数 = current rev
AMAGI_DUAL_BONUS: float = 0.820       # 天城デュアルボーナス
AMAGI_SEED: int = 1968
PPT_SLIDES_PER_TRACK: int = 3         # トラックごとスライド数
SIG_CIPHER_COUNT: int = 3             # シグ暗号セッション数


# ── enums ─────────────────────────────────────────────────────────────────────

class PowerpointTrack(str, Enum):
    TRACK_A = "TRACK_A"   # 攻撃的戦略発表 (AdCouncil攻め)
    TRACK_B = "TRACK_B"   # 防御的実装発表 (セキュリティ強化)


class TrackPhase(str, Enum):
    STRATEGY       = "STRATEGY"        # 戦略立案
    IMPLEMENTATION = "IMPLEMENTATION"  # 実装設計
    REVIEW         = "REVIEW"          # 成果レビュー


class PinkPopDevice(str, Enum):
    PINKPOP_OS = "PINKPOP_OS"  # 新規デバイス (学生服GUI)
    STANDARD   = "STANDARD"    # 標準デバイス
    QUANTUM    = "QUANTUM"     # 量子拡張デバイス


class PinkPopGuiStyle(str, Enum):
    SCHOOL_UNIFORM = "SCHOOL_UNIFORM"  # 学生服の世代向け
    CASUAL         = "CASUAL"          # カジュアル
    CORPORATE      = "CORPORATE"       # コーポレート


class SigCipherLevel(str, Enum):
    BASIC    = "BASIC"    # r<=20
    ADVANCED = "ADVANCED" # r<=40
    QUANTUM  = "QUANTUM"  # r<=60


class MenteBalance(str, Enum):
    A_DOMINANT = "A_DOMINANT"  # Track A スコア優位
    B_DOMINANT = "B_DOMINANT"  # Track B スコア優位
    BALANCED   = "BALANCED"    # A:B 均衡


# ── track phase map ───────────────────────────────────────────────────────────

_TRACK_PHASE_SEQUENCE: list[TrackPhase] = [
    TrackPhase.STRATEGY,
    TrackPhase.IMPLEMENTATION,
    TrackPhase.REVIEW,
]

_SIG_CIPHER_ROUND_MAP: dict[SigCipherLevel, int] = {
    SigCipherLevel.BASIC:    20,
    SigCipherLevel.ADVANCED: 40,
    SigCipherLevel.QUANTUM:  SIG_CIPHER_ROUNDS,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class PowerpointSlide:
    slide_id: str
    track: PowerpointTrack
    phase: TrackPhase
    title: str
    mente_score: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "slide_id": self.slide_id,
            "track": self.track.value,
            "phase": self.phase.value,
            "title": self.title,
            "mente_score": self.mente_score,
            "tick": self.tick,
        }


@dataclass
class PinkPopConfig:
    config_id: str
    device_type: PinkPopDevice
    gui_style: PinkPopGuiStyle
    os_version: str
    student_gen_priority: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "config_id": self.config_id,
            "device_type": self.device_type.value,
            "gui_style": self.gui_style.value,
            "os_version": self.os_version,
            "student_gen_priority": self.student_gen_priority,
            "tick": self.tick,
        }


@dataclass
class SigCipherRecord:
    cipher_id: str
    level: SigCipherLevel
    encrypted_target: str
    rounds: int
    is_quantum: bool
    tick: int

    def to_dict(self) -> dict:
        return {
            "cipher_id": self.cipher_id,
            "level": self.level.value,
            "encrypted_target": self.encrypted_target,
            "rounds": self.rounds,
            "is_quantum": self.is_quantum,
            "tick": self.tick,
        }


@dataclass
class DualPptResult:
    result_id: str
    a_slides: int
    b_slides: int
    a_score: float
    b_score: float
    balance: MenteBalance
    pinkpop_configured: bool
    sig_ciphers: int
    quantum_ciphers: int
    amagi_bonus: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "a_slides": self.a_slides,
            "b_slides": self.b_slides,
            "a_score": self.a_score,
            "b_score": self.b_score,
            "balance": self.balance.value,
            "pinkpop_configured": self.pinkpop_configured,
            "sig_ciphers": self.sig_ciphers,
            "quantum_ciphers": self.quantum_ciphers,
            "amagi_bonus": self.amagi_bonus,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class MenteDualPptSession:
    """MENTEパワーポイントA:B × PinkPopOS × 量子暗号シグ暗号セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.slides: list[PowerpointSlide] = []
        self.pinkpop_configs: list[PinkPopConfig] = []
        self.sig_ciphers: list[SigCipherRecord] = []
        self.results: list[DualPptResult] = []
        self._log: list[str] = []

    def add_slide(
        self,
        track: PowerpointTrack,
        phase: TrackPhase,
        title: str,
        mente_score: float = 1.0,
    ) -> PowerpointSlide:
        """スライドをA:Bトラックに追加."""
        slide = PowerpointSlide(
            slide_id=f"PPT-{track.value[6]}-{len(self.slides):02d}",
            track=track,
            phase=phase,
            title=title,
            mente_score=mente_score,
            tick=self.tick,
        )
        self.slides.append(slide)
        self._log.append(
            f"[tick={self.tick}] SLIDE {slide.slide_id} "
            f"track={track.value} phase={phase.value} mente={mente_score:.3f}"
        )
        self.tick += 1
        return slide

    def set_pinkpop_device(
        self,
        device_type: PinkPopDevice = PinkPopDevice.PINKPOP_OS,
        gui_style: PinkPopGuiStyle = PinkPopGuiStyle.SCHOOL_UNIFORM,
        student_gen_priority: bool = True,
    ) -> PinkPopConfig:
        """PinkPopOS デバイス設定."""
        config = PinkPopConfig(
            config_id=str(uuid.uuid4()),
            device_type=device_type,
            gui_style=gui_style,
            os_version=PINKPOP_OS_VERSION,
            student_gen_priority=student_gen_priority,
            tick=self.tick,
        )
        self.pinkpop_configs.append(config)
        self._log.append(
            f"[tick={self.tick}] PINKPOP device={device_type.value} "
            f"gui={gui_style.value} student_gen={student_gen_priority}"
        )
        self.tick += 1
        return config

    def add_sig_cipher(
        self,
        level: SigCipherLevel,
        encrypted_target: str,
    ) -> SigCipherRecord:
        """シグ暗号セッションを追加 (量子暗号セキュリティ会議)."""
        rounds = _SIG_CIPHER_ROUND_MAP[level]
        is_quantum = (level == SigCipherLevel.QUANTUM)
        rec = SigCipherRecord(
            cipher_id=str(uuid.uuid4()),
            level=level,
            encrypted_target=encrypted_target,
            rounds=rounds,
            is_quantum=is_quantum,
            tick=self.tick,
        )
        self.sig_ciphers.append(rec)
        self._log.append(
            f"[tick={self.tick}] SIG_CIPHER level={level.value} "
            f"target={encrypted_target} rounds={rounds} quantum={is_quantum}"
        )
        self.tick += 1
        return rec

    def compute_dual_result(self) -> DualPptResult:
        """A:B デュアルパワーポイント集計."""
        a_slides = [s for s in self.slides if s.track == PowerpointTrack.TRACK_A]
        b_slides = [s for s in self.slides if s.track == PowerpointTrack.TRACK_B]
        a_score = sum(s.mente_score for s in a_slides)
        b_score = sum(s.mente_score for s in b_slides)

        if a_score > b_score + 0.001:
            balance = MenteBalance.A_DOMINANT
        elif b_score > a_score + 0.001:
            balance = MenteBalance.B_DOMINANT
        else:
            balance = MenteBalance.BALANCED

        quantum_ciphers = sum(1 for c in self.sig_ciphers if c.is_quantum)

        res = DualPptResult(
            result_id=str(uuid.uuid4()),
            a_slides=len(a_slides),
            b_slides=len(b_slides),
            a_score=round(a_score, 4),
            b_score=round(b_score, 4),
            balance=balance,
            pinkpop_configured=len(self.pinkpop_configs) > 0,
            sig_ciphers=len(self.sig_ciphers),
            quantum_ciphers=quantum_ciphers,
            amagi_bonus=AMAGI_DUAL_BONUS,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT a={len(a_slides)}(score={a_score:.3f}) "
            f"b={len(b_slides)}(score={b_score:.3f}) balance={balance.value} "
            f"quantum={quantum_ciphers} amagi_bonus={AMAGI_DUAL_BONUS}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        a_slides = [s for s in self.slides if s.track == PowerpointTrack.TRACK_A]
        b_slides = [s for s in self.slides if s.track == PowerpointTrack.TRACK_B]
        return {
            "total_slides": len(self.slides),
            "a_slides": len(a_slides),
            "b_slides": len(b_slides),
            "pinkpop_configs": len(self.pinkpop_configs),
            "sig_ciphers": len(self.sig_ciphers),
            "quantum_ciphers": sum(1 for c in self.sig_ciphers if c.is_quantum),
            "results_computed": len(self.results),
            "mente_ppt_tracks": MENTE_PPT_TRACKS,
            "pinkpop_os_version": PINKPOP_OS_VERSION,
            "sig_cipher_rounds": SIG_CIPHER_ROUNDS,
            "amagi_dual_bonus": AMAGI_DUAL_BONUS,
            "amagi_seed": AMAGI_SEED,
            "ppt_slides_per_track": PPT_SLIDES_PER_TRACK,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "slides": [s.to_dict() for s in self.slides],
            "pinkpop_configs": [c.to_dict() for c in self.pinkpop_configs],
            "sig_ciphers": [c.to_dict() for c in self.sig_ciphers],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_mente_dual_ppt_session(
    session_id: str = "mente-dual-ppt-default",
) -> MenteDualPptSession:
    """
    Default MENTEパワーポイントA:B セッション.

    tick=0: TRACK_A STRATEGY   「全世界広告会議 攻勢プラン」        mente=1.200
    tick=1: TRACK_A IMPLEMENTATION「25TABバナー展開スキーム」       mente=1.100
    tick=2: TRACK_A REVIEW     「IBM青年本部 Q4成果報告」           mente=0.950
    tick=3: TRACK_B STRATEGY   「量子暗号シグ暗号 セキュリティ方針」 mente=1.300
    tick=4: TRACK_B IMPLEMENTATION「PinkPopOS 学生服GUI設計書」      mente=1.150
    tick=5: TRACK_B REVIEW     「シグ暗号評価レポート」              mente=1.050
    tick=6: PinkPopOS設定 (SCHOOL_UNIFORM, student_gen_priority=True)
    tick=7: SigCipher BASIC    — 役職ID暗号化
    tick=8: SigCipher ADVANCED — セッションキー暗号化
    tick=9: SigCipher QUANTUM  — 陣営マニフェスト量子暗号化
    tick=10: 結果計算
    Summary: slides=6(A=3/B=3), pinkpop=1, sig_ciphers=3(quantum=1),
             a_score=3.250, b_score=3.500 → B_DOMINANT, amagi_bonus=0.820
    """
    s = MenteDualPptSession(session_id=session_id)

    # tick=0〜2: Track A スライド×3
    s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.STRATEGY,
                "全世界広告会議 攻勢プラン", mente_score=1.200)
    s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.IMPLEMENTATION,
                "25TABバナー展開スキーム", mente_score=1.100)
    s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.REVIEW,
                "IBM青年本部 Q4成果報告", mente_score=0.950)

    # tick=3〜5: Track B スライド×3
    s.add_slide(PowerpointTrack.TRACK_B, TrackPhase.STRATEGY,
                "量子暗号シグ暗号 セキュリティ方針", mente_score=1.300)
    s.add_slide(PowerpointTrack.TRACK_B, TrackPhase.IMPLEMENTATION,
                "PinkPopOS 学生服GUI設計書", mente_score=1.150)
    s.add_slide(PowerpointTrack.TRACK_B, TrackPhase.REVIEW,
                "シグ暗号評価レポート", mente_score=1.050)

    # tick=6: PinkPopOS設定
    s.set_pinkpop_device(
        device_type=PinkPopDevice.PINKPOP_OS,
        gui_style=PinkPopGuiStyle.SCHOOL_UNIFORM,
        student_gen_priority=True,
    )

    # tick=7〜9: シグ暗号×3 (BASIC/ADVANCED/QUANTUM)
    s.add_sig_cipher(SigCipherLevel.BASIC,    "ROLE_ID_ENCRYPTED")
    s.add_sig_cipher(SigCipherLevel.ADVANCED, "SESSION_KEY_ENCRYPTED")
    s.add_sig_cipher(SigCipherLevel.QUANTUM,  "FACTION_MANIFEST_QUANTUM")

    # tick=10: 結果計算
    s.compute_dual_result()

    return s
