"""cure_oracle/ibm_executive_council_engine.py — IBM Executive Council Engine.

cure-S1-r49 — B地点第五十二画面 (Phase BE)
IBM青年本部×MENTEエグゼクティブ会議×視覚デバイスシミュレーション×
量子キャンペーン教育×楽譜スキャン→オルゴール×グローバルキャンペーン台帳

PowerPoint A: IBM量子キャンペーン + セキュリティー技術者教育育成シミュレーションゲーム
PowerPoint B: Sonnet-Score視覚デバイス連携 (楽譜スキャン→オルゴール / 絶対音感MR表示)
FIKUアフィニティ: 司馬遼太郎『梟の城』→ SPIRAL（忍者追跡動線）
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

CURRENT_REV: int = 49
SPEC_REV: str = "cure-S1-r49"
S1_MILESTONE: str = "S1"

IBM_YOUTH_DIVISION: str = "IBM青年本部"
SHIBA_NOVEL: str = "司馬遼太郎『梟の城』"
SHIBA_FIKU_AFFINITY: str = "SPIRAL"       # 忍者追跡螺旋動線
AMAGI_COUNCIL_BONUS: float = 0.820
WATSON_COUNCIL_CAPACITY: int = 49         # Watson Room cells
MAX_COUNCIL_EXECUTIVES: int = 10
PPT_TRACK_A_LABEL: str = "IBM量子キャンペーン教育育成シミュレーション"
PPT_TRACK_B_LABEL: str = "Sonnet-Score視覚デバイス連携(楽譜スキャン/MR表示)"


# ── Enums ─────────────────────────────────────────────────────────────────────

class MenteExecutiveRole(str, Enum):
    CEO = "CEO"   # カメラマンJr. → IBM最高経営責任者
    CTO = "CTO"   # N → 最高技術責任者
    CIO = "CIO"   # activist → 最高情報責任者
    COO = "COO"   # スーパーメタル → 最高執行責任者


class PptTrack(str, Enum):
    TRACK_A = "TRACK_A"   # IBM量子キャンペーン + 教育育成シミュレーション
    TRACK_B = "TRACK_B"   # Sonnet-Score視覚デバイス連携


class CouncilAgenda(str, Enum):
    MUSIC_BANNER      = "MUSIC_BANNER"       # 音楽再生ソフト内バナーデザイン
    AFFILIATE_LINK    = "AFFILIATE_LINK"     # Trip.com予約管理アフィリエイトリンク
    DASHBOARD_REPORT  = "DASHBOARD_REPORT"   # ダッシュボード・レポート
    CAMPAIGN_CENTER   = "CAMPAIGN_CENTER"    # キャンペーンセンター機能


class AffiliatePlatform(str, Enum):
    APPLE_MUSIC     = "APPLE_MUSIC"
    SPOTIFY         = "SPOTIFY"
    TRIP_COM        = "TRIP_COM"
    BOOKING_COM     = "BOOKING_COM"
    INTERNAL        = "INTERNAL"
    MULTI_PLATFORM  = "MULTI_PLATFORM"


class CampaignStatus(str, Enum):
    PROPOSED    = "PROPOSED"
    DISCUSSED   = "DISCUSSED"
    APPROVED    = "APPROVED"
    IMPLEMENTED = "IMPLEMENTED"


class VisualDeviceType(str, Enum):
    SCORE_SCANNER      = "SCORE_SCANNER"      # 楽譜スキャン→オルゴール生成
    ABSOLUTE_PITCH_MR  = "ABSOLUTE_PITCH_MR"  # 絶対音感パラメーター→MR表示
    INSTRUMENT_DEVICE  = "INSTRUMENT_DEVICE"  # 各楽器デバイス対応


class QuantumTaskType(str, Enum):
    SECURITY_TRAINING = "SECURITY_TRAINING"  # セキュリティー技術者育成
    SIMULATION_GAME   = "SIMULATION_GAME"    # 育成シミュレーションゲーム
    QUANTUM_CIRCUIT   = "QUANTUM_CIRCUIT"    # 量子回路演習


class QuantumDifficulty(str, Enum):
    BEGINNER     = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED     = "ADVANCED"
    EXPERT       = "EXPERT"


# ── Static maps ───────────────────────────────────────────────────────────────

_PPT_TRACK_LABEL: dict[PptTrack, str] = {
    PptTrack.TRACK_A: PPT_TRACK_A_LABEL,
    PptTrack.TRACK_B: PPT_TRACK_B_LABEL,
}

_AGENDA_TRACK_AFFINITY: dict[CouncilAgenda, PptTrack] = {
    CouncilAgenda.MUSIC_BANNER:     PptTrack.TRACK_B,   # 視覚×音楽
    CouncilAgenda.AFFILIATE_LINK:   PptTrack.TRACK_B,   # 予約×スコア連携
    CouncilAgenda.DASHBOARD_REPORT: PptTrack.TRACK_A,   # データ×量子分析
    CouncilAgenda.CAMPAIGN_CENTER:  PptTrack.TRACK_A,   # キャンペーン×IBM量子
}

_DIFFICULTY_CIRCUIT_DEPTH: dict[QuantumDifficulty, int] = {
    QuantumDifficulty.BEGINNER:     8,
    QuantumDifficulty.INTERMEDIATE: 12,
    QuantumDifficulty.ADVANCED:     20,
    QuantumDifficulty.EXPERT:       45,
}


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class MenteExecutive:
    player_id:     str
    role:          MenteExecutiveRole
    fiku_affinity: str                  # 司馬遼太郎『梟の城』→ SPIRAL
    division:      str                  # IBM青年本部
    ppt_track:     PptTrack
    registered_at: str


@dataclass
class CouncilProposal:
    proposal_id:          str
    agenda:               CouncilAgenda
    title:                str
    description:          str
    proposed_by:          str
    affiliate_platform:   AffiliatePlatform
    campaign_status:      CampaignStatus
    revenue_estimate_jpy: int
    ppt_track_affinity:   PptTrack
    created_at:           str


@dataclass
class VisualDeviceSpec:
    device_id:         str
    device_type:       VisualDeviceType
    instrument_family: str
    pitch_range_low:   str
    pitch_range_high:  str
    mr_display_param:  str
    osc_bpm:           int
    description:       str
    ppt_track:         PptTrack          # always TRACK_B


@dataclass
class QuantumCampaignTask:
    task_id:         str
    task_type:       QuantumTaskType
    description:     str
    difficulty:      QuantumDifficulty
    training_hours:  float
    circuit_depth:   int
    ppt_track:       PptTrack            # always TRACK_A


@dataclass
class IbmCouncilResult:
    spec_rev:                  str
    s1_milestone:              str
    total_executives:          int
    fiku_affinity:             str
    shiba_novel:               str
    total_proposals:           int
    approved_proposals:        int
    discussed_proposals:       int
    total_revenue_estimate_jpy: int
    visual_devices:            int
    quantum_tasks:             int
    track_a_tasks:             int
    track_b_devices:           int
    amagi_bonus:               float
    council_capacity:          int


# ── Session ───────────────────────────────────────────────────────────────────

class IbmExecutiveCouncilSession:
    """IBM青年本部エグゼクティブ会議セッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id      = session_id
        self.tick            = datetime.datetime.utcnow().isoformat() + "Z"
        self.executives:     list[MenteExecutive]    = []
        self.proposals:      list[CouncilProposal]   = []
        self.visual_devices: list[VisualDeviceSpec]  = []
        self.quantum_tasks:  list[QuantumCampaignTask] = []
        self.council_minutes: list[str]              = []
        self.results:        list[IbmCouncilResult]  = []
        self.session_log:    list[str]               = []

    # ── mutation ──────────────────────────────────────────────────────────────

    def register_executive(
        self,
        player_id: str,
        role:      MenteExecutiveRole,
        ppt_track: PptTrack,
    ) -> MenteExecutive:
        if len(self.executives) >= MAX_COUNCIL_EXECUTIVES:
            raise ValueError(f"MAX_COUNCIL_EXECUTIVES={MAX_COUNCIL_EXECUTIVES} reached")
        exec_ = MenteExecutive(
            player_id=player_id,
            role=role,
            fiku_affinity=SHIBA_FIKU_AFFINITY,
            division=IBM_YOUTH_DIVISION,
            ppt_track=ppt_track,
            registered_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.executives.append(exec_)
        self.session_log.append(
            f"register_executive: {player_id} role={role.value} track={ppt_track.value}"
            f" fiku={SHIBA_FIKU_AFFINITY}"
        )
        return exec_

    def add_council_proposal(
        self,
        agenda:               CouncilAgenda,
        title:                str,
        description:          str,
        proposed_by:          str,
        affiliate_platform:   AffiliatePlatform,
        campaign_status:      CampaignStatus,
        revenue_estimate_jpy: int = 0,
    ) -> CouncilProposal:
        proposal = CouncilProposal(
            proposal_id=str(uuid.uuid4())[:8],
            agenda=agenda,
            title=title,
            description=description,
            proposed_by=proposed_by,
            affiliate_platform=affiliate_platform,
            campaign_status=campaign_status,
            revenue_estimate_jpy=revenue_estimate_jpy,
            ppt_track_affinity=_AGENDA_TRACK_AFFINITY[agenda],
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.proposals.append(proposal)
        self.council_minutes.append(
            f"[{agenda.value}] {title} — {campaign_status.value}"
            f" (提案: {proposed_by}, platform: {affiliate_platform.value},"
            f" 収益見込: {revenue_estimate_jpy:,}JPY/月)"
        )
        self.session_log.append(
            f"add_proposal: {agenda.value} status={campaign_status.value}"
            f" revenue={revenue_estimate_jpy}"
        )
        return proposal

    def add_visual_device(
        self,
        device_type:       VisualDeviceType,
        instrument_family: str,
        pitch_range_low:   str,
        pitch_range_high:  str,
        mr_display_param:  str,
        osc_bpm:           int,
        description:       str,
    ) -> VisualDeviceSpec:
        device = VisualDeviceSpec(
            device_id=str(uuid.uuid4())[:8],
            device_type=device_type,
            instrument_family=instrument_family,
            pitch_range_low=pitch_range_low,
            pitch_range_high=pitch_range_high,
            mr_display_param=mr_display_param,
            osc_bpm=osc_bpm,
            description=description,
            ppt_track=PptTrack.TRACK_B,
        )
        self.visual_devices.append(device)
        self.session_log.append(
            f"add_visual_device: {device_type.value} instrument={instrument_family}"
            f" mr_param={mr_display_param} bpm={osc_bpm}"
        )
        return device

    def add_quantum_task(
        self,
        task_type:       QuantumTaskType,
        description:     str,
        difficulty:      QuantumDifficulty,
        training_hours:  float,
    ) -> QuantumCampaignTask:
        task = QuantumCampaignTask(
            task_id=str(uuid.uuid4())[:8],
            task_type=task_type,
            description=description,
            difficulty=difficulty,
            training_hours=training_hours,
            circuit_depth=_DIFFICULTY_CIRCUIT_DEPTH[difficulty],
            ppt_track=PptTrack.TRACK_A,
        )
        self.quantum_tasks.append(task)
        self.session_log.append(
            f"add_quantum_task: {task_type.value} difficulty={difficulty.value}"
            f" hours={training_hours} depth={task.circuit_depth}"
        )
        return task

    # ── computation ──────────────────────────────────────────────────────────

    def compute_council_result(self) -> IbmCouncilResult:
        approved   = [p for p in self.proposals if p.campaign_status == CampaignStatus.APPROVED]
        discussed  = [p for p in self.proposals if p.campaign_status == CampaignStatus.DISCUSSED]
        total_rev  = sum(p.revenue_estimate_jpy for p in approved)
        track_a    = [t for t in self.quantum_tasks if t.ppt_track == PptTrack.TRACK_A]
        track_b    = [d for d in self.visual_devices if d.ppt_track == PptTrack.TRACK_B]

        result = IbmCouncilResult(
            spec_rev=SPEC_REV,
            s1_milestone=S1_MILESTONE,
            total_executives=len(self.executives),
            fiku_affinity=SHIBA_FIKU_AFFINITY,
            shiba_novel=SHIBA_NOVEL,
            total_proposals=len(self.proposals),
            approved_proposals=len(approved),
            discussed_proposals=len(discussed),
            total_revenue_estimate_jpy=total_rev,
            visual_devices=len(self.visual_devices),
            quantum_tasks=len(self.quantum_tasks),
            track_a_tasks=len(track_a),
            track_b_devices=len(track_b),
            amagi_bonus=AMAGI_COUNCIL_BONUS,
            council_capacity=WATSON_COUNCIL_CAPACITY,
        )
        self.results = [result]
        self.session_log.append(
            f"compute_council_result: executives={result.total_executives}"
            f" approved={result.approved_proposals}"
            f" revenue={result.total_revenue_estimate_jpy:,}JPY"
            f" fiku={result.fiku_affinity}"
        )
        return result

    def get_session_summary(self) -> dict:
        return {
            "total_executives":     len(self.executives),
            "total_proposals":      len(self.proposals),
            "visual_devices":       len(self.visual_devices),
            "quantum_tasks":        len(self.quantum_tasks),
            "fiku_affinity":        SHIBA_FIKU_AFFINITY,
            "shiba_novel":          SHIBA_NOVEL,
            "ibm_division":         IBM_YOUTH_DIVISION,
            "amagi_council_bonus":  AMAGI_COUNCIL_BONUS,
            "watson_capacity":      WATSON_COUNCIL_CAPACITY,
        }

    def to_dict(self) -> dict:
        result = self.compute_council_result()
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "s1_milestone": S1_MILESTONE,
            "session_id":  self.session_id,
            "tick":        self.tick,
            "session_summary": self.get_session_summary(),
            "executives": [
                {
                    "player_id":     e.player_id,
                    "role":          e.role.value,
                    "fiku_affinity": e.fiku_affinity,
                    "division":      e.division,
                    "ppt_track":     e.ppt_track.value,
                    "ppt_label":     _PPT_TRACK_LABEL[e.ppt_track],
                }
                for e in self.executives
            ],
            "council_proposals": [
                {
                    "proposal_id":          p.proposal_id,
                    "agenda":               p.agenda.value,
                    "title":                p.title,
                    "description":          p.description,
                    "proposed_by":          p.proposed_by,
                    "affiliate_platform":   p.affiliate_platform.value,
                    "campaign_status":      p.campaign_status.value,
                    "revenue_estimate_jpy": p.revenue_estimate_jpy,
                    "ppt_track_affinity":   p.ppt_track_affinity.value,
                }
                for p in self.proposals
            ],
            "visual_devices": [
                {
                    "device_id":         d.device_id,
                    "device_type":       d.device_type.value,
                    "instrument_family": d.instrument_family,
                    "pitch_range":       [d.pitch_range_low, d.pitch_range_high],
                    "mr_display_param":  d.mr_display_param,
                    "osc_bpm":           d.osc_bpm,
                    "description":       d.description,
                    "ppt_track":         d.ppt_track.value,
                }
                for d in self.visual_devices
            ],
            "quantum_tasks": [
                {
                    "task_id":        t.task_id,
                    "task_type":      t.task_type.value,
                    "description":    t.description,
                    "difficulty":     t.difficulty.value,
                    "training_hours": t.training_hours,
                    "circuit_depth":  t.circuit_depth,
                    "ppt_track":      t.ppt_track.value,
                }
                for t in self.quantum_tasks
            ],
            "council_minutes": self.council_minutes,
            "results": [
                {
                    "spec_rev":                   result.spec_rev,
                    "s1_milestone":               result.s1_milestone,
                    "total_executives":           result.total_executives,
                    "fiku_affinity":              result.fiku_affinity,
                    "shiba_novel":                result.shiba_novel,
                    "total_proposals":            result.total_proposals,
                    "approved_proposals":         result.approved_proposals,
                    "discussed_proposals":        result.discussed_proposals,
                    "total_revenue_estimate_jpy": result.total_revenue_estimate_jpy,
                    "visual_devices":             result.visual_devices,
                    "quantum_tasks":              result.quantum_tasks,
                    "track_a_tasks":              result.track_a_tasks,
                    "track_b_devices":            result.track_b_devices,
                    "amagi_bonus":                result.amagi_bonus,
                    "council_capacity":           result.council_capacity,
                }
            ],
            "session_log": self.session_log,
        }


# ── Default session factory ───────────────────────────────────────────────────

def default_ibm_executive_council_session(
    session_id: str = "ibm-executive-council-default",
) -> IbmExecutiveCouncilSession:
    """IBM青年本部エグゼクティブ会議デフォルトセッション.

    4名エグゼクティブ(SPIRAL/梟の城) × 4議題 × 2視覚デバイス × 2量子タスク
    PPT-A: IBM量子キャンペーン教育育成シミュレーション
    PPT-B: Sonnet-Score視覚デバイス連携(楽譜スキャン→オルゴール / 絶対音感MR)
    """
    s = IbmExecutiveCouncilSession(session_id)

    # ── 4 executives (全員 SPIRAL / IBM青年本部) ──────────────────────────────
    s.register_executive("MENTE_CEO", MenteExecutiveRole.CEO, PptTrack.TRACK_A)
    s.register_executive("MENTE_CTO", MenteExecutiveRole.CTO, PptTrack.TRACK_B)
    s.register_executive("MENTE_CIO", MenteExecutiveRole.CIO, PptTrack.TRACK_A)
    s.register_executive("MENTE_COO", MenteExecutiveRole.COO, PptTrack.TRACK_B)

    # ── 4 council proposals (会議議題) ────────────────────────────────────────
    # 1. 音楽再生ソフト内バナーデザイン (APPROVED)
    s.add_council_proposal(
        agenda=CouncilAgenda.MUSIC_BANNER,
        title="Sonnet-Score楽曲連動バナーデザイン統合システム",
        description=(
            "Sonnet-Score楽曲に連動したバナーをApple Music等の再生画面に表示。"
            "楽曲ジャンル・BPM・FIKUアフィニティ(SPIRAL)に基づいた動的バナー生成。"
            "天城BPM820による高地ボーナス適用済みキャンペーン素材を自動配信。"
        ),
        proposed_by="MENTE_CEO",
        affiliate_platform=AffiliatePlatform.APPLE_MUSIC,
        campaign_status=CampaignStatus.APPROVED,
        revenue_estimate_jpy=125_000,
    )

    # 2. Trip.com予約管理アフィリエイトリンク (APPROVED)
    s.add_council_proposal(
        agenda=CouncilAgenda.AFFILIATE_LINK,
        title="Trip.com予約管理×スコアレコードアフィリエイトリンク自動生成",
        description=(
            "スコアレコード(.cure/.imp/.hyb)閲覧時に演奏会場周辺(例: 天城ホームステッド)"
            "のTrip.com予約リンクを自動埋め込み。演奏家の移動×宿泊×スコア台帳を統合連携。"
            "スマートコントラクトVERIFIEDスコアのみアフィリエイト対象。"
        ),
        proposed_by="MENTE_COO",
        affiliate_platform=AffiliatePlatform.TRIP_COM,
        campaign_status=CampaignStatus.APPROVED,
        revenue_estimate_jpy=95_000,
    )

    # 3. ダッシュボード・レポート (DISCUSSED)
    s.add_council_proposal(
        agenda=CouncilAgenda.DASHBOARD_REPORT,
        title="Sonnet-Score台帳×Trip.com予約統合ダッシュボード",
        description=(
            "Score Ledger(r48)台帳データ×Trip.com予約データを統合表示するダッシュボード。"
            "演奏家の移動・宿泊実績とMENTEスコア進捗を相関分析。"
            "IBM量子バックエンドによるクラスタリング×パターン予測。"
        ),
        proposed_by="MENTE_CIO",
        affiliate_platform=AffiliatePlatform.INTERNAL,
        campaign_status=CampaignStatus.DISCUSSED,
        revenue_estimate_jpy=0,
    )

    # 4. キャンペーンセンター機能 (PROPOSED)
    s.add_council_proposal(
        agenda=CouncilAgenda.CAMPAIGN_CENTER,
        title="IBM量子×Sonnet-Scoreキャンペーンセンター一元管理",
        description=(
            "Apple Music/Trip.com/その他アフィリエイトを統括するキャンペーンセンター。"
            "IBMキャンペーン×Sonnet-Scoreキャンペーンの横断管理UIを提供。"
            "PPC盤面フェイズ(開幕/中盤/終盤)に連動したキャンペーン自動発動機能。"
        ),
        proposed_by="MENTE_CTO",
        affiliate_platform=AffiliatePlatform.MULTI_PLATFORM,
        campaign_status=CampaignStatus.PROPOSED,
        revenue_estimate_jpy=0,
    )

    # ── 2 visual devices (PPT-B: 視覚デバイス連携) ────────────────────────────
    # 1. 楽譜スキャン→オルゴール生成
    s.add_visual_device(
        device_type=VisualDeviceType.SCORE_SCANNER,
        instrument_family="violin",
        pitch_range_low="C4",
        pitch_range_high="C7",
        mr_display_param="TREBLE_CLEF_OVERLAY",
        osc_bpm=120,
        description=(
            "楽譜(.cure/.imp/.hyb)をスキャンするとオルゴール音源を自動生成。"
            "FIKUアフィニティ(SPIRAL)に基づくBPM補正(×0.820天城ボーナス)を適用。"
            "MR空間上に五線譜をオーバーレイ表示。"
        ),
    )
    # 2. 絶対音感MR表示
    s.add_visual_device(
        device_type=VisualDeviceType.ABSOLUTE_PITCH_MR,
        instrument_family="piano",
        pitch_range_low="A0",
        pitch_range_high="C8",
        mr_display_param="PITCH_FREQUENCY_HUD",
        osc_bpm=108,
        description=(
            "各楽器デバイスに対応した絶対音感パラメーターをMR(複合現実)空間上にHUD表示。"
            "周波数・音名・MENTEスコア対応値をリアルタイムオーバーレイ。"
            "PPC盤面フェイズに連動したHUD色変化(開幕=青/中盤=黄/終盤=赤)。"
        ),
    )

    # ── 2 quantum tasks (PPT-A: IBM量子キャンペーン教育) ──────────────────────
    # 1. セキュリティー技術者育成
    s.add_quantum_task(
        task_type=QuantumTaskType.SECURITY_TRAINING,
        description=(
            "IBM量子暗号セキュリティー技術者育成プログラム。"
            "ZKPロール隠蔽(Amagi Principle)×量子鍵配送(QKD)×SigCipher(r45)の実践演習。"
            "circuit_depth=20(ADVANCED): BB84プロトコル × 量子テレポーテーション。"
        ),
        difficulty=QuantumDifficulty.ADVANCED,
        training_hours=40.0,
    )
    # 2. 育成シミュレーションゲーム
    s.add_quantum_task(
        task_type=QuantumTaskType.SIMULATION_GAME,
        description=(
            "QPU育成シミュレーションゲーム基礎コース。"
            "PPC盤面(21×21グリッド)×FIKU形状×量子回路の基礎を対話型ゲームで習得。"
            "circuit_depth=12(INTERMEDIATE): 重ね合わせ × 量子もつれ × 測定。"
        ),
        difficulty=QuantumDifficulty.INTERMEDIATE,
        training_hours=24.0,
    )

    s.compute_council_result()
    return s
