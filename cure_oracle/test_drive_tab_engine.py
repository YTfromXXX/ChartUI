"""cure_oracle/test_drive_tab_engine.py — Test Drive Tab Engine.

cure-S1-r52 — Phase BH — カーナビ版テストドライブ×25タブゲーム×魔法陣×全世界広告会議
20都市ゾーン+5バナースロット=25タブ、魔法陣風ゲーム連携、グローバル広告会議起動
"""
from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

# ── versioning ────────────────────────────────────────────────────────────────
CURRENT_REV: int = 52
SPEC_REV: str = "cure-S1-r52"
S1_MILESTONE: str = "S1"

# ── constants ─────────────────────────────────────────────────────────────────
AMAGI_DRIVE_BONUS: float = 0.820
AMAGI_SEED: int = 1968
PHI: float = (1 + math.sqrt(5)) / 2
MENTE_CONST: float = PHI * math.sqrt(2)

CITY_GRID_SIZE: int = 20                           # 都市空間タブ数
BANNER_SLOTS: int = 5                              # バナースロット数
TOTAL_TABS: int = CITY_GRID_SIZE + BANNER_SLOTS    # = 25

MAGIC_CIRCLE_THRESHOLD: int = TOTAL_TABS           # 全25タブ → 魔法陣完全起動
PARTIAL_CIRCLE_THRESHOLD: int = 15                 # 部分起動閾値
BINGO_DRIVE_THRESHOLD: int = 3
DRIVE_BINGO_MULTIPLIER: float = 1.820
GLOBAL_AD_CONFERENCE_ID: str = "WORLD_AD_CONFERENCE_r52"
MAX_DRIVE_ROUTES: int = 10


# ── enums ──────────────────────────────────────────────────────────────────────

class TabType(Enum):
    CITY_ZONE = "CITY_ZONE"
    BANNER_SLOT = "BANNER_SLOT"


class NavZoneShape(Enum):
    LINE = "LINE"           # 街路
    CIRCLE = "CIRCLE"       # 広場
    CROSS = "CROSS"         # 交差点
    TRIANGLE = "TRIANGLE"   # ランドマーク
    SPIRAL = "SPIRAL"       # 商店街
    KNOT = "KNOT"           # 結節点
    MOUNTAIN = "MOUNTAIN"   # 高地


class BannerProduct(Enum):
    APPLE_MUSIC = "APPLE_MUSIC"
    TRIP_COM = "TRIP_COM"
    LOCAL_RETAIL = "LOCAL_RETAIL"
    IBM_QUANTUM = "IBM_QUANTUM"
    MULTI_AD = "MULTI_AD"


class DrivePhase(Enum):
    DEPARTURE = "DEPARTURE"
    EN_ROUTE = "EN_ROUTE"
    WAYPOINT_STOP = "WAYPOINT_STOP"
    DESTINATION = "DESTINATION"
    COMPLETE = "COMPLETE"


class MagicCircleStatus(Enum):
    INCOMPLETE = "INCOMPLETE"
    PARTIAL = "PARTIAL"              # >= PARTIAL_CIRCLE_THRESHOLD tabs
    ACTIVATED = "ACTIVATED"          # all TOTAL_TABS activated
    WORLD_CONFERENCE = "WORLD_CONFERENCE"  # activated + all banner slots


# ── static maps ───────────────────────────────────────────────────────────────

_ZONE_NAV_HINT: Dict[NavZoneShape, str] = {
    NavZoneShape.LINE:     "直進ルート — 街路を一直線に走行",
    NavZoneShape.CIRCLE:   "ロータリー進入 — 広場を時計回りに周回",
    NavZoneShape.CROSS:    "十字交差点 — 信号待ち後に直進または右左折",
    NavZoneShape.TRIANGLE: "ランドマーク到着 — 目的地周辺駐車場へ",
    NavZoneShape.SPIRAL:   "商店街スパイラル — 速度落として徐行",
    NavZoneShape.KNOT:     "結節点 — 複数路線乗り換えハブ",
    NavZoneShape.MOUNTAIN: "高地ルート — 急勾配注意、天城高地ボーナスゾーン",
}

