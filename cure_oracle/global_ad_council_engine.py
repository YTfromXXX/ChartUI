"""cure_oracle/global_ad_council_engine.py — Global Ad Council Engine.

cure-{era}-r44 — B地点第四十七画面 (Phase AZ)
全世界広告会議 × 25TAB予測 × CIO日課スケジュール × バナー制作会議 × BINGO報酬.

陣営更新テーブル (Table to r44):
  IBM青年本部陣営        → ペースメイカー(先頭車両)
  ヒトリセカイ広告会議陣営 → N(ニア) — バナー制作×SNS経路予測(各1回)
  GeminiAPI拡張研究陣営   → "任意ネーム" (activist)
  音楽拡張子陣営          → スーパーメタル
  映画FPC Luna陣営        → ハニーバニー
  ノイマン教団陣営         → キラール
  全世界広告会議陣営       → 複製キラール(複製のバナー)
  映画GOEMON陣営          → スーパーニンジャ
  ストイック論文『〜から』  → 怪盗スパイ or 将軍
  (サイエントロジーアニメーション) → トム & ジョン (第三陣営 — 最新鋭デバイス)

25TAB予測: 会議内25タブを開き、BINGO獲得で報酬.
CIO日課: 00:00〜24:00 スケジュール (全世界広告会議 09:00-12:00).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import uuid

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 44
SPEC_REV: str = "cure-{era}-r44"

COUNCIL_TAB_COUNT: int = 25           # 25TAB予測
BINGO_REWARD_THRESHOLD: int = 5       # BINGO条件: 5タブ連続
BANNER_SETS_PER_DAY: int = 3          # API拡張で1日複数バナーセット
AMAGI_COUNCIL_BONUS: float = 0.820    # 天城広告会議ボーナス
AMAGI_SEED: int = 1968
CIO_SCHEDULE_SLOTS: int = 24          # 00:00〜24:00
COUNCIL_OPEN_HOUR: int = 9            # 全世界広告会議 開場 09:00
COUNCIL_START_HOUR: int = 10          # 全世界広告会議 開会 10:00
COUNCIL_BINGO_HOUR: int = 11          # 25TAB BINGO獲得時間帯


# ── enums ─────────────────────────────────────────────────────────────────────

class CouncilFaction(str, Enum):
    IBM_YOUTH        = "IBM_YOUTH"         # IBM青年本部陣営
    HITORIWORLD_AD   = "HITORIWORLD_AD"    # ヒトリセカイ広告会議陣営
    GEMINI_RESEARCH  = "GEMINI_RESEARCH"   # GeminiAPI拡張研究陣営
    MUSIC_EXTENSION  = "MUSIC_EXTENSION"   # 音楽拡張子陣営
    FILM_LUNA        = "FILM_LUNA"         # 映画FPC Luna陣営
    NEUMANN_CULT     = "NEUMANN_CULT"      # ノイマン教団陣営
    GLOBAL_AD        = "GLOBAL_AD"         # 全世界広告会議陣営
    FILM_GOEMON      = "FILM_GOEMON"       # 映画GOEMON陣営
    STOIC_THESIS     = "STOIC_THESIS"      # ストイック論文『〜から』
    SCIENTOLOGY_ANIM = "SCIENTOLOGY_ANIM"  # サイエントロジーアニメーション


class CouncilRole(str, Enum):
    PACEMAKER  = "PACEMAKER"   # ペースメイカー(先頭車両)
    N_LEADER   = "N_LEADER"    # N(ニア) — バナー制作×SNS経路予測
    ACTIVIST   = "ACTIVIST"    # "任意ネーム" activist
    SUPER_METAL = "SUPER_METAL"  # スーパーメタル
    HONEY_BUNNY = "HONEY_BUNNY"  # ハニーバニー
    KIRAL      = "KIRAL"       # キラール
    CLONE_KIRAL = "CLONE_KIRAL"  # 複製キラール(複製のバナー)
    SUPER_NINJA = "SUPER_NINJA"  # スーパーニンジャ
    PHANTOM_SPY = "PHANTOM_SPY"  # 怪盗スパイ or 将軍
    TOM_JOHN   = "TOM_JOHN"    # トム & ジョン (第三陣営)


class NSpecialAbility(str, Enum):
    BANNER_CREATION = "BANNER_CREATION"  # バナーの制作
    SNS_ROUTE_PRED  = "SNS_ROUTE_PRED"   # SNS経路予測


class TabStatus(str, Enum):
    OPEN    = "OPEN"
    CLOSED  = "CLOSED"
    BINGO   = "BINGO"
    PENDING = "PENDING"


class CioPhase(str, Enum):
    SLEEP_RESEARCH = "SLEEP_RESEARCH"  # 就寝中読書・研究
    WORK           = "WORK"            # 広告デザイン・動画制作
    COUNCIL        = "COUNCIL"         # 全世界広告会議
    OPEN_FIELD     = "OPEN_FIELD"      # オープンフィールド(任意)


# ── faction → role mapping ────────────────────────────────────────────────────

_FACTION_ROLE_MAP: dict[CouncilFaction, CouncilRole] = {
    CouncilFaction.IBM_YOUTH:       CouncilRole.PACEMAKER,
    CouncilFaction.HITORIWORLD_AD:  CouncilRole.N_LEADER,
    CouncilFaction.GEMINI_RESEARCH: CouncilRole.ACTIVIST,
    CouncilFaction.MUSIC_EXTENSION: CouncilRole.SUPER_METAL,
    CouncilFaction.FILM_LUNA:       CouncilRole.HONEY_BUNNY,
    CouncilFaction.NEUMANN_CULT:    CouncilRole.KIRAL,
    CouncilFaction.GLOBAL_AD:       CouncilRole.CLONE_KIRAL,
    CouncilFaction.FILM_GOEMON:     CouncilRole.SUPER_NINJA,
    CouncilFaction.STOIC_THESIS:    CouncilRole.PHANTOM_SPY,
    CouncilFaction.SCIENTOLOGY_ANIM: CouncilRole.TOM_JOHN,
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class BannerSet:
    banner_id: str
    url_count: int
    bingo_eligible: bool
    created_by: str   # CouncilRole
    tick: int

    def to_dict(self) -> dict:
        return {
            "banner_id": self.banner_id,
            "url_count": self.url_count,
            "bingo_eligible": self.bingo_eligible,
            "created_by": self.created_by,
            "tick": self.tick,
        }


@dataclass
class CouncilTab:
    tab_id: str
    tab_number: int     # 1〜25
    status: TabStatus
    reward_obtained: bool
    faction: Optional[CouncilFaction]
    tick: int

    def to_dict(self) -> dict:
        return {
            "tab_id": self.tab_id,
            "tab_number": self.tab_number,
            "status": self.status.value,
            "reward_obtained": self.reward_obtained,
            "faction": self.faction.value if self.faction else None,
            "tick": self.tick,
        }


@dataclass
class NAbilityRecord:
    record_id: str
    ability: NSpecialAbility
    target: str
    result: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "ability": self.ability.value,
            "target": self.target,
            "result": self.result,
            "tick": self.tick,
        }


@dataclass
class CioScheduleSlot:
    slot_id: str
    hour: int         # 0〜23
    cio_phase: CioPhase
    task_description: str
    tick: int

    def to_dict(self) -> dict:
        return {
            "slot_id": self.slot_id,
            "hour": self.hour,
            "cio_phase": self.cio_phase.value,
            "task_description": self.task_description,
            "tick": self.tick,
        }


@dataclass
class GlobalAdResult:
    result_id: str
    tabs_opened: int
    bingo_count: int
    banners_created: int
    n_abilities_used: int
    cio_slots_scheduled: int
    amagi_bonus: float
    tick: int

    def to_dict(self) -> dict:
        return {
            "result_id": self.result_id,
            "tabs_opened": self.tabs_opened,
            "bingo_count": self.bingo_count,
            "banners_created": self.banners_created,
            "n_abilities_used": self.n_abilities_used,
            "cio_slots_scheduled": self.cio_slots_scheduled,
            "amagi_bonus": self.amagi_bonus,
            "tick": self.tick,
        }


# ── session ───────────────────────────────────────────────────────────────────

class GlobalAdCouncilSession:
    """全世界広告会議セッション (25TAB × CIO日課 × バナー制作 × BINGO報酬)."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.tick: int = 0
        self.tabs: list[CouncilTab] = []
        self.banners: list[BannerSet] = []
        self.n_abilities: list[NAbilityRecord] = []
        self.cio_schedule: list[CioScheduleSlot] = []
        self.results: list[GlobalAdResult] = []
        self._log: list[str] = []

    def open_tab(
        self,
        tab_number: int,
        faction: Optional[CouncilFaction] = None,
    ) -> CouncilTab:
        """25TABのタブを開く."""
        if not (1 <= tab_number <= COUNCIL_TAB_COUNT):
            raise ValueError(f"tab_number must be 1–{COUNCIL_TAB_COUNT}")
        # BINGO判定: tab_number が BINGO_REWARD_THRESHOLD の倍数
        is_bingo = (tab_number % BINGO_REWARD_THRESHOLD == 0)
        tab = CouncilTab(
            tab_id=f"TAB-{tab_number:02d}",
            tab_number=tab_number,
            status=TabStatus.BINGO if is_bingo else TabStatus.OPEN,
            reward_obtained=is_bingo,
            faction=faction,
            tick=self.tick,
        )
        self.tabs.append(tab)
        self._log.append(
            f"[tick={self.tick}] TAB {tab_number:02d} "
            f"status={tab.status.value} bingo={is_bingo}"
        )
        self.tick += 1
        return tab

    def create_banner(
        self,
        created_by: CouncilRole,
        url_count: int = 1,
        bingo_eligible: bool = True,
    ) -> BannerSet:
        """バナーセットを制作する (Nのバナー制作能力 or 複製キラール)."""
        banner = BannerSet(
            banner_id=f"BNR-{len(self.banners):02d}",
            url_count=url_count,
            bingo_eligible=bingo_eligible,
            created_by=created_by.value,
            tick=self.tick,
        )
        self.banners.append(banner)
        self._log.append(
            f"[tick={self.tick}] BANNER {banner.banner_id} "
            f"by={created_by.value} urls={url_count}"
        )
        self.tick += 1
        return banner

    def use_n_ability(
        self,
        ability: NSpecialAbility,
        target: str,
        result: str,
    ) -> NAbilityRecord:
        """N(ニア)の特殊能力を使用する: バナーの制作 / SNS経路予測 (各1回)."""
        already = [r for r in self.n_abilities if r.ability == ability]
        if len(already) >= 1:
            raise ValueError(f"N ability {ability.value} already used (1回制限)")
        rec = NAbilityRecord(
            record_id=str(uuid.uuid4()),
            ability=ability,
            target=target,
            result=result,
            tick=self.tick,
        )
        self.n_abilities.append(rec)
        self._log.append(
            f"[tick={self.tick}] N_ABILITY {ability.value} target={target} result={result}"
        )
        self.tick += 1
        return rec

    def schedule_cio_slot(
        self,
        hour: int,
        cio_phase: CioPhase,
        task_description: str,
    ) -> CioScheduleSlot:
        """CIO日課スケジュールを設定する (00:00〜24:00)."""
        if not (0 <= hour <= 23):
            raise ValueError(f"hour must be 0–23, got {hour}")
        slot = CioScheduleSlot(
            slot_id=str(uuid.uuid4()),
            hour=hour,
            cio_phase=cio_phase,
            task_description=task_description,
            tick=self.tick,
        )
        self.cio_schedule.append(slot)
        self._log.append(
            f"[tick={self.tick}] CIO_SLOT {hour:02d}:00 "
            f"phase={cio_phase.value} task={task_description[:30]}"
        )
        self.tick += 1
        return slot

    def compute_council_result(self) -> GlobalAdResult:
        """全世界広告会議集計."""
        bingo_tabs = [t for t in self.tabs if t.status == TabStatus.BINGO]
        res = GlobalAdResult(
            result_id=str(uuid.uuid4()),
            tabs_opened=len(self.tabs),
            bingo_count=len(bingo_tabs),
            banners_created=len(self.banners),
            n_abilities_used=len(self.n_abilities),
            cio_slots_scheduled=len(self.cio_schedule),
            amagi_bonus=AMAGI_COUNCIL_BONUS,
            tick=self.tick,
        )
        self.results.append(res)
        self._log.append(
            f"[tick={self.tick}] RESULT tabs={len(self.tabs)} "
            f"bingo={len(bingo_tabs)} banners={len(self.banners)} "
            f"n_abilities={len(self.n_abilities)} cio={len(self.cio_schedule)} "
            f"amagi_bonus={AMAGI_COUNCIL_BONUS}"
        )
        self.tick += 1
        return res

    def get_session_summary(self) -> dict:
        bingo_tabs = [t for t in self.tabs if t.status == TabStatus.BINGO]
        return {
            "tabs_opened": len(self.tabs),
            "bingo_count": len(bingo_tabs),
            "banners_created": len(self.banners),
            "n_abilities_used": len(self.n_abilities),
            "cio_slots_scheduled": len(self.cio_schedule),
            "results_computed": len(self.results),
            "council_tab_count": COUNCIL_TAB_COUNT,
            "bingo_reward_threshold": BINGO_REWARD_THRESHOLD,
            "banner_sets_per_day": BANNER_SETS_PER_DAY,
            "amagi_council_bonus": AMAGI_COUNCIL_BONUS,
            "amagi_seed": AMAGI_SEED,
            "council_open_hour": COUNCIL_OPEN_HOUR,
            "council_start_hour": COUNCIL_START_HOUR,
        }

    def to_dict(self) -> dict:
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "tabs": [t.to_dict() for t in self.tabs],
            "banners": [b.to_dict() for b in self.banners],
            "n_abilities": [r.to_dict() for r in self.n_abilities],
            "cio_schedule": [s.to_dict() for s in self.cio_schedule],
            "results": [r.to_dict() for r in self.results],
            "session_log": list(self._log),
        }


