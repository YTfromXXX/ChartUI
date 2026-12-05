"""cure_oracle/transport_network_expansion_engine.py — Transport Network Expansion Engine.

cure-S1-r54 — Phase BJ — ふるさと交通網拡張×新幹線×船旅×12ステーション
駅名どんどん拡張: 函館→仙台→東京→名古屋→京都→大阪→広島→博多→鹿児島→渋谷→金沢→天城
新幹線(東海道/山陽/東北/九州/北陸)×船旅(青函/太平洋/瀬戸内)×カーナビDRIVE連携
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

# ── versioning ────────────────────────────────────────────────────────────────
CURRENT_REV: int = 54
SPEC_REV: str = "cure-S1-r54"
S1_MILESTONE: str = "S1"

# ── constants ─────────────────────────────────────────────────────────────────
AMAGI_TRANSPORT_BONUS: float = 0.820
AMAGI_SEED: int = 1968
PHI: float = (1 + math.sqrt(5)) / 2
MENTE_CONST: float = PHI * math.sqrt(2)

TOTAL_STATIONS: int = 12
SHINKANSEN_SERVICE_COUNT: int = 5           # のぞみ(東海道)/のぞみ(山陽)/はやぶさ(東北)/みずほ(九州)/かがやき(北陸)
FERRY_SERVICE_COUNT: int = 3               # 青函/太平洋/瀬戸内
SHINKANSEN_SPEED_BONUS: float = 0.820      # 新幹線速度ボーナス
FERRY_SEA_BONUS: float = 0.820             # 船旅海上ボーナス
TRANSPORT_BINGO_THRESHOLD: int = 3
TRANSPORT_BINGO_MULTIPLIER: float = 1.820
MAX_STATIONS: int = 30
GLOBAL_NETWORK_EVENT: str = "TRANSPORT_NETWORK_FURUSATO_r54"


# ── enums ──────────────────────────────────────────────────────────────────────

class TransportMode(Enum):
    DRIVE = "DRIVE"               # カーナビ版(r52/r53連携)
    SHINKANSEN = "SHINKANSEN"     # 新幹線
    FERRY = "FERRY"               # 船旅
    WALK = "WALK"                 # 徒歩(市内移動)


class ShinkansenLine(Enum):
    TOKAIDO = "TOKAIDO"           # 東海道新幹線
    SANYO = "SANYO"               # 山陽新幹線
    TOHOKU = "TOHOKU"             # 東北新幹線
    KYUSHU = "KYUSHU"             # 九州新幹線
    HOKURIKU = "HOKURIKU"         # 北陸新幹線


class FerryRoute(Enum):
    SEIKAN = "SEIKAN"             # 青函航路(函館↔青森)
    PACIFIC = "PACIFIC"           # 太平洋フェリー(大阪↔鹿児島)
    SETO_INLAND_SEA = "SETO_INLAND_SEA"   # 瀬戸内海航路(広島↔松山)


class JourneyStatus(Enum):
    SCHEDULED = "SCHEDULED"
    BOARDING = "BOARDING"
    EN_ROUTE = "EN_ROUTE"
    ARRIVED = "ARRIVED"
    COMPLETED = "COMPLETED"


# ── static maps ───────────────────────────────────────────────────────────────

_SHINKANSEN_LINE_DISPLAY: Dict[ShinkansenLine, str] = {
    ShinkansenLine.TOKAIDO:  "東海道新幹線",
    ShinkansenLine.SANYO:    "山陽新幹線",
    ShinkansenLine.TOHOKU:   "東北新幹線",
    ShinkansenLine.KYUSHU:   "九州新幹線",
    ShinkansenLine.HOKURIKU: "北陸新幹線",
}

_FERRY_ROUTE_DISPLAY: Dict[FerryRoute, str] = {
    FerryRoute.SEIKAN:          "青函フェリー(函館↔青森)",
    FerryRoute.PACIFIC:         "太平洋フェリー(大阪↔鹿児島)",
    FerryRoute.SETO_INLAND_SEA: "瀬戸内海航路(広島↔松山)",
}


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class ExpandedFurusatoStation:
    station_id: str
    station_name: str
    region: str
    sequence: int                              # 1-indexed 路線順序
    available_modes: List[TransportMode] = field(default_factory=list)
    shinkansen_lines: List[ShinkansenLine] = field(default_factory=list)
    ferry_routes: List[FerryRoute] = field(default_factory=list)
    shinkansen_platform: str = ""
    ferry_port: str = ""
    base_revenue_jpy: int = 0
    is_amagi_station: bool = False
    visited: bool = False

    @property
    def total_revenue_jpy(self) -> int:
        base = self.base_revenue_jpy
        if self.is_amagi_station:
            base = round(base * (1.0 + AMAGI_TRANSPORT_BONUS))
        return base

    def to_dict(self) -> dict:
        return {
            "station_id": self.station_id,
            "station_name": self.station_name,
            "region": self.region,
            "sequence": self.sequence,
            "available_modes": [m.value for m in self.available_modes],
            "shinkansen_lines": [l.value for l in self.shinkansen_lines],
            "ferry_routes": [r.value for r in self.ferry_routes],
            "shinkansen_platform": self.shinkansen_platform,
            "ferry_port": self.ferry_port,
            "base_revenue_jpy": self.base_revenue_jpy,
            "total_revenue_jpy": self.total_revenue_jpy,
            "is_amagi_station": self.is_amagi_station,
            "visited": self.visited,
        }


@dataclass
class ShinkansenService:
    service_id: str
    train_name: str                # のぞみ / はやぶさ / みずほ / かがやき
    line: ShinkansenLine
    from_station_id: str
    to_station_id: str
    from_name: str
    to_name: str
    platform: str
    duration_minutes: int
    distance_km: float
    revenue_jpy: int
    speed_bonus: float = SHINKANSEN_SPEED_BONUS
    status: JourneyStatus = JourneyStatus.COMPLETED

    def to_dict(self) -> dict:
        return {
            "service_id": self.service_id,
            "train_name": self.train_name,
            "line": self.line.value,
            "line_display": _SHINKANSEN_LINE_DISPLAY[self.line],
            "from_station_id": self.from_station_id,
            "to_station_id": self.to_station_id,
            "from_name": self.from_name,
            "to_name": self.to_name,
            "platform": self.platform,
            "duration_minutes": self.duration_minutes,
            "distance_km": self.distance_km,
            "revenue_jpy": self.revenue_jpy,
            "speed_bonus": self.speed_bonus,
            "status": self.status.value,
        }


@dataclass
class FerryService:
    service_id: str
    ship_name: str
    route: FerryRoute
    from_port_id: str
    to_port_id: str
    from_port_name: str
    to_port_name: str
    duration_hours: float
    distance_km: float
    revenue_jpy: int
    sea_bonus: float = FERRY_SEA_BONUS
    status: JourneyStatus = JourneyStatus.COMPLETED

    def to_dict(self) -> dict:
        return {
            "service_id": self.service_id,
            "ship_name": self.ship_name,
            "route": self.route.value,
            "route_display": _FERRY_ROUTE_DISPLAY[self.route],
            "from_port_id": self.from_port_id,
            "to_port_id": self.to_port_id,
            "from_port_name": self.from_port_name,
            "to_port_name": self.to_port_name,
            "duration_hours": self.duration_hours,
            "distance_km": self.distance_km,
            "revenue_jpy": self.revenue_jpy,
            "sea_bonus": self.sea_bonus,
            "status": self.status.value,
        }


@dataclass
class TransportNetworkStats:
    total_stations: int
    visited_stations: int
    shinkansen_services: int
    ferry_services: int
    total_shinkansen_revenue_jpy: int
    total_ferry_revenue_jpy: int
    total_station_revenue_jpy: int
    grand_total_revenue_jpy: int
    transport_modes_active: List[str]
    bingo_count: int
    bingo_revenue_bonus_jpy: int
    network_event_id: str

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


@dataclass
class TransportNetworkResult:
    spec_rev: str
    rev: int
    s1_milestone: str
    session_id: str
    total_stations: int
    visited_stations: int
    shinkansen_services: int
    ferry_services: int
    grand_total_revenue_jpy: int
    bingo_count: int
    bingo_revenue_bonus_jpy: int
    amagi_bonus: float
    amagi_seed: int
    network_event_id: str

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


# ── session class ─────────────────────────────────────────────────────────────

class TransportNetworkExpansionSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.spec_rev = SPEC_REV
        self.rev = CURRENT_REV
        self.tick: str = datetime.now(timezone.utc).isoformat()
        self.stations: List[ExpandedFurusatoStation] = []
        self.shinkansen_services: List[ShinkansenService] = []
        self.ferry_services: List[FerryService] = []
        self._stats: Optional[TransportNetworkStats] = None
        self._results: List[TransportNetworkResult] = []
        self._log: List[str] = []

    def add_station(
        self,
        station_id: str,
        station_name: str,
        region: str,
        sequence: int,
        modes: List[TransportMode],
        shinkansen_lines: Optional[List[ShinkansenLine]] = None,
        ferry_routes_list: Optional[List[FerryRoute]] = None,
        shinkansen_platform: str = "",
        ferry_port: str = "",
        base_revenue_jpy: int = 0,
        is_amagi: bool = False,
        visited: bool = True,
    ) -> ExpandedFurusatoStation:
        if len(self.stations) >= MAX_STATIONS:
            raise ValueError(f"Max stations ({MAX_STATIONS}) reached")
        st = ExpandedFurusatoStation(
            station_id=station_id,
            station_name=station_name,
            region=region,
            sequence=sequence,
            available_modes=modes,
            shinkansen_lines=shinkansen_lines or [],
            ferry_routes=ferry_routes_list or [],
            shinkansen_platform=shinkansen_platform,
            ferry_port=ferry_port,
            base_revenue_jpy=base_revenue_jpy,
            is_amagi_station=is_amagi,
            visited=visited,
        )
        self.stations.append(st)
        return st

    def add_shinkansen(
        self,
        service_id: str,
        train_name: str,
        line: ShinkansenLine,
        from_station_id: str,
        to_station_id: str,
        from_name: str,
        to_name: str,
        platform: str,
        duration_minutes: int,
        distance_km: float,
        revenue_jpy: int,
    ) -> ShinkansenService:
        svc = ShinkansenService(
            service_id=service_id,
            train_name=train_name,
            line=line,
            from_station_id=from_station_id,
            to_station_id=to_station_id,
            from_name=from_name,
            to_name=to_name,
            platform=platform,
            duration_minutes=duration_minutes,
            distance_km=distance_km,
            revenue_jpy=revenue_jpy,
        )
        self.shinkansen_services.append(svc)
        return svc

    def add_ferry(
        self,
        service_id: str,
        ship_name: str,
        route: FerryRoute,
        from_port_id: str,
        to_port_id: str,
        from_port_name: str,
        to_port_name: str,
        duration_hours: float,
        distance_km: float,
        revenue_jpy: int,
    ) -> FerryService:
        svc = FerryService(
            service_id=service_id,
            ship_name=ship_name,
            route=route,
            from_port_id=from_port_id,
            to_port_id=to_port_id,
            from_port_name=from_port_name,
            to_port_name=to_port_name,
            duration_hours=duration_hours,
            distance_km=distance_km,
            revenue_jpy=revenue_jpy,
        )
        self.ferry_services.append(svc)
        return svc

    def compute_stats(self) -> TransportNetworkStats:
        visited = sum(1 for s in self.stations if s.visited)
        station_rev = sum(s.total_revenue_jpy for s in self.stations if s.visited)
        shinkansen_rev = sum(sv.revenue_jpy for sv in self.shinkansen_services)
        ferry_rev = sum(fv.revenue_jpy for fv in self.ferry_services)
        grand_total = station_rev + shinkansen_rev + ferry_rev

        all_modes: set = set()
        for st in self.stations:
            for m in st.available_modes:
                all_modes.add(m.value)

        bingo_count = visited // TRANSPORT_BINGO_THRESHOLD
        bingo_bonus = round(grand_total * (TRANSPORT_BINGO_MULTIPLIER - 1.0)) if bingo_count > 0 else 0

        self._stats = TransportNetworkStats(
            total_stations=len(self.stations),
            visited_stations=visited,
            shinkansen_services=len(self.shinkansen_services),
            ferry_services=len(self.ferry_services),
            total_shinkansen_revenue_jpy=shinkansen_rev,
            total_ferry_revenue_jpy=ferry_rev,
            total_station_revenue_jpy=station_rev,
            grand_total_revenue_jpy=grand_total,
            transport_modes_active=sorted(all_modes),
            bingo_count=bingo_count,
            bingo_revenue_bonus_jpy=bingo_bonus,
            network_event_id=GLOBAL_NETWORK_EVENT,
        )
        return self._stats

    def compute_result(self) -> TransportNetworkResult:
        stats = self.compute_stats()
        result = TransportNetworkResult(
            spec_rev=SPEC_REV,
            rev=CURRENT_REV,
            s1_milestone=S1_MILESTONE,
            session_id=self.session_id,
            total_stations=stats.total_stations,
            visited_stations=stats.visited_stations,
            shinkansen_services=stats.shinkansen_services,
            ferry_services=stats.ferry_services,
            grand_total_revenue_jpy=stats.grand_total_revenue_jpy,
            bingo_count=stats.bingo_count,
            bingo_revenue_bonus_jpy=stats.bingo_revenue_bonus_jpy,
            amagi_bonus=AMAGI_TRANSPORT_BONUS,
            amagi_seed=AMAGI_SEED,
            network_event_id=GLOBAL_NETWORK_EVENT,
        )
        self._results = [result]
        return result

    def get_session_summary(self) -> dict:
        result = self.compute_result()
        return {
            "session_id": self.session_id,
            "spec_rev": SPEC_REV,
            "total_stations": result.total_stations,
            "visited_stations": result.visited_stations,
            "shinkansen_services": result.shinkansen_services,
            "ferry_services": result.ferry_services,
            "grand_total_revenue_jpy": result.grand_total_revenue_jpy,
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
            "stations": [s.to_dict() for s in self.stations],
            "shinkansen_services": [sv.to_dict() for sv in self.shinkansen_services],
            "ferry_services": [fv.to_dict() for fv in self.ferry_services],
            "network_stats": self._stats.to_dict() if self._stats else {},
            "results": [result.to_dict()],
            "session_log": self._log,
        }


# ── default session factory ───────────────────────────────────────────────────

def default_transport_network_expansion_session(session_id: str) -> TransportNetworkExpansionSession:
    """ふるさと交通網拡張×12ステーション×新幹線5路線×船旅3航路デフォルトセッション (cure-S1-r54)。

    函館→仙台→東京→名古屋→京都→大阪→広島→博多→鹿児島→渋谷→金沢→天城(AMAGI最終)。
    新幹線: のぞみ(東海道/山陽)/はやぶさ(東北)/みずほ(九州)/かがやき(北陸)。
    船旅: 青函フェリー/太平洋フェリー/瀬戸内海航路。
    総収益: 1,638,040¥、bingo_count=4(12÷3)。
    """
    s = TransportNetworkExpansionSession(session_id)

    # ── 12ふるさとステーション ────────────────────────────────────────────────

    # 01 函館 — 青函フェリー発着港 (北海道)
    s.add_station("st-01-hakodate", "函館ふるさとステーション", "HOKKAIDO", 1,
        modes=[TransportMode.DRIVE, TransportMode.FERRY],
        ferry_routes_list=[FerryRoute.SEIKAN],
        ferry_port="函館港",
        base_revenue_jpy=95_000)

    # 02 仙台 — 東北新幹線はやぶさ停車 (東北)
    s.add_station("st-02-sendai", "仙台ふるさとステーション", "TOHOKU", 2,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN],
        shinkansen_lines=[ShinkansenLine.TOHOKU],
        shinkansen_platform="仙台駅 11番ホーム",
        base_revenue_jpy=88_000)

    # 03 東京 — 全新幹線起点 + 東京港(フェリー) (関東ハブ)
    s.add_station("st-03-tokyo", "東京ふるさとステーション", "KANTO_HUB", 3,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN, TransportMode.FERRY],
        shinkansen_lines=[ShinkansenLine.TOKAIDO, ShinkansenLine.TOHOKU, ShinkansenLine.HOKURIKU],
        ferry_routes_list=[FerryRoute.PACIFIC],
        shinkansen_platform="東京駅 東海道/東北/北陸ホーム",
        ferry_port="東京港",
        base_revenue_jpy=142_000)

    # 04 名古屋 — 東海道新幹線のぞみ停車 (東海)
    s.add_station("st-04-nagoya", "名古屋ふるさとステーション", "TOKAI", 4,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN],
        shinkansen_lines=[ShinkansenLine.TOKAIDO],
        shinkansen_platform="名古屋駅 14番ホーム",
        base_revenue_jpy=108_000)

    # 05 京都 — 東海道/山陽分岐点 (関西)
    s.add_station("st-05-kyoto", "京都ふるさとステーション", "KINKI", 5,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN],
        shinkansen_lines=[ShinkansenLine.TOKAIDO, ShinkansenLine.SANYO],
        shinkansen_platform="京都駅 11番ホーム",
        base_revenue_jpy=115_000)

    # 06 大阪 — 東海道/山陽起点 + 太平洋フェリー (関西ハブ)
    s.add_station("st-06-osaka", "大阪ふるさとステーション", "KINKI_HUB", 6,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN, TransportMode.FERRY],
        shinkansen_lines=[ShinkansenLine.TOKAIDO, ShinkansenLine.SANYO],
        ferry_routes_list=[FerryRoute.PACIFIC],
        shinkansen_platform="新大阪駅 20番ホーム",
        ferry_port="大阪南港",
        base_revenue_jpy=128_000)

    # 07 広島 — 山陽新幹線 + 瀬戸内海航路 (中国)
    s.add_station("st-07-hiroshima", "広島ふるさとステーション", "CHUGOKU", 7,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN, TransportMode.FERRY],
        shinkansen_lines=[ShinkansenLine.SANYO],
        ferry_routes_list=[FerryRoute.SETO_INLAND_SEA],
        shinkansen_platform="広島駅 11番ホーム",
        ferry_port="広島港",
        base_revenue_jpy=92_000)

    # 08 博多 — 山陽/九州分岐点 (九州ゲートウェイ)
    s.add_station("st-08-hakata", "博多ふるさとステーション", "KYUSHU", 8,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN],
        shinkansen_lines=[ShinkansenLine.SANYO, ShinkansenLine.KYUSHU],
        shinkansen_platform="博多駅 11番ホーム",
        base_revenue_jpy=118_000)

    # 09 鹿児島 — 九州新幹線南端 + 離島フェリー (九州南端)
    s.add_station("st-09-kagoshima", "鹿児島ふるさとステーション", "KYUSHU_SOUTH", 9,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN, TransportMode.FERRY],
        shinkansen_lines=[ShinkansenLine.KYUSHU],
        ferry_routes_list=[FerryRoute.PACIFIC],
        shinkansen_platform="鹿児島中央駅 1番ホーム",
        ferry_port="鹿児島港",
        base_revenue_jpy=82_000)

    # 10 渋谷 — r52/r53 City Walk 連携 (関東)
    s.add_station("st-10-shibuya", "渋谷ふるさとステーション", "KANTO", 10,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN, TransportMode.WALK],
        shinkansen_lines=[ShinkansenLine.TOKAIDO],
        shinkansen_platform="品川駅経由 東海道ホーム",
        base_revenue_jpy=105_000)

    # 11 金沢 — 北陸新幹線かがやき終点 (北陸)
    s.add_station("st-11-kanazawa", "金沢ふるさとステーション", "HOKURIKU", 11,
        modes=[TransportMode.DRIVE, TransportMode.SHINKANSEN],
        shinkansen_lines=[ShinkansenLine.HOKURIKU],
        shinkansen_platform="金沢駅 11番ホーム",
        base_revenue_jpy=78_000)

    # 12 天城 — 最終目的地(AMAGI×0.820ボーナス) カーナビDRIVEのみ
    s.add_station("st-12-amagi", "天城ふるさとステーション", "AMAGI", 12,
        modes=[TransportMode.DRIVE],
        base_revenue_jpy=72_000,   # ×1.820 = 131,040¥
        is_amagi=True)

    # ── 新幹線サービス (5路線) ────────────────────────────────────────────────

    # のぞみ 東海道: 東京→名古屋→京都→大阪 (270km/h)
    s.add_shinkansen(
        "shinkansen-tokaido-01", "のぞみ1号",
        ShinkansenLine.TOKAIDO,
        "st-03-tokyo", "st-06-osaka",
        "東京駅", "新大阪駅",
        platform="東京駅 14番ホーム",
        duration_minutes=135, distance_km=552.6,
        revenue_jpy=65_000,
    )

    # のぞみ 山陽: 大阪→広島→博多
    s.add_shinkansen(
        "shinkansen-sanyo-02", "のぞみ3号",
        ShinkansenLine.SANYO,
        "st-06-osaka", "st-08-hakata",
        "新大阪駅", "博多駅",
        platform="新大阪駅 22番ホーム",
        duration_minutes=145, distance_km=622.3,
        revenue_jpy=48_000,
    )

    # はやぶさ 東北: 東京→仙台
    s.add_shinkansen(
        "shinkansen-tohoku-03", "はやぶさ11号",
        ShinkansenLine.TOHOKU,
        "st-03-tokyo", "st-02-sendai",
        "東京駅", "仙台駅",
        platform="東京駅 20番ホーム",
        duration_minutes=90, distance_km=351.8,
        revenue_jpy=32_000,
    )

    # みずほ 九州: 博多→鹿児島中央
    s.add_shinkansen(
        "shinkansen-kyushu-04", "みずほ603号",
        ShinkansenLine.KYUSHU,
        "st-08-hakata", "st-09-kagoshima",
        "博多駅", "鹿児島中央駅",
        platform="博多駅 13番ホーム",
        duration_minutes=79, distance_km=288.9,
        revenue_jpy=28_000,
    )

    # かがやき 北陸: 東京→金沢
    s.add_shinkansen(
        "shinkansen-hokuriku-05", "かがやき503号",
        ShinkansenLine.HOKURIKU,
        "st-03-tokyo", "st-11-kanazawa",
        "東京駅", "金沢駅",
        platform="東京駅 14番ホーム",
        duration_minutes=145, distance_km=450.5,
        revenue_jpy=38_000,
    )

    # ── 船旅サービス (3航路) ──────────────────────────────────────────────────

    # 青函フェリー: 函館→青森 (津軽海峡越え)
    s.add_ferry(
        "ferry-seikan-01", "青函丸",
        FerryRoute.SEIKAN,
        "st-01-hakodate", "st-02-sendai",
        "函館港", "青森港",
        duration_hours=3.75, distance_km=113.5,
        revenue_jpy=42_000,
    )

    # 太平洋フェリー: 大阪→鹿児島 (黒潮航路)
    s.add_ferry(
        "ferry-pacific-02", "きそ(太平洋フェリー)",
        FerryRoute.PACIFIC,
        "st-06-osaka", "st-09-kagoshima",
        "大阪南港", "鹿児島港",
        duration_hours=24.5, distance_km=800.0,
        revenue_jpy=68_000,
    )

    # 瀬戸内海航路: 広島→松山 (瀬戸内クルーズ)
    s.add_ferry(
        "ferry-seto-03", "スーパージェット(石崎汽船)",
        FerryRoute.SETO_INLAND_SEA,
        "st-07-hiroshima", "st-05-kyoto",
        "広島港", "松山観光港",
        duration_hours=1.17, distance_km=70.0,
        revenue_jpy=35_000,
    )

    return s
