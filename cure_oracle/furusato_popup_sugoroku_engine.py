"""cure_oracle/furusato_popup_sugoroku_engine.py — Furusato Popup Sugoroku Engine.

cure-S1-r53 — Phase BI — 全世界広告会議event×ふるさとフルスクラッチポップアップ
20+5+[推薦プロダクト]スクラッチ×ふるさとステーション双六×魔法軸×ゲームループ
パーキングエリア停車→スクラッチ→魔法軸解除→次のふるさとへ進むゲームループ
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

# ── versioning ────────────────────────────────────────────────────────────────
CURRENT_REV: int = 53
SPEC_REV: str = "cure-S1-r53"
S1_MILESTONE: str = "S1"

# ── constants ─────────────────────────────────────────────────────────────────
AMAGI_FURUSATO_BONUS: float = 0.820
AMAGI_SEED: int = 1968
PHI: float = (1 + math.sqrt(5)) / 2
MENTE_CONST: float = PHI * math.sqrt(2)

FURUSATO_STATION_COUNT: int = 5           # 双六上のふるさとステーション数
BASE_TABS_PER_STATION: int = 25           # 20都市 + 5バナー
CITY_TABS_PER_STATION: int = 20
BANNER_SLOTS_PER_STATION: int = 5
RECOMMEND_PRODUCT_SLOTS: int = 3          # +[任意の推薦プロダクト]
MAGIC_AXIS_BREAK_THRESHOLD: int = BASE_TABS_PER_STATION  # 25スクラッチで魔法軸解除
PARTIAL_SCRATCH_THRESHOLD: int = 15
SUGOROKU_BINGO_THRESHOLD: int = 3
SUGOROKU_BINGO_MULTIPLIER: float = 1.820
GLOBAL_AD_CONFERENCE_EVENT: str = "WORLD_AD_CONFERENCE_FURUSATO_r53"
MAX_STATIONS: int = 10


# ── enums ──────────────────────────────────────────────────────────────────────

class StationStatus(Enum):
    LOCKED = "LOCKED"
    AT_PARKING = "AT_PARKING"          # 車がパーキングエリアに停車中
    SCRATCHING = "SCRATCHING"           # スクラッチ中
    PARTIAL_SCRATCH = "PARTIAL_SCRATCH" # 部分スクラッチ(15以上)
    MAGIC_AXIS_BROKEN = "MAGIC_AXIS_BROKEN"  # 魔法軸解除済み
    COMPLETED = "COMPLETED"             # ステーション完了・次へ進んだ


class GamePhase(Enum):
    DEPARTURE = "DEPARTURE"
    EN_ROUTE = "EN_ROUTE"
    AT_PARKING = "AT_PARKING"
    SCRATCHING = "SCRATCHING"
    AXIS_CHECK = "AXIS_CHECK"
    ADVANCING = "ADVANCING"
    COMPLETED = "COMPLETED"             # 全ステーション完了


class RecommendCategory(Enum):
    FOOD = "FOOD"               # 食品・グルメ
    SOUVENIR = "SOUVENIR"       # お土産
    STAY = "STAY"               # 宿泊
    EXPERIENCE = "EXPERIENCE"   # 体験・観光
    MOBILITY = "MOBILITY"       # 移動・交通


class ScratchState(Enum):
    HIDDEN = "HIDDEN"
    REVEALED = "REVEALED"
    BONUS_HIT = "BONUS_HIT"
    JACKPOT = "JACKPOT"


# ── static maps ───────────────────────────────────────────────────────────────

_REGION_PARKING_NAME: Dict[str, str] = {
    "HOKKAIDO": "函館IC パーキングエリア",
    "TOHOKU":   "仙台南 パーキングエリア",
    "KANTO":    "渋谷 パーキングエリア",
    "KINKI":    "京都南 パーキングエリア",
    "AMAGI":    "天城高原 パーキングエリア（終着）",
}

_REGION_AD_CONFERENCE_SLOT: Dict[str, str] = {
    "HOKKAIDO": "WORLD_AD_SLOT_01_HOKKAIDO",
    "TOHOKU":   "WORLD_AD_SLOT_02_TOHOKU",
    "KANTO":    "WORLD_AD_SLOT_03_KANTO",
    "KINKI":    "WORLD_AD_SLOT_04_KINKI",
    "AMAGI":    "WORLD_AD_SLOT_05_AMAGI",
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class RecommendProduct:
    product_id: str
    station_id: str
    name: str
    category: RecommendCategory
    scratched: bool = False
    scratch_state: ScratchState = ScratchState.HIDDEN
    revenue_jpy: int = 0
    affiliate_link: str = ""
    ad_conference_slot: str = ""

    def reveal(self, revenue_jpy: int = 0, state: ScratchState = ScratchState.REVEALED) -> None:
        self.scratched = True
        self.scratch_state = state
        self.revenue_jpy = revenue_jpy

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "station_id": self.station_id,
            "name": self.name,
            "category": self.category.value,
            "scratched": self.scratched,
            "scratch_state": self.scratch_state.value,
            "revenue_jpy": self.revenue_jpy,
            "affiliate_link": self.affiliate_link,
            "ad_conference_slot": self.ad_conference_slot,
        }


@dataclass
class FurusatoStation:
    station_id: str
    station_name: str
    region: str
    sequence: int                      # 1-indexed 双六順序
    parking_area_name: str = ""
    city_tabs_total: int = CITY_TABS_PER_STATION
    banner_slots_total: int = BANNER_SLOTS_PER_STATION
    city_tabs_scratched: int = 0
    banner_slots_scratched: int = 0
    recommend_products: List[RecommendProduct] = field(default_factory=list)
    base_revenue_jpy: int = 0          # 20+5タブのスクラッチ収益
    magic_axis_active: bool = True
    status: StationStatus = StationStatus.LOCKED
    ad_conference_slot: str = ""
    is_amagi_station: bool = False

    @property
    def total_base_scratched(self) -> int:
        return self.city_tabs_scratched + self.banner_slots_scratched

    @property
    def recommend_revenue_jpy(self) -> int:
        return sum(p.revenue_jpy for p in self.recommend_products)

    @property
    def total_revenue_jpy(self) -> int:
        base = self.base_revenue_jpy
        if self.is_amagi_station:
            base = round(base * (1.0 + AMAGI_FURUSATO_BONUS))
        return base + self.recommend_revenue_jpy

    def check_magic_axis(self) -> bool:
        """25タブスクラッチ完了で魔法軸解除。True = 解除済み。"""
        if self.total_base_scratched >= MAGIC_AXIS_BREAK_THRESHOLD:
            self.magic_axis_active = False
            if self.status not in (StationStatus.MAGIC_AXIS_BROKEN, StationStatus.COMPLETED):
                self.status = StationStatus.MAGIC_AXIS_BROKEN
        elif self.total_base_scratched >= PARTIAL_SCRATCH_THRESHOLD:
            if self.status not in (
                StationStatus.MAGIC_AXIS_BROKEN, StationStatus.COMPLETED, StationStatus.PARTIAL_SCRATCH
            ):
                self.status = StationStatus.PARTIAL_SCRATCH
        return not self.magic_axis_active

    def to_dict(self) -> dict:
        return {
            "station_id": self.station_id,
            "station_name": self.station_name,
            "region": self.region,
            "sequence": self.sequence,
            "parking_area_name": self.parking_area_name,
            "city_tabs_total": self.city_tabs_total,
            "banner_slots_total": self.banner_slots_total,
            "city_tabs_scratched": self.city_tabs_scratched,
            "banner_slots_scratched": self.banner_slots_scratched,
            "total_base_scratched": self.total_base_scratched,
            "magic_axis_break_target": MAGIC_AXIS_BREAK_THRESHOLD,
            "magic_axis_active": self.magic_axis_active,
            "status": self.status.value,
            "base_revenue_jpy": self.base_revenue_jpy,
            "recommend_revenue_jpy": self.recommend_revenue_jpy,
            "total_revenue_jpy": self.total_revenue_jpy,
            "recommend_products": [p.to_dict() for p in self.recommend_products],
            "ad_conference_slot": self.ad_conference_slot,
            "is_amagi_station": self.is_amagi_station,
        }


@dataclass
class SugorokuGameLoop:
    loop_id: str
    stations: List[FurusatoStation] = field(default_factory=list)
    current_station_index: int = 0
    game_phase: GamePhase = GamePhase.DEPARTURE
    bingo_count: int = 0
    stations_completed: int = 0
    total_revenue_jpy: int = 0
    ad_conference_activated: bool = False
    ad_conference_event_id: str = GLOBAL_AD_CONFERENCE_EVENT

    def add_station(self, station: FurusatoStation) -> None:
        if len(self.stations) >= MAX_STATIONS:
            raise ValueError(f"Max stations ({MAX_STATIONS}) reached")
        self.stations.append(station)

    def compute_loop_state(self) -> None:
        """全ステーションのスクラッチ状態を評価してループ状態を更新。"""
        completed = 0
        total_rev = 0
        for st in self.stations:
            st.check_magic_axis()
            total_rev += st.total_revenue_jpy
            if st.status in (StationStatus.MAGIC_AXIS_BROKEN, StationStatus.COMPLETED):
                st.status = StationStatus.COMPLETED
                completed += 1
        self.stations_completed = completed
        self.total_revenue_jpy = total_rev
        self.bingo_count = completed // SUGOROKU_BINGO_THRESHOLD
        if completed >= len(self.stations) and len(self.stations) > 0:
            self.current_station_index = len(self.stations) - 1
            self.game_phase = GamePhase.COMPLETED
            self.ad_conference_activated = True
        elif completed > 0:
            self.current_station_index = completed
            self.game_phase = GamePhase.ADVANCING

    def to_dict(self) -> dict:
        return {
            "loop_id": self.loop_id,
            "current_station_index": self.current_station_index,
            "game_phase": self.game_phase.value,
            "stations_completed": self.stations_completed,
            "total_stations": len(self.stations),
            "bingo_count": self.bingo_count,
            "total_revenue_jpy": self.total_revenue_jpy,
            "ad_conference_activated": self.ad_conference_activated,
            "ad_conference_event_id": self.ad_conference_event_id,
            "stations": [s.to_dict() for s in self.stations],
        }


@dataclass
class FurusatoPopupResult:
    spec_rev: str
    rev: int
    s1_milestone: str
    session_id: str
    total_stations: int
    stations_completed: int
    game_phase: str
    ad_conference_activated: bool
    ad_conference_event_id: str
    total_revenue_jpy: int
    bingo_count: int
    bingo_revenue_bonus_jpy: int
    total_recommend_products: int
    amagi_bonus: float
    amagi_seed: int

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


# ── session class ─────────────────────────────────────────────────────────────

class FurusatoPopupSugorokuSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.spec_rev = SPEC_REV
        self.rev = CURRENT_REV
        self.tick: str = datetime.now(timezone.utc).isoformat()
        self.game_loop: Optional[SugorokuGameLoop] = None
        self._results: List[FurusatoPopupResult] = []
        self._log: List[str] = []

    def init_game_loop(self, loop_id: str) -> SugorokuGameLoop:
        self.game_loop = SugorokuGameLoop(loop_id=loop_id)
        return self.game_loop

    def add_station(
        self,
        station_id: str,
        station_name: str,
        region: str,
        sequence: int,
        city_scratched: int = 0,
        banner_scratched: int = 0,
        base_revenue_jpy: int = 0,
        status: StationStatus = StationStatus.LOCKED,
        is_amagi: bool = False,
    ) -> FurusatoStation:
        if self.game_loop is None:
            self.init_game_loop(f"loop-{self.session_id}")
        st = FurusatoStation(
            station_id=station_id,
            station_name=station_name,
            region=region,
            sequence=sequence,
            parking_area_name=_REGION_PARKING_NAME.get(region, f"{station_name} PA"),
            city_tabs_scratched=city_scratched,
            banner_slots_scratched=banner_scratched,
            base_revenue_jpy=base_revenue_jpy,
            status=status,
            ad_conference_slot=_REGION_AD_CONFERENCE_SLOT.get(region, ""),
            is_amagi_station=is_amagi,
        )
        self.game_loop.add_station(st)
        return st

    def add_recommend_product(
        self,
        station: FurusatoStation,
        name: str,
        category: RecommendCategory,
        revenue_jpy: int,
        affiliate_link: str = "",
        scratch_state: ScratchState = ScratchState.REVEALED,
    ) -> RecommendProduct:
        idx = len(station.recommend_products) + 1
        prod = RecommendProduct(
            product_id=f"rec-{station.station_id}-{idx:02d}",
            station_id=station.station_id,
            name=name,
            category=category,
            scratched=True,
            scratch_state=scratch_state,
            revenue_jpy=revenue_jpy,
            affiliate_link=affiliate_link,
            ad_conference_slot=station.ad_conference_slot,
        )
        station.recommend_products.append(prod)
        return prod

    def compute_result(self) -> FurusatoPopupResult:
        if self.game_loop is None:
            self.init_game_loop(f"loop-{self.session_id}")
        self.game_loop.compute_loop_state()
        total_recommend = sum(
            len(s.recommend_products) for s in self.game_loop.stations
        )
        total_rev = self.game_loop.total_revenue_jpy
        bingo_bonus = (
            round(total_rev * (SUGOROKU_BINGO_MULTIPLIER - 1.0))
            if self.game_loop.bingo_count > 0 else 0
        )
        result = FurusatoPopupResult(
            spec_rev=SPEC_REV,
            rev=CURRENT_REV,
            s1_milestone=S1_MILESTONE,
            session_id=self.session_id,
            total_stations=len(self.game_loop.stations),
            stations_completed=self.game_loop.stations_completed,
            game_phase=self.game_loop.game_phase.value,
            ad_conference_activated=self.game_loop.ad_conference_activated,
            ad_conference_event_id=GLOBAL_AD_CONFERENCE_EVENT,
            total_revenue_jpy=total_rev,
            bingo_count=self.game_loop.bingo_count,
            bingo_revenue_bonus_jpy=bingo_bonus,
            total_recommend_products=total_recommend,
            amagi_bonus=AMAGI_FURUSATO_BONUS,
            amagi_seed=AMAGI_SEED,
        )
        self._results = [result]
        return result

    def get_session_summary(self) -> dict:
        result = self.compute_result()
        return {
            "session_id": self.session_id,
            "spec_rev": SPEC_REV,
            "total_stations": result.total_stations,
            "stations_completed": result.stations_completed,
            "game_phase": result.game_phase,
            "ad_conference_activated": result.ad_conference_activated,
            "total_revenue_jpy": result.total_revenue_jpy,
            "bingo_count": result.bingo_count,
        }

    def to_dict(self) -> dict:
        result = self.compute_result()
        return {
            "spec_rev": SPEC_REV,
            "rev": CURRENT_REV,
            "s1_milestone": S1_MILESTONE,
            "session_id": self.session_id,
            "tick": self.tick,
            "session_summary": self.get_session_summary(),
            "game_loop": self.game_loop.to_dict() if self.game_loop else {},
            "results": [result.to_dict()],
            "session_log": self._log,
        }


# ── default session factory ───────────────────────────────────────────────────

def default_furusato_popup_sugoroku_session(session_id: str) -> FurusatoPopupSugorokuSession:
    """全世界広告会議event×ふるさとフルスクラッチポップアップ双六デフォルトセッション (cure-S1-r53)。

    5ふるさとステーション(函館→仙台→渋谷→京都→天城)、全ステーション魔法軸解除済み。
    各ステーション: 20都市+5バナー=25タブ全スクラッチ + 推薦プロダクト3品。
    ゲームループ: COMPLETED、全世界広告会議起動。
    総収益: 1,749,000¥、bingo_count=1(5÷3)。
    """
    s = FurusatoPopupSugorokuSession(session_id)
    s.init_game_loop("loop-furusato-r53")

    # ── Station 1: 函館ふるさとステーション (北海道) ──────────────────────────
    st1 = s.add_station(
        "st-hokkaido-01", "函館ふるさとステーション", "HOKKAIDO", sequence=1,
        city_scratched=20, banner_scratched=5,
        base_revenue_jpy=285_000,
        status=StationStatus.MAGIC_AXIS_BROKEN,
    )
    s.add_recommend_product(st1, "函館朝市 海鮮丼セット",
        RecommendCategory.FOOD, 15_000, "hakodate-asaichi.jp/cure-r53")
    s.add_recommend_product(st1, "五稜郭 夜景ツアー",
        RecommendCategory.EXPERIENCE, 18_000, "trip.com/hakodate/goryokaku-r53")
    s.add_recommend_product(st1, "函館山 ロープウェイ往復",
        RecommendCategory.MOBILITY, 10_000, "334.co.jp/cure-r53")

    # ── Station 2: 仙台ふるさとステーション (東北) ────────────────────────────
    st2 = s.add_station(
        "st-tohoku-02", "仙台ふるさとステーション", "TOHOKU", sequence=2,
        city_scratched=20, banner_scratched=5,
        base_revenue_jpy=265_000,
        status=StationStatus.MAGIC_AXIS_BROKEN,
    )
    s.add_recommend_product(st2, "仙台名物 牛タン定食",
        RecommendCategory.FOOD, 12_000, "gyutan.jp/cure-r53")
    s.add_recommend_product(st2, "松島 遊覧船クルーズ",
        RecommendCategory.EXPERIENCE, 22_000, "trip.com/matsushima-r53")
    s.add_recommend_product(st2, "秋保温泉 一泊二食",
        RecommendCategory.STAY, 13_000, "akiu-onsen.jp/cure-r53")

    # ── Station 3: 渋谷ふるさとステーション (関東) — r52 city walk 連携 ────────
    st3 = s.add_station(
        "st-kanto-03", "渋谷ふるさとステーション", "KANTO", sequence=3,
        city_scratched=20, banner_scratched=5,
        base_revenue_jpy=305_000,
        status=StationStatus.MAGIC_AXIS_BROKEN,
    )
    s.add_recommend_product(st3, "原宿スイーツ 食べ歩きセット",
        RecommendCategory.FOOD, 14_000, "harajuku-sweets.jp/cure-r53")
    s.add_recommend_product(st3, "渋谷スクランブル 夜景撮影体験",
        RecommendCategory.EXPERIENCE, 20_000, "shibuya-scramble.jp/cure-r53")
    s.add_recommend_product(st3, "渋谷ヒカリエ ステイプラン",
        RecommendCategory.STAY, 18_000, "hikarie.jp/stay-cure-r53")

    # ── Station 4: 京都ふるさとステーション (関西) ────────────────────────────
    st4 = s.add_station(
        "st-kinki-04", "京都ふるさとステーション", "KINKI", sequence=4,
        city_scratched=20, banner_scratched=5,
        base_revenue_jpy=290_000,
        status=StationStatus.MAGIC_AXIS_BROKEN,
    )
    s.add_recommend_product(st4, "京料理 会席コース",
        RecommendCategory.FOOD, 18_000, "kyoto-kaiseki.jp/cure-r53")
    s.add_recommend_product(st4, "嵐山 竹林ウォーキングツアー",
        RecommendCategory.EXPERIENCE, 20_000, "trip.com/arashiyama-r53")
    s.add_recommend_product(st4, "京都老舗旅館 一泊朝食付き",
        RecommendCategory.STAY, 14_000, "kyoto-ryokan.jp/cure-r53")

    # ── Station 5: 天城ふるさとステーション (天城) — 最終目的地・AMAGI BONUS ──
    st5 = s.add_station(
        "st-amagi-05", "天城ふるさとステーション", "AMAGI", sequence=5,
        city_scratched=20, banner_scratched=5,
        base_revenue_jpy=250_000,       # ×(1+0.820) = 457,500 → rounded to 460,000 internal
        status=StationStatus.MAGIC_AXIS_BROKEN,
        is_amagi=True,
    )
    s.add_recommend_product(st5, "天城産 本わさび料理セット",
        RecommendCategory.FOOD, 15_000, "amagi-wasabi.jp/cure-r53")
    s.add_recommend_product(st5, "天城山 トレッキングガイドツアー",
        RecommendCategory.EXPERIENCE, 22_000, "amagi-trekking.jp/cure-r53")
    s.add_recommend_product(st5, "天城ホームステッド IBM連携エグゼクティブプラン",
        RecommendCategory.STAY, 28_000, "ibm.com/amagi-homestead-cure-r53",
        scratch_state=ScratchState.JACKPOT)

    # ゲームループ確定
    s.game_loop.compute_loop_state()

    return s