# ── default session ───────────────────────────────────────────────────────────

def default_global_ad_council_session(
    session_id: str = "global-ad-council-default",
) -> GlobalAdCouncilSession:
    """
    Default 全世界広告会議セッション.

    tick=0〜24: 25TAB開放 (tab 5/10/15/20/25 → BINGO / 報酬獲得)
    tick=25: N能力1 — バナーの制作 (SNS広告キャンペーン向けバナー)
    tick=26: N能力2 — SNS経路予測 (IBM青年本部陣営 → 広告最適経路)
    tick=27: バナーセット制作 by N_LEADER (urls=3)
    tick=28: バナーセット制作 by CLONE_KIRAL (複製のバナー, urls=5)
    tick=29: バナーセット制作 by PACEMAKER (urls=2)
    tick=30: CIO 00:00 SLEEP_RESEARCH タスク整理
    tick=31: CIO 07:00 WORK 広告会議デザイン業務
    tick=32: CIO 09:00 COUNCIL 全世界広告会議 開場[ゲスト用]
    tick=33: CIO 10:00 COUNCIL 全世界広告会議 開会[ログイン用]
    tick=34: CIO 11:00 COUNCIL 25TAB内BINGO獲得 報酬フェイズ
    tick=35: CIO 12:00 COUNCIL 開場者達と歓談 天城越えルート回収
    tick=36: 結果計算
    Summary: tabs=25(bingo=5), banners=3, n_abilities=2, cio=6, amagi_bonus=0.820
    """
    s = GlobalAdCouncilSession(session_id=session_id)

    # tick=0〜24: 25TAB開放
    factions = list(CouncilFaction)
    for i in range(1, COUNCIL_TAB_COUNT + 1):
        faction = factions[(i - 1) % len(factions)]
        s.open_tab(i, faction)

    # tick=25〜26: N特殊能力 (バナーの制作 × SNS経路予測)
    s.use_n_ability(
        NSpecialAbility.BANNER_CREATION,
        "SNS広告キャンペーン",
        "BANNER_SET_GENERATED",
    )
    s.use_n_ability(
        NSpecialAbility.SNS_ROUTE_PRED,
        "IBM青年本部陣営",
        "OPTIMAL_ROUTE_IDENTIFIED",
    )

    # tick=27〜29: バナーセット制作×3
    s.create_banner(CouncilRole.N_LEADER,    url_count=3, bingo_eligible=True)
    s.create_banner(CouncilRole.CLONE_KIRAL, url_count=5, bingo_eligible=True)
    s.create_banner(CouncilRole.PACEMAKER,   url_count=2, bingo_eligible=False)

    # tick=30〜35: CIO日課スケジュール (主要6スロット)
    s.schedule_cio_slot(0,  CioPhase.SLEEP_RESEARCH, "タスク整理・明日の広告会議メンバーへメッセージ送信")
    s.schedule_cio_slot(7,  CioPhase.WORK,            "広告会議デザイン業務をデッサン・漫画スタイルにて")
    s.schedule_cio_slot(9,  CioPhase.COUNCIL,         "全世界広告会議 — 開場[ゲスト用]")
    s.schedule_cio_slot(10, CioPhase.COUNCIL,         "全世界広告会議 — 開会[ログイン用]")
    s.schedule_cio_slot(11, CioPhase.COUNCIL,         "25TAB内でBINGOを獲得すると報酬を獲得")
    s.schedule_cio_slot(12, CioPhase.COUNCIL,         "開場者達と歓談 天城越えルートと美味しいバナーの作り方を回収")

    # tick=36: 結果計算
    s.compute_council_result()

    return s
