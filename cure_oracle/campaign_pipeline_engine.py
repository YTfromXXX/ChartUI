"""cure_oracle/campaign_pipeline_engine.py — Campaign Pipeline Engine.

cure-S1-r50 — B地点第五十三画面 (Phase BF)
承認済み議題実行エンジン: キャンペーンパイプライン×Apple Music/Trip.comチャンネル×
ダッシュボードレポート×キャンペーンセンターイベント×S1_R50チェックポイント

r49 IBM Executive Council承認済み議題(MUSIC_BANNER/AFFILIATE_LINK)を
実際のキャンペーンランとして実行し、指標収集→ダッシュボード生成→BINGO報酬まで追跡。
"""

from __future__ import annotations

import datetime
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

PHI: float = (1 + math.sqrt(5)) / 2
MENTE_CONST: float = PHI * math.sqrt(2)   # ≈ 2.2882

CURRENT_REV: int = 50
SPEC_REV: str = "cure-S1-r50"
S1_MILESTONE: str = "S1"
S1_R50_CHECKPOINT: bool = True            # r50 = 50回目リビジョンマイルストーン
S1_COMPLETE_THRESHOLD: int = 50

AMAGI_PLATFORM_BONUS: float = 0.820
AMAGI_SEED: int = 1968
MAX_ACTIVE_CAMPAIGNS: int = 10
CAMPAIGN_BINGO_THRESHOLD: int = 5         # 5イベントでBINGO
BINGO_REVENUE_MULTIPLIER: float = 1.820   # 天城ボーナス×BINGO


# ── Enums ─────────────────────────────────────────────────────────────────────

class CampaignChannel(str, Enum):
    APPLE_MUSIC    = "APPLE_MUSIC"
    TRIP_COM       = "TRIP_COM"
    IBM_QUANTUM    = "IBM_QUANTUM"
    WATSON_ROOM    = "WATSON_ROOM"
    MULTI_PLATFORM = "MULTI_PLATFORM"


class PipelineStage(str, Enum):
    DRAFT      = "DRAFT"
    ACTIVE     = "ACTIVE"
    MONITORING = "MONITORING"
    REPORTING  = "REPORTING"
    COMPLETED  = "COMPLETED"


class CampaignMetricType(str, Enum):
    IMPRESSION  = "IMPRESSION"
    CLICK       = "CLICK"
    CONVERSION  = "CONVERSION"
    BOOKING     = "BOOKING"
    STREAM      = "STREAM"


class CenterEventType(str, Enum):
    CAMPAIGN_STARTED    = "CAMPAIGN_STARTED"
    MILESTONE_REACHED   = "MILESTONE_REACHED"
    BINGO_ACHIEVED      = "BINGO_ACHIEVED"
    REVENUE_THRESHOLD   = "REVENUE_THRESHOLD"
    PHASE_COMPLETE      = "PHASE_COMPLETE"


# ── Static maps ───────────────────────────────────────────────────────────────

_CHANNEL_PRIMARY_METRIC: dict[CampaignChannel, CampaignMetricType] = {
    CampaignChannel.APPLE_MUSIC:    CampaignMetricType.STREAM,
    CampaignChannel.TRIP_COM:       CampaignMetricType.BOOKING,
    CampaignChannel.IBM_QUANTUM:    CampaignMetricType.CONVERSION,
    CampaignChannel.WATSON_ROOM:    CampaignMetricType.IMPRESSION,
    CampaignChannel.MULTI_PLATFORM: CampaignMetricType.CLICK,
}

_STAGE_ORDER: list[PipelineStage] = [
    PipelineStage.DRAFT,
    PipelineStage.ACTIVE,
    PipelineStage.MONITORING,
    PipelineStage.REPORTING,
    PipelineStage.COMPLETED,
]


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class CampaignMetrics:
    impressions:   int
    clicks:        int
    conversions:   int
    revenue_jpy:   int
    ctr:           float    # click-through rate = clicks / impressions
    cvr:           float    # conversion rate = conversions / clicks
    primary_count: int      # channel-specific primary metric count


@dataclass
class CampaignRun:
    run_id:       str
    channel:      CampaignChannel
    agenda_ref:   str            # reference to CouncilAgenda value
    title:        str
    stage:        PipelineStage
    metrics:      CampaignMetrics
    bingo_count:  int
    started_at:   str