_BANNER_AFFILIATE_BASE: Dict[BannerProduct, str] = {
    BannerProduct.APPLE_MUSIC:  "music.apple.com/jp/cure-r52",
    BannerProduct.TRIP_COM:     "trip.com/package/japan-cure-r52",
    BannerProduct.LOCAL_RETAIL: "local.retail.jp/cure-coupon-r52",
    BannerProduct.IBM_QUANTUM:  "ibm.com/quantum/cure-network-r52",
    BannerProduct.MULTI_AD:     "worldad.cure-s1-r52.global",
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class TabCell:
    tab_id: str
    tab_index: int
    tab_type: TabType
    location_name: str
    zone_shape: Optional[NavZoneShape] = None
    banner_product: Optional[BannerProduct] = None
    activated: bool = False
    visit_count: int = 0
    affiliate_revenue_jpy: int = 0
    affiliate_link: str = ""

    def to_dict(self) -> dict:
        return {
            "tab_id": self.tab_id,
            "tab_index": self.tab_index,
            "tab_type": self.tab_type.value,
            "location_name": self.location_name,
            "zone_shape": self.zone_shape.value if self.zone_shape else None,
            "banner_product": self.banner_product.value if self.banner_product else None,
            "activated": self.activated,
            "visit_count": self.visit_count,
            "affiliate_revenue_jpy": self.affiliate_revenue_jpy,
            "affiliate_link": self.affiliate_link,
        }


@dataclass
class TestDriveWaypoint:
    waypoint_id: str
    tab_id: str
    sequence: int
    location_name: str
    zone_shape: Optional[NavZoneShape]
    nav_hint: str
    distance_from_prev_km: float = 0.0

    def to_dict(self) -> dict:
        return {
            "waypoint_id": self.waypoint_id,
            "tab_id": self.tab_id,
            "sequence": self.sequence,
            "location_name": self.location_name,
            "zone_shape": self.zone_shape.value if self.zone_shape else None,
            "nav_hint": self.nav_hint,
            "distance_from_prev_km": self.distance_from_prev_km,
        }


@dataclass
class TestDriveRoute:
    route_id: str
    driver_id: str
    phase: DrivePhase = DrivePhase.COMPLETE
    waypoints: List[TestDriveWaypoint] = field(default_factory=list)
    total_distance_km: float = 0.0
    bingo_count: int = 0
    activated_tab_ids: List[str] = field(default_factory=list)

    def add_waypoint(
        self,
        tab_id: str,
        sequence: int,
        location_name: str,
        zone_shape: Optional[NavZoneShape],
        distance_km: float = 0.0,
    ) -> TestDriveWaypoint:
        hint = _ZONE_NAV_HINT.get(zone_shape, "") if zone_shape else ""
        wp = TestDriveWaypoint(
            waypoint_id=f"wp-{self.route_id}-{sequence:02d}",
            tab_id=tab_id,
            sequence=sequence,
            location_name=location_name,
            zone_shape=zone_shape,
            nav_hint=hint,
            distance_from_prev_km=distance_km,
        )
        self.waypoints.append(wp)
        self.total_distance_km = round(self.total_distance_km + distance_km, 3)
        if tab_id not in self.activated_tab_ids:
            self.activated_tab_ids.append(tab_id)
        self.bingo_count = len(self.activated_tab_ids) // BINGO_DRIVE_THRESHOLD
        return wp

    def to_dict(self) -> dict:
        return {
            "route_id": self.route_id,
            "driver_id": self.driver_id,
            "phase": self.phase.value,
            "waypoints": [w.to_dict() for w in self.waypoints],
            "total_distance_km": self.total_distance_km,
            "bingo_count": self.bingo_count,
            "activated_tab_count": len(self.activated_tab_ids),
            "activated_tab_ids": self.activated_tab_ids,
        }


@dataclass
class MagicCircleBoard:
    board_id: str
    tabs: List[TabCell] = field(default_factory=list)
    status: MagicCircleStatus = MagicCircleStatus.INCOMPLETE
    conference_mode: bool = False
    activated_count: int = 0
    total_ad_revenue_jpy: int = 0
    amagi_bonus_applied: float = AMAGI_DRIVE_BONUS

    def update_status(self) -> None:
        self.activated_count = sum(1 for t in self.tabs if t.activated)
        self.total_ad_revenue_jpy = sum(t.affiliate_revenue_jpy for t in self.tabs)
        banner_activated = sum(
            1 for t in self.tabs
            if t.tab_type == TabType.BANNER_SLOT and t.activated
        )
        if self.activated_count >= MAGIC_CIRCLE_THRESHOLD and banner_activated >= BANNER_SLOTS:
            self.status = MagicCircleStatus.WORLD_CONFERENCE
            self.conference_mode = True
        elif self.activated_count >= MAGIC_CIRCLE_THRESHOLD:
            self.status = MagicCircleStatus.ACTIVATED
        elif self.activated_count >= PARTIAL_CIRCLE_THRESHOLD:
            self.status = MagicCircleStatus.PARTIAL
        else:
            self.status = MagicCircleStatus.INCOMPLETE

    def to_dict(self) -> dict:
        return {
            "board_id": self.board_id,
            "total_tabs": len(self.tabs),
            "city_tabs": sum(1 for t in self.tabs if t.tab_type == TabType.CITY_ZONE),
            "banner_tabs": sum(1 for t in self.tabs if t.tab_type == TabType.BANNER_SLOT),
            "activated_count": self.activated_count,
            "status": self.status.value,
            "conference_mode": self.conference_mode,
            "total_ad_revenue_jpy": self.total_ad_revenue_jpy,
            "amagi_bonus_applied": self.amagi_bonus_applied,
            "tabs": [t.to_dict() for t in self.tabs],
        }


@dataclass
class GlobalAdConference:
    conference_id: str
    banner_activations: Dict[str, int] = field(default_factory=dict)
    magic_circle_status: MagicCircleStatus = MagicCircleStatus.INCOMPLETE
    world_conference_triggered: bool = False
    total_global_revenue_jpy: int = 0
    bingo_bonus_jpy: int = 0

    def activate_banner(self, product: BannerProduct, revenue_jpy: int) -> None:
        key = product.value
        self.banner_activations[key] = self.banner_activations.get(key, 0) + revenue_jpy
        self.total_global_revenue_jpy += revenue_jpy

    def compute_bingo_bonus(self) -> int:
        self.bingo_bonus_jpy = round(
            self.total_global_revenue_jpy * (DRIVE_BINGO_MULTIPLIER - 1.0)
        )
        return self.bingo_bonus_jpy

    def to_dict(self) -> dict:
        return {
            "conference_id": self.conference_id,
            "banner_activations": self.banner_activations,
            "magic_circle_status": self.magic_circle_status.value,
            "world_conference_triggered": self.world_conference_triggered,
            "total_global_revenue_jpy": self.total_global_revenue_jpy,
            "bingo_bonus_jpy": self.bingo_bonus_jpy,
        }


@dataclass
class TestDriveTabResult:
    spec_rev: str
    rev: int
    s1_milestone: str
    session_id: str
    total_tabs: int
    city_tabs: int
    banner_tabs: int
    activated_tabs: int
    magic_circle_status: str
    world_conference_triggered: bool
    total_drive_routes: int
    total_bingo_count: int
    total_ad_revenue_jpy: int
    bingo_revenue_bonus_jpy: int
    amagi_bonus: float
    amagi_seed: int
    global_conference_id: str

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


# ── session class ─────────────────────────────────────────────────────────────

class TestDriveTabSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.spec_rev = SPEC_REV
        self.rev = CURRENT_REV
        self.tick: str = datetime.now(timezone.utc).isoformat()
        self.board: Optional[MagicCircleBoard] = None
        self.drive_routes: List[TestDriveRoute] = []
        self.ad_conference: Optional[GlobalAdConference] = None
        self._results: List[TestDriveTabResult] = []
        self._log: List[str] = []

    def init_board(self) -> MagicCircleBoard:
        self.board = MagicCircleBoard(board_id=f"board-{self.session_id}")
        return self.board

    def add_tab(
        self,
        tab_index: int,
        tab_type: TabType,
        location_name: str,
        zone_shape: Optional[NavZoneShape] = None,
        banner_product: Optional[BannerProduct] = None,
        activated: bool = False,
        revenue_jpy: int = 0,
        affiliate_link: str = "",
    ) -> TabCell:
        if self.board is None:
            self.init_board()
        tab = TabCell(
            tab_id=f"tab-{tab_index:02d}",
            tab_index=tab_index,
            tab_type=tab_type,
            location_name=location_name,
            zone_shape=zone_shape,
            banner_product=banner_product,
            activated=activated,
            visit_count=1 if activated else 0,
            affiliate_revenue_jpy=revenue_jpy if activated else 0,
            affiliate_link=affiliate_link,
        )
        self.board.tabs.append(tab)
        return tab

    def add_drive_route(
        self,
        route_id: str,
        driver_id: str,
        phase: DrivePhase = DrivePhase.COMPLETE,
    ) -> TestDriveRoute:
        if len(self.drive_routes) >= MAX_DRIVE_ROUTES:
            raise ValueError(f"Max drive routes ({MAX_DRIVE_ROUTES}) reached")
        route = TestDriveRoute(route_id=route_id, driver_id=driver_id, phase=phase)
        self.drive_routes.append(route)
        return route

    def init_conference(self) -> GlobalAdConference:
        self.ad_conference = GlobalAdConference(conference_id=GLOBAL_AD_CONFERENCE_ID)
        return self.ad_conference

    def compute_result(self) -> TestDriveTabResult:
        if self.board is None:
            self.init_board()
        self.board.update_status()

        total_bingo = sum(r.bingo_count for r in self.drive_routes)
        total_revenue = self.board.total_ad_revenue_jpy
        bingo_bonus = round(total_revenue * (DRIVE_BINGO_MULTIPLIER - 1.0)) if total_bingo > 0 else 0

        if self.ad_conference:
            self.ad_conference.magic_circle_status = self.board.status
            self.ad_conference.world_conference_triggered = self.board.conference_mode
            self.ad_conference.total_global_revenue_jpy = total_revenue
            self.ad_conference.compute_bingo_bonus()

        result = TestDriveTabResult(
            spec_rev=SPEC_REV,
            rev=CURRENT_REV,
            s1_milestone=S1_MILESTONE,
            session_id=self.session_id,
            total_tabs=len(self.board.tabs),
            city_tabs=sum(1 for t in self.board.tabs if t.tab_type == TabType.CITY_ZONE),
            banner_tabs=sum(1 for t in self.board.tabs if t.tab_type == TabType.BANNER_SLOT),
            activated_tabs=self.board.activated_count,
            magic_circle_status=self.board.status.value,
            world_conference_triggered=self.board.conference_mode,
            total_drive_routes=len(self.drive_routes),
            total_bingo_count=total_bingo,
            total_ad_revenue_jpy=total_revenue,
            bingo_revenue_bonus_jpy=bingo_bonus,
            amagi_bonus=AMAGI_DRIVE_BONUS,
            amagi_seed=AMAGI_SEED,
            global_conference_id=GLOBAL_AD_CONFERENCE_ID,
        )
        self._results = [result]
        return result

    def get_session_summary(self) -> dict:
        result = self.compute_result()
        return {
            "session_id": self.session_id,
            "spec_rev": SPEC_REV,
            "total_tabs": result.total_tabs,
            "activated_tabs": result.activated_tabs,
            "magic_circle_status": result.magic_circle_status,
            "world_conference": result.world_conference_triggered,
            "drive_routes": result.total_drive_routes,
            "bingo_count": result.total_bingo_count,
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
            "magic_circle_board": self.board.to_dict() if self.board else {},
            "drive_routes": [r.to_dict() for r in self.drive_routes],
            "ad_conference": self.ad_conference.to_dict() if self.ad_conference else {},
            "results": [result.to_dict()],
            "session_log": self._log,
        }


# ── default session factory ───────────────────────────────────────────────────

def default_test_drive_tab_session(session_id: str) -> TestDriveTabSession:
    """渋谷エリア×全世界広告会議 — 25タブ魔法陣デフォルトセッション (cure-S1-r52)。

    20都市ゾーン(FIKU全7形状) + 5バナースロット = 25タブ全起動 → WORLD_CONFERENCE。
    カーナビ版テストドライブルート7経由地点、bingo_count=2(7//3)。
    """
    s = TestDriveTabSession(session_id)
    s.init_board()

    # ── 都市ゾーン: 20タブ (tabs 01–20) ──
    # LINE×3 (街路)
    s.add_tab(1,  TabType.CITY_ZONE, "渋谷ストリート",     NavZoneShape.LINE,     activated=True,  revenue_jpy=8_200)
    s.add_tab(2,  TabType.CITY_ZONE, "表参道通り",          NavZoneShape.LINE,     activated=True,  revenue_jpy=6_500)
    s.add_tab(3,  TabType.CITY_ZONE, "青山大通り",          NavZoneShape.LINE,     activated=True,  revenue_jpy=7_800)
    # CIRCLE×3 (広場)
    s.add_tab(4,  TabType.CITY_ZONE, "ハチ公広場",          NavZoneShape.CIRCLE,   activated=True,  revenue_jpy=15_800)
    s.add_tab(5,  TabType.CITY_ZONE, "明治神宮外苑",        NavZoneShape.CIRCLE,   activated=True,  revenue_jpy=12_400)
    s.add_tab(6,  TabType.CITY_ZONE, "表参道ヒルズ前",      NavZoneShape.CIRCLE,   activated=True,  revenue_jpy=18_200)
    # CROSS×3 (交差点)
    s.add_tab(7,  TabType.CITY_ZONE, "神宮前交差点",        NavZoneShape.CROSS,    activated=True,  revenue_jpy=9_600)
    s.add_tab(8,  TabType.CITY_ZONE, "渋谷スクランブル",    NavZoneShape.CROSS,    activated=True,  revenue_jpy=11_000)
    s.add_tab(9,  TabType.CITY_ZONE, "青山一丁目",          NavZoneShape.CROSS,    activated=True,  revenue_jpy=8_800)
    # TRIANGLE×3 (ランドマーク)
    s.add_tab(10, TabType.CITY_ZONE, "明治神宮ランドマーク", NavZoneShape.TRIANGLE, activated=True,  revenue_jpy=22_000)
    s.add_tab(11, TabType.CITY_ZONE, "東京タワー展望",       NavZoneShape.TRIANGLE, activated=True,  revenue_jpy=19_500)
    s.add_tab(12, TabType.CITY_ZONE, "表参道ランドマーク",   NavZoneShape.TRIANGLE, activated=True,  revenue_jpy=16_800)
    # SPIRAL×3 (商店街)
    s.add_tab(13, TabType.CITY_ZONE, "竹下通り商店街",       NavZoneShape.SPIRAL,   activated=True,  revenue_jpy=25_000)
    s.add_tab(14, TabType.CITY_ZONE, "キャットストリート",   NavZoneShape.SPIRAL,   activated=True,  revenue_jpy=14_200)
    s.add_tab(15, TabType.CITY_ZONE, "原宿商店街",           NavZoneShape.SPIRAL,   activated=True,  revenue_jpy=20_500)
    # KNOT×3 (結節点)
    s.add_tab(16, TabType.CITY_ZONE, "渋谷駅結節点",         NavZoneShape.KNOT,     activated=True,  revenue_jpy=32_000)
    s.add_tab(17, TabType.CITY_ZONE, "表参道駅ハブ",         NavZoneShape.KNOT,     activated=True,  revenue_jpy=28_000)
    s.add_tab(18, TabType.CITY_ZONE, "原宿結節点",           NavZoneShape.KNOT,     activated=True,  revenue_jpy=24_500)
    # MOUNTAIN×2 (高地)
    s.add_tab(19, TabType.CITY_ZONE, "天城高地目的地",        NavZoneShape.MOUNTAIN, activated=True,  revenue_jpy=42_000,
              affiliate_link="trip.com/package/shibuya-amagi-r52")
    s.add_tab(20, TabType.CITY_ZONE, "代々木公園丘",          NavZoneShape.MOUNTAIN, activated=True,  revenue_jpy=18_200)

    # ── バナースロット: 5タブ (tabs 21–25) ──
    s.add_tab(21, TabType.BANNER_SLOT, "Apple Music 音楽バナー",    banner_product=BannerProduct.APPLE_MUSIC,
              activated=True, revenue_jpy=48_000, affiliate_link=_BANNER_AFFILIATE_BASE[BannerProduct.APPLE_MUSIC])
    s.add_tab(22, TabType.BANNER_SLOT, "Trip.com 旅行予約バナー",   banner_product=BannerProduct.TRIP_COM,
              activated=True, revenue_jpy=82_000, affiliate_link=_BANNER_AFFILIATE_BASE[BannerProduct.TRIP_COM])
    s.add_tab(23, TabType.BANNER_SLOT, "ローカル小売クーポン",      banner_product=BannerProduct.LOCAL_RETAIL,
              activated=True, revenue_jpy=28_500, affiliate_link=_BANNER_AFFILIATE_BASE[BannerProduct.LOCAL_RETAIL])
    s.add_tab(24, TabType.BANNER_SLOT, "IBM Quantum 技術バナー",    banner_product=BannerProduct.IBM_QUANTUM,
              activated=True, revenue_jpy=65_000, affiliate_link=_BANNER_AFFILIATE_BASE[BannerProduct.IBM_QUANTUM])
    s.add_tab(25, TabType.BANNER_SLOT, "全世界広告会議バナー",      banner_product=BannerProduct.MULTI_AD,
              activated=True, revenue_jpy=95_500, affiliate_link=_BANNER_AFFILIATE_BASE[BannerProduct.MULTI_AD])

    # ── テストドライブルート (7経由地点, bingo_count=2) ──
    route = s.add_drive_route("drive-r52-shibuya", "DRIVER_NAV_01", DrivePhase.COMPLETE)
    route.add_waypoint("tab-01", 1, "渋谷ストリート",     NavZoneShape.LINE,     distance_km=0.0)
    route.add_waypoint("tab-07", 2, "神宮前交差点",       NavZoneShape.CROSS,    distance_km=1.2)
    route.add_waypoint("tab-04", 3, "ハチ公広場",         NavZoneShape.CIRCLE,   distance_km=0.8)
    route.add_waypoint("tab-13", 4, "竹下通り商店街",     NavZoneShape.SPIRAL,   distance_km=0.6)
    route.add_waypoint("tab-10", 5, "明治神宮ランドマーク", NavZoneShape.TRIANGLE, distance_km=1.5)
    route.add_waypoint("tab-16", 6, "渋谷駅結節点",       NavZoneShape.KNOT,     distance_km=1.1)
    route.add_waypoint("tab-19", 7, "天城高地目的地",     NavZoneShape.MOUNTAIN, distance_km=82.0)

    # ── グローバル広告会議初期化 ──
    conf = s.init_conference()
    conf.activate_banner(BannerProduct.APPLE_MUSIC,  48_000)
    conf.activate_banner(BannerProduct.TRIP_COM,     82_000)
    conf.activate_banner(BannerProduct.LOCAL_RETAIL, 28_500)
    conf.activate_banner(BannerProduct.IBM_QUANTUM,  65_000)
    conf.activate_banner(BannerProduct.MULTI_AD,     95_500)

    # 魔法陣ステータスを確定させる
    s.board.update_status()

    return s
