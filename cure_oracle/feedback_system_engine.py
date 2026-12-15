"""cure_oracle/feedback_system_engine.py — Feedback System Engine.

cure-{era}-r46 — B地点第四十九画面 (Phase BB)
ss feedbacksystem × 全世界会議CPU × Gemini API拡張連携 × バナーフィードバック配信.

ss feedbacksystem:
  全世界会議用CPU — 広告バナー制作会議のフィードバックループを管理
  FeedbackSource: GEMINI_API / SS_SYSTEM / BANNER_DELIVERY / GLOBAL_COUNCIL
  FeedbackPhase: COLLECTION → ANALYSIS → DISTRIBUTION

Gemini API拡張連携:
  GeminiAPI拡張研究陣営 (CouncilFaction.GEMINI_RESEARCH) の実装フェーズ
  バナーセット届け先: API拡張経路 or ss feedbacksystem 経路

バナーフィードバック配信:
  BannerDeliveryStatus: PENDING → DELIVERED → FEEDBACK_RECEIVED → ARCHIVED
  全世界広告会議 → フィードバックスコア集計 → 次ラウンド改善ループ
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 46
SPEC_REV: str = "cure-{era}-r46"

FEEDBACK_ROUNDS: int = 3              # フィードバックラウンド数
GEMINI_API_VERSION: str = "1.5"       # Gemini API バージョン
GLOBAL_CPU_CAPACITY: int = 46         # 全世界会議CPU容量 = current rev
AMAGI_FEEDBACK_BONUS: float = 0.820   # 天城フィードバックボーナス
AMAGI_SEED: int = 1968
BANNER_DELIVERY_COUNT: int = 3        # バナー配信数
GEMINI_EXT_COUNT: int = 3             # Gemini拡張タスク数


# ── enums ─────────────────────────────────────────────────────────────────────

class FeedbackSource(str, Enum):
    GEMINI_API     = "GEMINI_API"      # Gemini API 拡張研究陣営
    SS_SYSTEM      = "SS_SYSTEM"       # ss feedbacksystem (全世界会議CPU)
    BANNER_DELIVERY = "BANNER_DELIVERY" # バナー配信フィードバック
    GLOBAL_COUNCIL = "GLOBAL_COUNCIL"  # 全世界広告会議フィードバック


class FeedbackPhase(str, Enum):
    COLLECTION   = "COLLECTION"    # フィードバック収集
    ANALYSIS     = "ANALYSIS"      # フィードバック分析
    DISTRIBUTION = "DISTRIBUTION"  # フィードバック配布


class BannerDeliveryStatus(str, Enum):
    PENDING          = "PENDING"
    DELIVERED        = "DELIVERED"
    FEEDBACK_RECEIVED = "FEEDBACK_RECEIVED"
    ARCHIVED         = "ARCHIVED"


class GeminiExtTask(str, Enum):
    BANNER_OPTIMIZE  = "BANNER_OPTIMIZE"   # バナー最適化
    ROUTE_PREDICT    = "ROUTE_PREDICT"     # SNS経路予測 (N特殊能力との連携)
    COUNCIL_SUMMARY  = "COUNCIL_SUMMARY"   # 全世界広告会議サマリー生成


class CpuLoadLevel(str, Enum):
    LOW      = "LOW"
    MEDIUM   = "MEDIUM"
    HIGH     = "HIGH"
    CRITICAL = "CRITICAL"


# ── feedback phase sequence ───────────────────────────────────────────────────

_FEEDBACK_PHASE_SEQUENCE: list[FeedbackPhase] = [
    FeedbackPhase.COLLECTION,
    FeedbackPhase.ANALYSIS,
    FeedbackPhase.DISTRIBUTION,
]

_CPU_LOAD_THRESHOLD: dict[CpuLoadLevel, float] = {
    CpuLoadLevel.LOW:      0.333,
    CpuLoadLevel.MEDIUM:   0.666,
    CpuLoadLevel.HIGH:     0.900,
    CpuLoadLevel.CRITICAL: 1.000,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class FeedbackRecord:
    record_id: str
    source: FeedbackSource
    phase: FeedbackPhase
    content: str
    score: float        # 0.0〜1.0
    tick: int

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "source": self.source.value,
            "phase": self.phase.value,
            "content": self.content,
            "score": self.score,
            "tick": self.tick,
        }


@dataclass
class BannerDeliveryRecord:
    delivery_id: str
    banner_ref: str
    url_count: int
    status: BannerDeliveryStatus
    feedback_score: Optional[float]
    tick: int

    def to_dict(self) -> dict:
        return {
            "delivery_id": self.delivery_id,
            "banner_ref": self.banner_ref,
            "url_count": self.url_count,
            "status": self.status.value,
            "feedback_score": self.feedback_score,
            "tick": self.tick,
        }


@dataclass
class GeminiExtRecord:
    ext_id: str
    api_version: str
    task: GeminiExtTask
    input_ref: str
    result: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "ext_id": self.ext_id,
            "api_version": self.api_version,
            "task": self.task.value,
            "input_ref": self.input_ref,
            "result": self.result,
            "tick": self.tick,
        }


@dataclass
class FeedbackSystemResult:
    result_id: str
    total_feedback: int
    delivered_banners: int
    feedback_received_banners: int
    gemini_exts: int
    avg_feedback_score: float
    cpu_load_level: CpuLoadLevel
    cpu_utilization: float
    amagi_bonus: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "total_feedback": self.total_feedback,
            "delivered_banners": self.delivered_banners,
            "feedback_received_banners": self.feedback_received_banners,
            "gemini_exts": self.gemini_exts,
            "avg_feedback_score": self.avg_feedback_score,
            "cpu_load_level": self.cpu_load_level.value,
            "cpu_utilization": self.cpu_utilization,
            "amagi_bonus": self.amagi_bonus,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class FeedbackSystemSession:
    """ss feedbacksystem × 全世界会議CPU × Gemini API拡張 × バナーフィードバックセッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.feedback_records: list[FeedbackRecord] = []
        self.banner_deliveries: list[BannerDeliveryRecord] = []
        self.gemini_exts: list[GeminiExtRecord] = []
        self.results: list[FeedbackSystemResult] = []
        self._log: list[str] = []

    def add_feedback(
        self,
        source: FeedbackSource,
        phase: FeedbackPhase,
        content: str,
        score: float,
    ) -> FeedbackRecord:
        """フィードバックレコードを追加 (ss feedbacksystem)."""
        if not (0.0 <= score <= 1.0):
            raise ValueError(f"score must be 0.0–1.0, got {score}")
        rec = FeedbackRecord(
            record_id=str(uuid.uuid4()),
            source=source,
            phase=phase,
            content=content,
            score=score,
            tick=self.tick,
        )
        self.feedback_records.append(rec)
        self._log.append(
            f"[tick={self.tick}] FEEDBACK source={source.value} "
            f"phase={phase.value} score={score:.3f}"
        )
        self.tick += 1
        return rec

    def deliver_banner(
        self,
        banner_ref: str,
        url_count: int = 1,
        feedback_score: Optional[float] = None,
    ) -> BannerDeliveryRecord:
        """バナーを配信し、フィードバックスコアを受領する."""
        status = (
            BannerDeliveryStatus.FEEDBACK_RECEIVED
            if feedback_score is not None
            else BannerDeliveryStatus.DELIVERED
        )
        rec = BannerDeliveryRecord(
            delivery_id=str(uuid.uuid4()),
            banner_ref=banner_ref,
            url_count=url_count,
            status=status,
            feedback_score=feedback_score,
            tick=self.tick,
        )
        self.banner_deliveries.append(rec)
        self._log.append(
            f"[tick={self.tick}] BANNER_DELIVERY ref={banner_ref} "
            f"status={status.value} fb_score={feedback_score}"
        )
        self.tick += 1
        return rec

    def add_gemini_ext(
        self,
        task: GeminiExtTask,
        input_ref: str,
        result: str,
    ) -> GeminiExtRecord:
        """Gemini API拡張タスクを実行."""
        rec = GeminiExtRecord(
            ext_id=str(uuid.uuid4()),
            api_version=GEMINI_API_VERSION,
            task=task,
            input_ref=input_ref,
            result=result,
            tick=self.tick,
        )
        self.gemini_exts.append(rec)
        self._log.append(
            f"[tick={self.tick}] GEMINI_EXT v={GEMINI_API_VERSION} "
            f"task={task.value} input={input_ref} result={result[:30]}"
        )
        self.tick += 1
        return rec

    def compute_feedback_result(self) -> FeedbackSystemResult:
        """フィードバックシステム集計 (全世界会議CPU負荷計算)."""
        fb_scores = [r.score for r in self.feedback_records]
        avg_score = round(sum(fb_scores) / len(fb_scores), 4) if fb_scores else 0.0

        delivered = [d for d in self.banner_deliveries
                     if d.status in (BannerDeliveryStatus.DELIVERED,
                                     BannerDeliveryStatus.FEEDBACK_RECEIVED)]
        fb_received = [d for d in self.banner_deliveries
                       if d.status == BannerDeliveryStatus.FEEDBACK_RECEIVED]

        # CPU利用率: (feedback + deliveries + gemini) / GLOBAL_CPU_CAPACITY
        cpu_util = round(
            (len(self.feedback_records) + len(self.banner_deliveries) + len(self.gemini_exts))
            / GLOBAL_CPU_CAPACITY, 4
        )
        if cpu_util <= _CPU_LOAD_THRESHOLD[CpuLoadLevel.LOW]:
            cpu_level = CpuLoadLevel.LOW
        elif cpu_util <= _CPU_LOAD_THRESHOLD[CpuLoadLevel.MEDIUM]:
            cpu_level = CpuLoadLevel.MEDIUM
        elif cpu_util <= _CPU_LOAD_THRESHOLD[CpuLoadLevel.HIGH]:
            cpu_level = CpuLoadLevel.HIGH
        else:
            cpu_level = CpuLoadLevel.CRITICAL

        res = FeedbackSystemResult(
            result_id=str(uuid.uuid4()),
            total_feedback=len(self.feedback_records),
            delivered_banners=len(delivered),
            feedback_received_banners=len(fb_received),
            gemini_exts=len(self.gemini_exts),
            avg_feedback_score=avg_score,
            cpu_load_level=cpu_level,
            cpu_utilization=cpu_util,
            amagi_bonus=AMAGI_FEEDBACK_BONUS,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT fb={len(self.feedback_records)} "
            f"avg_score={avg_score:.3f} banners={len(delivered)} "
            f"gemini={len(self.gemini_exts)} cpu={cpu_util:.4f}({cpu_level.value}) "
            f"amagi_bonus={AMAGI_FEEDBACK_BONUS}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        delivered = [d for d in self.banner_deliveries
                     if d.status in (BannerDeliveryStatus.DELIVERED,
                                     BannerDeliveryStatus.FEEDBACK_RECEIVED)]
        return {
            "total_feedback": len(self.feedback_records),
            "delivered_banners": len(delivered),
            "gemini_exts": len(self.gemini_exts),
            "results_computed": len(self.results),
            "feedback_rounds": FEEDBACK_ROUNDS,
            "gemini_api_version": GEMINI_API_VERSION,
            "global_cpu_capacity": GLOBAL_CPU_CAPACITY,
            "amagi_feedback_bonus": AMAGI_FEEDBACK_BONUS,
            "amagi_seed": AMAGI_SEED,
            "banner_delivery_count": BANNER_DELIVERY_COUNT,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "feedback_records": [r.to_dict() for r in self.feedback_records],
            "banner_deliveries": [d.to_dict() for d in self.banner_deliveries],
            "gemini_exts": [g.to_dict() for g in self.gemini_exts],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_feedback_system_session(
    session_id: str = "feedback-system-default",
) -> FeedbackSystemSession:
    """
    Default ss feedbacksystem セッション.

    tick=0: FEEDBACK GEMINI_API    COLLECTION   score=0.920
    tick=1: FEEDBACK GEMINI_API    ANALYSIS     score=0.880
    tick=2: FEEDBACK SS_SYSTEM     COLLECTION   score=0.750
    tick=3: FEEDBACK SS_SYSTEM     ANALYSIS     score=0.810
    tick=4: FEEDBACK GLOBAL_COUNCIL DISTRIBUTION score=0.950
    tick=5: FEEDBACK BANNER_DELIVERY DISTRIBUTION score=0.870
    tick=6: BANNER_DELIVERY BNR-00 urls=3 fb_score=0.920
    tick=7: BANNER_DELIVERY BNR-01 urls=5 fb_score=0.850
    tick=8: BANNER_DELIVERY BNR-02 urls=2 fb_score=None → DELIVERED
    tick=9: GEMINI_EXT BANNER_OPTIMIZE   — 25TABバナー最適化
    tick=10: GEMINI_EXT ROUTE_PREDICT   — IBM青年本部SNS経路予測
    tick=11: GEMINI_EXT COUNCIL_SUMMARY — 全世界広告会議サマリー
    tick=12: 結果計算
    Summary: feedback=6(avg≈0.863), banners=3(fb_received=2), gemini=3,
             cpu=(6+3+3)/46≈0.261 → LOW, amagi_bonus=0.820
    """
    s = FeedbackSystemSession(session_id=session_id)

    # tick=0〜5: フィードバックレコード×6
    s.add_feedback(FeedbackSource.GEMINI_API,     FeedbackPhase.COLLECTION,
                   "Gemini拡張API — バナーCTR分析結果", score=0.920)
    s.add_feedback(FeedbackSource.GEMINI_API,     FeedbackPhase.ANALYSIS,
                   "Gemini拡張API — ターゲット層推定", score=0.880)
    s.add_feedback(FeedbackSource.SS_SYSTEM,      FeedbackPhase.COLLECTION,
                   "ss feedbacksystem — 全世界会議CPU負荷報告", score=0.750)
    s.add_feedback(FeedbackSource.SS_SYSTEM,      FeedbackPhase.ANALYSIS,
                   "ss feedbacksystem — バナー到達率分析", score=0.810)
    s.add_feedback(FeedbackSource.GLOBAL_COUNCIL, FeedbackPhase.DISTRIBUTION,
                   "全世界広告会議 — 配布結果レポート", score=0.950)
    s.add_feedback(FeedbackSource.BANNER_DELIVERY, FeedbackPhase.DISTRIBUTION,
                   "バナー配信フィードバック — 受領確認", score=0.870)

    # tick=6〜8: バナー配信×3
    s.deliver_banner("BNR-00", url_count=3, feedback_score=0.920)
    s.deliver_banner("BNR-01", url_count=5, feedback_score=0.850)
    s.deliver_banner("BNR-02", url_count=2, feedback_score=None)

    # tick=9〜11: Gemini API拡張×3
    s.add_gemini_ext(GeminiExtTask.BANNER_OPTIMIZE,
                     "25TAB_BINGO_CAMPAIGN", "CTR+0.14 最適化完了")
    s.add_gemini_ext(GeminiExtTask.ROUTE_PREDICT,
                     "IBM_YOUTH_FACTION",    "SNS最適経路: LINE→Twitter→Instagram")
    s.add_gemini_ext(GeminiExtTask.COUNCIL_SUMMARY,
                     "GLOBAL_AD_COUNCIL_R44", "25TAB BINGO×5 / バナー×3 / CIO日課×6")

    # tick=12: 結果計算
    s.compute_feedback_result()

    return s