@dataclass
class DashboardReport:
    report_id:          str
    period:             str         # e.g. "2026-11"
    total_impressions:  int
    total_clicks:       int
    total_conversions:  int
    total_revenue_jpy:  int
    top_channel:        str
    bingo_count:        int
    amagi_bonus_applied: float
    generated_at:       str


@dataclass
class CenterEvent:
    event_id:      str
    event_type:    CenterEventType
    channel:       CampaignChannel
    description:   str
    trigger_value: float
    created_at:    str


@dataclass
class CampaignPipelineResult:
    spec_rev:              str
    s1_milestone:          str
    s1_r50_checkpoint:     bool
    total_runs:            int
    active_runs:           int
    monitoring_runs:       int
    completed_runs:        int
    total_revenue_jpy:     int
    bingo_total:           int
    bingo_revenue_bonus:   int
    top_channel:           str
    center_events:         int
    amagi_bonus:           float
    amagi_seed:            int


# ── Session ───────────────────────────────────────────────────────────────────

class CampaignPipelineSession:
    """キャンペーンパイプラインセッション: 承認済み議題→実行→指標→ダッシュボード→BINGO."""

    def __init__(self, session_id: str) -> None:
        self.session_id    = session_id
        self.tick          = datetime.datetime.utcnow().isoformat() + "Z"
        self.runs:         list[CampaignRun]       = []
        self.dashboard:    Optional[DashboardReport] = None
        self.events:       list[CenterEvent]       = []
        self.results:      list[CampaignPipelineResult] = []
        self.session_log:  list[str]               = []

    # ── mutation ──────────────────────────────────────────────────────────────

    def add_campaign_run(
        self,
        channel:      CampaignChannel,
        agenda_ref:   str,
        title:        str,
        stage:        PipelineStage,
        impressions:  int,
        clicks:       int,
        conversions:  int,
        revenue_jpy:  int,
        primary_count: int,
    ) -> CampaignRun:
        if len(self.runs) >= MAX_ACTIVE_CAMPAIGNS:
            raise ValueError(f"MAX_ACTIVE_CAMPAIGNS={MAX_ACTIVE_CAMPAIGNS} reached")
        ctr = round(clicks / impressions, 4) if impressions > 0 else 0.0
        cvr = round(conversions / clicks,  4) if clicks > 0 else 0.0
        bingo = 1 if primary_count >= CAMPAIGN_BINGO_THRESHOLD else 0
        run = CampaignRun(
            run_id=str(uuid.uuid4())[:8],
            channel=channel,
            agenda_ref=agenda_ref,
            title=title,
            stage=stage,
            metrics=CampaignMetrics(
                impressions=impressions,
                clicks=clicks,
                conversions=conversions,
                revenue_jpy=revenue_jpy,
                ctr=ctr,
                cvr=cvr,
                primary_count=primary_count,
            ),
            bingo_count=bingo,
            started_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.runs.append(run)
        self.session_log.append(
            f"add_run: {channel.value} stage={stage.value}"
            f" impressions={impressions:,} revenue={revenue_jpy:,}JPY bingo={bingo}"
        )
        return run

    def add_center_event(
        self,
        event_type:    CenterEventType,
        channel:       CampaignChannel,
        description:   str,
        trigger_value: float = 0.0,
    ) -> CenterEvent:
        event = CenterEvent(
            event_id=str(uuid.uuid4())[:8],
            event_type=event_type,
            channel=channel,
            description=description,
            trigger_value=trigger_value,
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.events.append(event)
        self.session_log.append(
            f"center_event: {event_type.value} channel={channel.value}"
            f" trigger={trigger_value}"
        )
        return event

    def generate_dashboard(self, period: str = "2026-11") -> DashboardReport:
        total_imp  = sum(r.metrics.impressions  for r in self.runs)
        total_clk  = sum(r.metrics.clicks       for r in self.runs)
        total_conv = sum(r.metrics.conversions  for r in self.runs)
        total_rev  = sum(r.metrics.revenue_jpy  for r in self.runs)
        bingo_total = sum(r.bingo_count for r in self.runs)

        top = max(self.runs, key=lambda r: r.metrics.revenue_jpy) if self.runs else None
        bingo_bonus = round(total_rev * (BINGO_REVENUE_MULTIPLIER - 1.0)) if bingo_total > 0 else 0

        self.dashboard = DashboardReport(
            report_id=str(uuid.uuid4())[:8],
            period=period,
            total_impressions=total_imp,
            total_clicks=total_clk,
            total_conversions=total_conv,
            total_revenue_jpy=total_rev,
            top_channel=top.channel.value if top else "NONE",
            bingo_count=bingo_total,
            amagi_bonus_applied=AMAGI_PLATFORM_BONUS,
            generated_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.session_log.append(
            f"dashboard: impressions={total_imp:,} revenue={total_rev:,}JPY"
            f" top={self.dashboard.top_channel} bingo={bingo_total}"
        )
        return self.dashboard

    # ── computation ──────────────────────────────────────────────────────────

    def compute_pipeline_result(self) -> CampaignPipelineResult:
        if self.dashboard is None:
            self.generate_dashboard()
        db = self.dashboard
        active     = [r for r in self.runs if r.stage == PipelineStage.ACTIVE]
        monitoring = [r for r in self.runs if r.stage == PipelineStage.MONITORING]
        completed  = [r for r in self.runs if r.stage == PipelineStage.COMPLETED]
        bingo_total = sum(r.bingo_count for r in self.runs)
        bingo_bonus = round(db.total_revenue_jpy * (BINGO_REVENUE_MULTIPLIER - 1.0)) \
            if bingo_total > 0 else 0

        result = CampaignPipelineResult(
            spec_rev=SPEC_REV,
            s1_milestone=S1_MILESTONE,
            s1_r50_checkpoint=S1_R50_CHECKPOINT,
            total_runs=len(self.runs),
            active_runs=len(active),
            monitoring_runs=len(monitoring),
            completed_runs=len(completed),
            total_revenue_jpy=db.total_revenue_jpy,
            bingo_total=bingo_total,
            bingo_revenue_bonus=bingo_bonus,
            top_channel=db.top_channel,
            center_events=len(self.events),
            amagi_bonus=AMAGI_PLATFORM_BONUS,
            amagi_seed=AMAGI_SEED,
        )
        self.results = [result]
        self.session_log.append(
            f"compute_result: total_runs={result.total_runs}"
            f" revenue={result.total_revenue_jpy:,}JPY"
            f" bingo={result.bingo_total} bonus={result.bingo_revenue_bonus:,}JPY"
            f" s1_r50={result.s1_r50_checkpoint}"
        )
        return result

    def get_session_summary(self) -> dict:
        return {
            "total_runs":           len(self.runs),
            "center_events":        len(self.events),
            "dashboard_generated":  self.dashboard is not None,
            "amagi_platform_bonus": AMAGI_PLATFORM_BONUS,
            "amagi_seed":           AMAGI_SEED,
            "s1_r50_checkpoint":    S1_R50_CHECKPOINT,
            "bingo_threshold":      CAMPAIGN_BINGO_THRESHOLD,
        }

    def to_dict(self) -> dict:
        result = self.compute_pipeline_result()
        db = self.dashboard
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "s1_milestone": S1_MILESTONE,
            "s1_r50_checkpoint": S1_R50_CHECKPOINT,
            "session_id":  self.session_id,
            "tick":        self.tick,
            "session_summary": self.get_session_summary(),
            "campaign_runs": [
                {
                    "run_id":        r.run_id,
                    "channel":       r.channel.value,
                    "agenda_ref":    r.agenda_ref,
                    "title":         r.title,
                    "stage":         r.stage.value,
                    "bingo_count":   r.bingo_count,
                    "metrics": {
                        "impressions":   r.metrics.impressions,
                        "clicks":        r.metrics.clicks,
                        "conversions":   r.metrics.conversions,
                        "revenue_jpy":   r.metrics.revenue_jpy,
                        "ctr":           r.metrics.ctr,
                        "cvr":           r.metrics.cvr,
                        "primary_count": r.metrics.primary_count,
                        "primary_metric": _CHANNEL_PRIMARY_METRIC[r.channel].value,
                    },
                }
                for r in self.runs
            ],
            "dashboard": {
                "report_id":          db.report_id,
                "period":             db.period,
                "total_impressions":  db.total_impressions,
                "total_clicks":       db.total_clicks,
                "total_conversions":  db.total_conversions,
                "total_revenue_jpy":  db.total_revenue_jpy,
                "top_channel":        db.top_channel,
                "bingo_count":        db.bingo_count,
                "amagi_bonus_applied": db.amagi_bonus_applied,
            } if db else None,
            "center_events": [
                {
                    "event_id":     e.event_id,
                    "event_type":   e.event_type.value,
                    "channel":      e.channel.value,
                    "description":  e.description,
                    "trigger_value": e.trigger_value,
                }
                for e in self.events
            ],
            "results": [
                {
                    "spec_rev":              result.spec_rev,
                    "s1_milestone":          result.s1_milestone,
                    "s1_r50_checkpoint":     result.s1_r50_checkpoint,
                    "total_runs":            result.total_runs,
                    "active_runs":           result.active_runs,
                    "monitoring_runs":       result.monitoring_runs,
                    "completed_runs":        result.completed_runs,
                    "total_revenue_jpy":     result.total_revenue_jpy,
                    "bingo_total":           result.bingo_total,
                    "bingo_revenue_bonus":   result.bingo_revenue_bonus,
                    "top_channel":           result.top_channel,
                    "center_events":         result.center_events,
                    "amagi_bonus":           result.amagi_bonus,
                    "amagi_seed":            result.amagi_seed,
                }
            ],
            "session_log": self.session_log,
        }


# ── Default session factory ───────────────────────────────────────────────────

def default_campaign_pipeline_session(
    session_id: str = "campaign-pipeline-default",
) -> CampaignPipelineSession:
    """キャンペーンパイプラインデフォルトセッション (cure-S1-r50 チェックポイント).

    r49 IBM Council承認済み2議題をキャンペーンランとして実行:
    - Apple Music: Sonnet-Score楽曲連動バナー (MONITORING, BINGO達成)
    - Trip.com: 天城ホームステッド周辺予約リンク (ACTIVE)
    センターイベント3件 + ダッシュボードレポート生成
    """
    s = CampaignPipelineSession(session_id)

    # ── 2 campaign runs (r49承認済み議題の実行) ───────────────────────────────
    # 1. Apple Music: Sonnet-Score楽曲連動バナー (MONITORING)
    #    primary=STREAM: 8ストリーム → BINGO(≥5)
    s.add_campaign_run(
        channel=CampaignChannel.APPLE_MUSIC,
        agenda_ref="MUSIC_BANNER",
        title="Sonnet-Score楽曲連動バナーデザイン統合システム",
        stage=PipelineStage.MONITORING,
        impressions=48_200,
        clicks=3_856,
        conversions=962,
        revenue_jpy=118_500,
        primary_count=8,    # STREAM count ≥ BINGO_THRESHOLD(5) → bingo=1
    )

    # 2. Trip.com: 天城ホームステッド周辺予約リンク (ACTIVE)
    #    primary=BOOKING: 3予約 → 未達(BINGO_THRESHOLD=5)
    s.add_campaign_run(
        channel=CampaignChannel.TRIP_COM,
        agenda_ref="AFFILIATE_LINK",
        title="Trip.com予約管理×スコアレコードアフィリエイトリンク自動生成",
        stage=PipelineStage.ACTIVE,
        impressions=22_100,
        clicks=2_210,
        conversions=331,
        revenue_jpy=89_200,
        primary_count=3,    # BOOKING count < BINGO_THRESHOLD → bingo=0
    )

    # ── 3 center events ───────────────────────────────────────────────────────
    s.add_center_event(
        CenterEventType.CAMPAIGN_STARTED,
        CampaignChannel.APPLE_MUSIC,
        "Apple Music Sonnet-Scoreバナーキャンペーン開始 (cure-S1-r50)",
        trigger_value=0.0,
    )
    s.add_center_event(
        CenterEventType.CAMPAIGN_STARTED,
        CampaignChannel.TRIP_COM,
        "Trip.com天城ホームステッド周辺アフィリエイトキャンペーン開始 (cure-S1-r50)",
        trigger_value=0.0,
    )
    s.add_center_event(
        CenterEventType.BINGO_ACHIEVED,
        CampaignChannel.APPLE_MUSIC,
        "Apple Music BINGO達成: STREAMカウント8 ≥ 閾値5 × AMAGI_BONUS=0.820",
        trigger_value=8.0,
    )

    # ── dashboard generation ──────────────────────────────────────────────────
    s.generate_dashboard("2026-11")

    # ── pipeline result ───────────────────────────────────────────────────────
    s.compute_pipeline_result()
    return s
