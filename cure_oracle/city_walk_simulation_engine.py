"""cure_oracle/city_walk_simulation_engine.py — City Walk Simulation Engine.

cure-S1-r51 — B地点第五十四画面 (Phase BG)
FIKUアイコン×ウォークマン街歩き×デバイスバナー/クーポン受信×
スカウト↔キャッチ/音楽家↔芸術家エンカウンター×
複数経由地点アフィリエイトルートヒント(Trip.com/Apple Music/LocalRetail)

FIKUシェイプ → 都市ゾーンマッピング:
  LINE     → 街路コリドー (street corridor)
  CIRCLE   → 広場/ピアッツァ (plaza / piazza)
  CROSS    → 交差点 (intersection / meeting point)
  TRIANGLE → ランドマーク (landmark / iconic site)
  SPIRAL   → 商店街螺旋 (shopping street spiral)
  KNOT     → 結節点・乗換駅 (transit hub / nexus)
  MOUNTAIN → 高地目的地 (elevated destination / viewpoint)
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

CURRENT_REV: int = 51
SPEC_REV: str = "cure-S1-r51"
S1_MILESTONE: str = "S1"

AMAGI_ROUTE_BONUS: float = 0.820          # 天城標高880m → ルートボーナス
AMAGI_SEED: int = 1968                    # 天城ホームステッド設立年
SCOUT_CATCH_BONUS: float = 0.820          # スカウト×キャッチ成功ボーナス
MAX_WAYPOINTS: int = 7                    # FIKU形状数 = 最大経由地点
MAX_WALKERS: int = 20
BINGO_ENCOUNTER_THRESHOLD: int = 3        # 3エンカウンターでBINGO
ROUTE_BINGO_MULTIPLIER: float = 1.820     # BINGOルート収益乗数


# ── Enums ─────────────────────────────────────────────────────────────────────

class FikuZoneShape(str, Enum):
    LINE     = "LINE"      # 街路コリドー
    CIRCLE   = "CIRCLE"    # 広場/ピアッツァ
    CROSS    = "CROSS"     # 交差点
    TRIANGLE = "TRIANGLE"  # ランドマーク
    SPIRAL   = "SPIRAL"    # 商店街螺旋
    KNOT     = "KNOT"      # 結節点・乗換駅
    MOUNTAIN = "MOUNTAIN"  # 高地目的地


class WalkerRole(str, Enum):
    WALKMAN     = "WALKMAN"      # 一般ウォーカー
    SCOUT       = "SCOUT"        # スカウト(キャッチ側)
    CATCH_AGENT = "CATCH_AGENT"  # キャッチエージェント
    MUSICIAN    = "MUSICIAN"     # 音楽家
    ARTIST      = "ARTIST"       # 芸術家


class DeviceType(str, Enum):
    WALKMAN_PLAYER = "WALKMAN_PLAYER"   # ウォークマンプレイヤー
    SMARTPHONE     = "SMARTPHONE"       # スマートフォン
    WEARABLE       = "WEARABLE"         # ウェアラブルデバイス
    MR_HEADSET     = "MR_HEADSET"       # MRヘッドセット(絶対音感MR)


class BannerType(str, Enum):
    RETAIL_BANNER  = "RETAIL_BANNER"    # 小売店バナー
    COUPON         = "COUPON"           # クーポン
    MUSIC_AD       = "MUSIC_AD"         # 音楽広告(Apple Music)
    TRAVEL_AD      = "TRAVEL_AD"        # 旅行広告(Trip.com)
    AFFILIATE_LINK = "AFFILIATE_LINK"   # アフィリエイトリンク


class EncounterType(str, Enum):
    SCOUT_CATCH     = "SCOUT_CATCH"      # スカウト×キャッチ掛け合い
    MUSICIAN_ARTIST = "MUSICIAN_ARTIST"  # 音楽家×芸術家掛け合い
    RETAIL_PICKUP   = "RETAIL_PICKUP"    # 小売店立ち寄り
    TRAVEL_HINT     = "TRAVEL_HINT"      # 旅行ルートヒント受信


class AffiliatePlatform(str, Enum):
    TRIP_COM     = "TRIP_COM"
    APPLE_MUSIC  = "APPLE_MUSIC"
    LOCAL_RETAIL = "LOCAL_RETAIL"
    MULTI        = "MULTI"


class RouteStatus(str, Enum):
    DRAFT     = "DRAFT"
    ACTIVE    = "ACTIVE"
    COMPLETED = "COMPLETED"
    ARCHIVED  = "ARCHIVED"


# ── Static maps ───────────────────────────────────────────────────────────────

_ZONE_DESCRIPTION: dict[FikuZoneShape, str] = {
    FikuZoneShape.LINE:     "街路コリドー — 歩行者の流れが一方向に集中する直線動線",
    FikuZoneShape.CIRCLE:   "広場/ピアッツァ — バナー密度が高い円形集積ゾーン",
    FikuZoneShape.CROSS:    "交差点 — スカウト×キャッチが多発する出会いの分岐点",
    FikuZoneShape.TRIANGLE: "ランドマーク — 音楽家×芸術家の掛け合いが発生する象徴地点",
    FikuZoneShape.SPIRAL:   "商店街螺旋 — クーポン受信密度最大、アフィリエイト多重経由",
    FikuZoneShape.KNOT:     "結節点/乗換駅 — 旅行アフィリエイトルート収束ハブ(Trip.com)",
    FikuZoneShape.MOUNTAIN: "高地目的地 — 天城ボーナス×0.820、ルート最終目的地",
}

_ZONE_BANNER_DENSITY: dict[FikuZoneShape, float] = {
    FikuZoneShape.LINE:     0.3,
    FikuZoneShape.CIRCLE:   0.8,
    FikuZoneShape.CROSS:    0.6,
    FikuZoneShape.TRIANGLE: 0.5,
    FikuZoneShape.SPIRAL:   1.0,   # 最高バナー密度
    FikuZoneShape.KNOT:     0.7,
    FikuZoneShape.MOUNTAIN: 0.4,
}

_ZONE_PRIMARY_AFFILIATE: dict[FikuZoneShape, AffiliatePlatform] = {
    FikuZoneShape.LINE:     AffiliatePlatform.LOCAL_RETAIL,
    FikuZoneShape.CIRCLE:   AffiliatePlatform.APPLE_MUSIC,
    FikuZoneShape.CROSS:    AffiliatePlatform.LOCAL_RETAIL,
    FikuZoneShape.TRIANGLE: AffiliatePlatform.APPLE_MUSIC,
    FikuZoneShape.SPIRAL:   AffiliatePlatform.LOCAL_RETAIL,
    FikuZoneShape.KNOT:     AffiliatePlatform.TRIP_COM,
    FikuZoneShape.MOUNTAIN: AffiliatePlatform.TRIP_COM,
}


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class CityWaypoint:
    waypoint_id:       str
    name:              str
    fiku_shape:        FikuZoneShape
    zone_description:  str
    banner_density:    float
    primary_affiliate: AffiliatePlatform
    order:             int              # route sequence index (1-based)


@dataclass
class WalkmanDevice:
    device_id:        str
    walker_id:        str
    device_type:      DeviceType
    received_banners: list[str]         # banner IDs
    received_coupons: list[str]         # coupon IDs
    current_waypoint: Optional[str]     # waypoint_id


@dataclass
class RetailEvent:
    event_id:        str
    waypoint_id:     str
    banner_type:     BannerType
    title:           str
    description:     str
    affiliate_platform: AffiliatePlatform
    discount_pct:    float              # 0.0 = no discount (banner only)
    revenue_jpy:     int
    received_by:     str               # walker_id
    created_at:      str


@dataclass
class EncounterEvent:
    encounter_id:    str
    waypoint_id:     str
    encounter_type:  EncounterType
    participants:    list[str]         # walker_ids
    dialogue_hint:   str               # 掛け合いの台詞ヒント
    music_ref:       Optional[str]     # 音楽参照(Apple Music曲名等)
    route_hint:      Optional[str]     # ルートヒント(次の経由地点)
    affiliate_link:  Optional[str]     # アフィリエイトリンクヒント
    scout_bonus:     float             # SCOUT_CATCH_BONUS if applicable
    created_at:      str


@dataclass
class AffiliateHint:
    hint_id:            str
    route_id:           str
    platform:           AffiliatePlatform
    title:              str
    description:        str
    waypoint_sequence:  list[str]      # waypoint names in order
    revenue_potential_jpy: int
    bingo_eligible:     bool
    created_at:         str


@dataclass
class WalkRoute:
    route_id:        str
    walker_id:       str
    waypoints:       list[str]         # waypoint_ids in order
    retail_events:   list[str]         # event_ids
    encounters:      list[str]         # encounter_ids
    affiliate_hints: list[str]         # hint_ids
    total_distance_m: int
    bingo_count:     int
    status:          RouteStatus
    started_at:      str


@dataclass
class CityWalkResult:
    spec_rev:              str
    s1_milestone:          str
    total_waypoints:       int
    active_walkers:        int
    total_retail_events:   int
    total_encounters:      int
    scout_catch_count:     int
    musician_artist_count: int
    total_affiliate_hints: int
    bingo_routes:          int
    route_bingo_revenue:   int
    top_affiliate:         str
    amagi_route_bonus:     float
    amagi_seed:            int


# ── Session ───────────────────────────────────────────────────────────────────

class CityWalkSimulationSession:
    """FIKUアイコン×ウォークマン街歩きシミュレーションセッション."""

    def __init__(self, session_id: str) -> None:
        self.session_id  = session_id
        self.tick        = datetime.datetime.utcnow().isoformat() + "Z"
        self.waypoints:  dict[str, CityWaypoint]  = {}
        self.walkers:    dict[str, WalkmanDevice]  = {}
        self.retail_events:   list[RetailEvent]   = []
        self.encounters:      list[EncounterEvent] = []
        self.affiliate_hints: list[AffiliateHint] = []
        self.routes:          list[WalkRoute]     = []
        self.results:         list[CityWalkResult] = []
        self.session_log:     list[str]           = []

    # ── mutation ──────────────────────────────────────────────────────────────

    def add_waypoint(
        self,
        name:       str,
        fiku_shape: FikuZoneShape,
        order:      int,
    ) -> CityWaypoint:
        if len(self.waypoints) >= MAX_WAYPOINTS:
            raise ValueError(f"MAX_WAYPOINTS={MAX_WAYPOINTS} reached")
        wp = CityWaypoint(
            waypoint_id=str(uuid.uuid4())[:8],
            name=name,
            fiku_shape=fiku_shape,
            zone_description=_ZONE_DESCRIPTION[fiku_shape],
            banner_density=_ZONE_BANNER_DENSITY[fiku_shape],
            primary_affiliate=_ZONE_PRIMARY_AFFILIATE[fiku_shape],
            order=order,
        )
        self.waypoints[wp.waypoint_id] = wp
        self.session_log.append(
            f"add_waypoint: {name} shape={fiku_shape.value}"
            f" density={wp.banner_density} affiliate={wp.primary_affiliate.value}"
        )
        return wp

    def add_walker(
        self,
        walker_id:   str,
        role:        WalkerRole,
        device_type: DeviceType,
        waypoint_id: Optional[str] = None,
    ) -> WalkmanDevice:
        if len(self.walkers) >= MAX_WALKERS:
            raise ValueError(f"MAX_WALKERS={MAX_WALKERS} reached")
        device = WalkmanDevice(
            device_id=str(uuid.uuid4())[:8],
            walker_id=walker_id,
            device_type=device_type,
            received_banners=[],
            received_coupons=[],
            current_waypoint=waypoint_id,
        )
        self.walkers[walker_id] = device
        self.session_log.append(
            f"add_walker: {walker_id} role={role.value} device={device_type.value}"
        )
        return device

    def add_retail_event(
        self,
        waypoint_id:  str,
        banner_type:  BannerType,
        title:        str,
        description:  str,
        platform:     AffiliatePlatform,
        received_by:  str,
        discount_pct: float = 0.0,
        revenue_jpy:  int = 0,
    ) -> RetailEvent:
        if waypoint_id not in self.waypoints:
            raise ValueError(f"waypoint {waypoint_id!r} not registered")
        ev = RetailEvent(
            event_id=str(uuid.uuid4())[:8],
            waypoint_id=waypoint_id,
            banner_type=banner_type,
            title=title,
            description=description,
            affiliate_platform=platform,
            discount_pct=discount_pct,
            revenue_jpy=revenue_jpy,
            received_by=received_by,
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.retail_events.append(ev)
        if received_by in self.walkers:
            if banner_type == BannerType.COUPON:
                self.walkers[received_by].received_coupons.append(ev.event_id)
            else:
                self.walkers[received_by].received_banners.append(ev.event_id)
        self.session_log.append(
            f"retail_event: {banner_type.value} @ {self.waypoints[waypoint_id].name}"
            f" platform={platform.value} revenue={revenue_jpy:,}JPY"
        )
        return ev

    def add_encounter(
        self,
        waypoint_id:   str,
        encounter_type: EncounterType,
        participants:  list[str],
        dialogue_hint: str,
        music_ref:     Optional[str] = None,
        route_hint:    Optional[str] = None,
        affiliate_link: Optional[str] = None,
    ) -> EncounterEvent:
        if waypoint_id not in self.waypoints:
            raise ValueError(f"waypoint {waypoint_id!r} not registered")
        bonus = SCOUT_CATCH_BONUS if encounter_type == EncounterType.SCOUT_CATCH else 0.0
        enc = EncounterEvent(
            encounter_id=str(uuid.uuid4())[:8],
            waypoint_id=waypoint_id,
            encounter_type=encounter_type,
            participants=participants,
            dialogue_hint=dialogue_hint,
            music_ref=music_ref,
            route_hint=route_hint,
            affiliate_link=affiliate_link,
            scout_bonus=bonus,
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.encounters.append(enc)
        self.session_log.append(
            f"encounter: {encounter_type.value} @ {self.waypoints[waypoint_id].name}"
            f" participants={participants} scout_bonus={bonus}"
        )
        return enc

    def add_affiliate_hint(
        self,
        route_id:           str,
        platform:           AffiliatePlatform,
        title:              str,
        description:        str,
        waypoint_sequence:  list[str],
        revenue_potential_jpy: int,
        bingo_eligible:     bool = False,
    ) -> AffiliateHint:
        hint = AffiliateHint(
            hint_id=str(uuid.uuid4())[:8],
            route_id=route_id,
            platform=platform,
            title=title,
            description=description,
            waypoint_sequence=waypoint_sequence,
            revenue_potential_jpy=revenue_potential_jpy,
            bingo_eligible=bingo_eligible,
            created_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.affiliate_hints.append(hint)
        self.session_log.append(
            f"affiliate_hint: {title} platform={platform.value}"
            f" waypoints={len(waypoint_sequence)} revenue={revenue_potential_jpy:,}JPY"
            f" bingo={bingo_eligible}"
        )
        return hint

    def add_route(
        self,
        walker_id:       str,
        waypoint_ids:    list[str],
        total_distance_m: int,
        status:          RouteStatus,
    ) -> WalkRoute:
        for wpid in waypoint_ids:
            if wpid not in self.waypoints:
                raise ValueError(f"waypoint {wpid!r} not registered")
        route_retail = [ev.event_id for ev in self.retail_events
                        if ev.received_by == walker_id]
        route_enc    = [enc.encounter_id for enc in self.encounters
                        if walker_id in enc.participants]
        route_hints  = [h.hint_id for h in self.affiliate_hints
                        if h.route_id == walker_id]
        bingo = 1 if len(route_enc) >= BINGO_ENCOUNTER_THRESHOLD else 0
        route = WalkRoute(
            route_id=str(uuid.uuid4())[:8],
            walker_id=walker_id,
            waypoints=waypoint_ids,
            retail_events=route_retail,
            encounters=route_enc,
            affiliate_hints=route_hints,
            total_distance_m=total_distance_m,
            bingo_count=bingo,
            status=status,
            started_at=datetime.datetime.utcnow().isoformat() + "Z",
        )
        self.routes.append(route)
        self.session_log.append(
            f"route: walker={walker_id} waypoints={len(waypoint_ids)}"
            f" distance={total_distance_m}m encounters={len(route_enc)} bingo={bingo}"
        )
        return route

    # ── computation ──────────────────────────────────────────────────────────

    def compute_walk_result(self) -> CityWalkResult:
        active = [w for w in self.walkers.values() if w.current_waypoint is not None]
        scout_catch   = [e for e in self.encounters if e.encounter_type == EncounterType.SCOUT_CATCH]
        musician_art  = [e for e in self.encounters if e.encounter_type == EncounterType.MUSICIAN_ARTIST]
        bingo_routes  = [r for r in self.routes if r.bingo_count > 0]
        bingo_revenue = round(
            sum(h.revenue_potential_jpy for h in self.affiliate_hints) * (ROUTE_BINGO_MULTIPLIER - 1.0)
        ) if bingo_routes else 0

        # top affiliate by revenue potential
        platform_rev: dict[str, int] = {}
        for h in self.affiliate_hints:
            platform_rev[h.platform.value] = (
                platform_rev.get(h.platform.value, 0) + h.revenue_potential_jpy
            )
        top_affiliate = max(platform_rev, key=platform_rev.get) if platform_rev else "NONE"

        result = CityWalkResult(
            spec_rev=SPEC_REV,
            s1_milestone=S1_MILESTONE,
            total_waypoints=len(self.waypoints),
            active_walkers=len(active),
            total_retail_events=len(self.retail_events),
            total_encounters=len(self.encounters),
            scout_catch_count=len(scout_catch),
            musician_artist_count=len(musician_art),
            total_affiliate_hints=len(self.affiliate_hints),
            bingo_routes=len(bingo_routes),
            route_bingo_revenue=bingo_revenue,
            top_affiliate=top_affiliate,
            amagi_route_bonus=AMAGI_ROUTE_BONUS,
            amagi_seed=AMAGI_SEED,
        )
        self.results = [result]
        self.session_log.append(
            f"compute_result: waypoints={result.total_waypoints}"
            f" walkers={result.active_walkers}"
            f" encounters={result.total_encounters}"
            f" bingo_routes={result.bingo_routes}"
            f" top_affiliate={result.top_affiliate}"
        )
        return result

    def get_session_summary(self) -> dict:
        return {
            "total_waypoints":    len(self.waypoints),
            "total_walkers":      len(self.walkers),
            "total_retail_events": len(self.retail_events),
            "total_encounters":   len(self.encounters),
            "total_routes":       len(self.routes),
            "total_affiliate_hints": len(self.affiliate_hints),
            "amagi_route_bonus":  AMAGI_ROUTE_BONUS,
            "bingo_threshold":    BINGO_ENCOUNTER_THRESHOLD,
        }

    def to_dict(self) -> dict:
        result = self.compute_walk_result()
        return {
            "spec_rev":    SPEC_REV,
            "rev":         CURRENT_REV,
            "s1_milestone": S1_MILESTONE,
            "session_id":  self.session_id,
            "tick":        self.tick,
            "session_summary": self.get_session_summary(),
            "waypoints": [
                {
                    "waypoint_id":    wp.waypoint_id,
                    "name":           wp.name,
                    "fiku_shape":     wp.fiku_shape.value,
                    "zone_description": wp.zone_description,
                    "banner_density": wp.banner_density,
                    "primary_affiliate": wp.primary_affiliate.value,
                    "order":          wp.order,
                }
                for wp in sorted(self.waypoints.values(), key=lambda w: w.order)
            ],
            "walkers": [
                {
                    "walker_id":       d.walker_id,
                    "device_id":       d.device_id,
                    "device_type":     d.device_type.value,
                    "banners_received": len(d.received_banners),
                    "coupons_received": len(d.received_coupons),
                    "current_waypoint": d.current_waypoint,
                }
                for d in self.walkers.values()
            ],
            "retail_events": [
                {
                    "event_id":    ev.event_id,
                    "waypoint_id": ev.waypoint_id,
                    "waypoint_name": self.waypoints[ev.waypoint_id].name,
                    "banner_type": ev.banner_type.value,
                    "title":       ev.title,
                    "affiliate_platform": ev.affiliate_platform.value,
                    "discount_pct": ev.discount_pct,
                    "revenue_jpy": ev.revenue_jpy,
                    "received_by": ev.received_by,
                }
                for ev in self.retail_events
            ],
            "encounters": [
                {
                    "encounter_id":  enc.encounter_id,
                    "waypoint_id":   enc.waypoint_id,
                    "waypoint_name": self.waypoints[enc.waypoint_id].name,
                    "encounter_type": enc.encounter_type.value,
                    "participants":  enc.participants,
                    "dialogue_hint": enc.dialogue_hint,
                    "music_ref":     enc.music_ref,
                    "route_hint":    enc.route_hint,
                    "affiliate_link": enc.affiliate_link,
                    "scout_bonus":   enc.scout_bonus,
                }
                for enc in self.encounters
            ],
            "affiliate_hints": [
                {
                    "hint_id":          h.hint_id,
                    "platform":         h.platform.value,
                    "title":            h.title,
                    "description":      h.description,
                    "waypoint_sequence": h.waypoint_sequence,
                    "revenue_potential_jpy": h.revenue_potential_jpy,
                    "bingo_eligible":   h.bingo_eligible,
                }
                for h in self.affiliate_hints
            ],
            "routes": [
                {
                    "route_id":       r.route_id,
                    "walker_id":      r.walker_id,
                    "waypoint_count": len(r.waypoints),
                    "retail_events":  len(r.retail_events),
                    "encounters":     len(r.encounters),
                    "affiliate_hints": len(r.affiliate_hints),
                    "total_distance_m": r.total_distance_m,
                    "bingo_count":    r.bingo_count,
                    "status":         r.status.value,
                }
                for r in self.routes
            ],
            "results": [
                {
                    "spec_rev":               result.spec_rev,
                    "s1_milestone":           result.s1_milestone,
                    "total_waypoints":        result.total_waypoints,
                    "active_walkers":         result.active_walkers,
                    "total_retail_events":    result.total_retail_events,
                    "total_encounters":       result.total_encounters,
                    "scout_catch_count":      result.scout_catch_count,
                    "musician_artist_count":  result.musician_artist_count,
                    "total_affiliate_hints":  result.total_affiliate_hints,
                    "bingo_routes":           result.bingo_routes,
                    "route_bingo_revenue":    result.route_bingo_revenue,
                    "top_affiliate":          result.top_affiliate,
                    "amagi_route_bonus":      result.amagi_route_bonus,
                    "amagi_seed":             result.amagi_seed,
                }
            ],
            "session_log": self.session_log,
        }


# ── Default session factory ───────────────────────────────────────────────────

def default_city_walk_simulation_session(
    session_id: str = "city-walk-default",
) -> CityWalkSimulationSession:
    """FIKUアイコン×ウォークマン街歩きデフォルトセッション (cure-S1-r51).

    7経由地点 (FIKU全形状) × 3ウォーカー × 3小売イベント × 2エンカウンター × 3アフィリエイトヒント
    1完結ルート (5経由地点, BINGO達成 ≥ 3エンカウンター)

    経由地点シーケンス:
      1. LINE  → 渋谷ストリート (出発)
      2. CIRCLE → ハチ公広場 (Apple Musicバナー受信)
      3. CROSS → 神宮前交差点 (スカウト×キャッチエンカウンター)
      4. TRIANGLE → 明治神宮ランドマーク (音楽家×芸術家エンカウンター)
      5. SPIRAL → 竹下通り商店街 (クーポン受信 + 旅行ヒントエンカウンター)
      6. KNOT → 渋谷駅結節点 (Trip.comアフィリエイトリンク)
      7. MOUNTAIN → 天城高地目的地 (天城ボーナス×0.820, ルート終点)
    """
    s = CityWalkSimulationSession(session_id)

    # ── 7 waypoints (FIKU全形状) ─────────────────────────────────────────────
    wp_line     = s.add_waypoint("渋谷ストリート",        FikuZoneShape.LINE,     1)
    wp_circle   = s.add_waypoint("ハチ公広場",            FikuZoneShape.CIRCLE,   2)
    wp_cross    = s.add_waypoint("神宮前交差点",          FikuZoneShape.CROSS,    3)
    wp_triangle = s.add_waypoint("明治神宮ランドマーク",  FikuZoneShape.TRIANGLE, 4)
    wp_spiral   = s.add_waypoint("竹下通り商店街",        FikuZoneShape.SPIRAL,   5)
    wp_knot     = s.add_waypoint("渋谷駅結節点",          FikuZoneShape.KNOT,     6)
    wp_mountain = s.add_waypoint("天城高地目的地",        FikuZoneShape.MOUNTAIN, 7)

    # ── 3 walkers ────────────────────────────────────────────────────────────
    # 主要ウォーカー: ウォークマンプレイヤー持参
    s.add_walker("WALKMAN_A", WalkerRole.WALKMAN,     DeviceType.WALKMAN_PLAYER, wp_circle.waypoint_id)
    # スカウト: スマートフォン
    s.add_walker("SCOUT_X",   WalkerRole.SCOUT,       DeviceType.SMARTPHONE,     wp_cross.waypoint_id)
    # 音楽家: MRヘッドセット(絶対音感MR)
    s.add_walker("MUSICIAN_M", WalkerRole.MUSICIAN,   DeviceType.MR_HEADSET,     wp_triangle.waypoint_id)

    # ── 3 retail events ──────────────────────────────────────────────────────
    # 1. Apple Musicバナー @ ハチ公広場 (CIRCLE, 高密度)
    s.add_retail_event(
        waypoint_id=wp_circle.waypoint_id,
        banner_type=BannerType.MUSIC_AD,
        title="Apple Music Sonnet-Scoreプレイリスト — 街歩き専用キュレーション",
        description="Sonnet-Scoreアルゴリズム生成楽曲をウォークマンデバイスで受信。"
                    "ハチ公広場通過時に自動配信。",
        platform=AffiliatePlatform.APPLE_MUSIC,
        received_by="WALKMAN_A",
        discount_pct=0.0,
        revenue_jpy=15_800,
    )
    # 2. Trip.comアフィリエイトリンク @ 渋谷駅結節点 (KNOT)
    s.add_retail_event(
        waypoint_id=wp_knot.waypoint_id,
        banner_type=BannerType.AFFILIATE_LINK,
        title="Trip.com 天城ホームステッド周辺宿泊 × 渋谷発ルートパッケージ",
        description="渋谷→天城の複数経由地点ルートをTrip.comアフィリエイトリンクとして配信。"
                    "天城AMAGI_ROUTE_BONUS=0.820適用。",
        platform=AffiliatePlatform.TRIP_COM,
        received_by="WALKMAN_A",
        discount_pct=8.2,       # 天城ボーナス由来の8.2%割引
        revenue_jpy=42_000,
    )
    # 3. 商店街クーポン @ 竹下通り (SPIRAL, バナー密度最大)
    s.add_retail_event(
        waypoint_id=wp_spiral.waypoint_id,
        banner_type=BannerType.COUPON,
        title="竹下通り小売クーポン — FIKU SPIRAL ゾーン限定20%OFF",
        description="商店街螺旋動線(SPIRAL)に設置されたクーポン受信ポイント。"
                    "ウォークマンデバイスへの近接受信で自動発行。",
        platform=AffiliatePlatform.LOCAL_RETAIL,
        received_by="WALKMAN_A",
        discount_pct=20.0,
        revenue_jpy=8_500,
    )

    # ── 2 encounters ─────────────────────────────────────────────────────────
    # 1. SCOUT×CATCH @ 神宮前交差点 (CROSS)
    s.add_encounter(
        waypoint_id=wp_cross.waypoint_id,
        encounter_type=EncounterType.SCOUT_CATCH,
        participants=["SCOUT_X", "WALKMAN_A"],
        dialogue_hint=(
            "SCOUT: 「ちょっといいですか？次の目的地、天城まで行くルートを"
            "Trip.comで組んでみませんか？」\n"
            "WALKMAN_A: 「えっ、天城？渋谷からですか？」\n"
            "SCOUT: 「はい、FIKU KNOTを経由するルートで、"
            "AMAGI_ROUTE_BONUS=0.820の特典付きですよ。」"
        ),
        music_ref=None,
        route_hint="CROSS → SPIRAL → KNOT → MOUNTAIN (天城ルート推奨)",
        affiliate_link="trip.com/route/shibuya-amagi-walkman",
    )
    # 2. 音楽家×芸術家 @ 明治神宮ランドマーク (TRIANGLE)
    s.add_encounter(
        waypoint_id=wp_triangle.waypoint_id,
        encounter_type=EncounterType.MUSICIAN_ARTIST,
        participants=["MUSICIAN_M", "WALKMAN_A"],
        dialogue_hint=(
            "MUSICIAN_M: 「このランドマーク、FIKU TRIANGLEゾーンなんです。"
            "MRヘッドセットで絶対音感のパラメーターが表示されていて、"
            "このA音の周波数が440Hzで視覚化されているんですよ。」\n"
            "WALKMAN_A: 「ウォークマンにも受信されています！"
            "Sonnet-Scoreの楽曲ですね？」\n"
            "MUSICIAN_M: 「そうです。Apple Musicのバナーと連動して"
            "リアルタイムで楽曲が更新されています。」"
        ),
        music_ref="Sonnet-Score cure-S1-r51 TRIANGLE楽章 (絶対音感MR対応)",
        route_hint="TRIANGLE → SPIRAL → KNOT (音楽家推奨ルート)",
        affiliate_link="apple.music/playlist/sonnet-score-city-walk-r51",
    )

    # ── 3 affiliate hints (複数経由地点アフィリエイトルート) ─────────────────
    # 1. Trip.com 天城ルートパッケージ
    hint1 = s.add_affiliate_hint(
        route_id="WALKMAN_A",
        platform=AffiliatePlatform.TRIP_COM,
        title="Trip.com 渋谷→天城 FIKUルート完全パッケージ",
        description=(
            "KNOT(渋谷駅)を起点に複数経由地点を経て天城高地目的地(MOUNTAIN)へ。"
            "AMAGI_ROUTE_BONUS=0.820適用、天城ホームステッド宿泊込み。"
            "BINGO経由地点: CIRCLE→CROSS→TRIANGLE→SPIRAL→KNOT→MOUNTAIN"
        ),
        waypoint_sequence=["ハチ公広場", "神宮前交差点", "明治神宮ランドマーク",
                           "竹下通り商店街", "渋谷駅結節点", "天城高地目的地"],
        revenue_potential_jpy=78_000,
        bingo_eligible=True,     # 6経由地点 → BINGO対象
    )
    # 2. Apple Music 街歩きプレイリスト連動
    hint2 = s.add_affiliate_hint(
        route_id="WALKMAN_A",
        platform=AffiliatePlatform.APPLE_MUSIC,
        title="Apple Music Sonnet-Score街歩きプレイリスト × FIKU動線連動",
        description=(
            "CIRCLE(ハチ公広場)→TRIANGLE(明治神宮)の動線に合わせて"
            "Sonnet-Score楽曲がリアルタイム変化。"
            "絶対音感MRデバイス連動、ウォークマンプレイヤー受信対応。"
        ),
        waypoint_sequence=["ハチ公広場", "明治神宮ランドマーク"],
        revenue_potential_jpy=22_000,
        bingo_eligible=False,
    )
    # 3. ローカル小売 商店街クーポンルート
    hint3 = s.add_affiliate_hint(
        route_id="WALKMAN_A",
        platform=AffiliatePlatform.LOCAL_RETAIL,
        title="竹下通りSPIRALゾーン × ローカル小売クーポンルート",
        description=(
            "SPIRAL(竹下通り)の螺旋動線に沿ってクーポンを収集しながら歩く"
            "小売アフィリエイトルート。近接受信によるデバイスクーポン自動発行。"
        ),
        waypoint_sequence=["渋谷ストリート", "竹下通り商店街"],
        revenue_potential_jpy=12_500,
        bingo_eligible=False,
    )

    # 3. 旅行ルートヒント受信エンカウンター @ 渋谷駅結節点 (KNOT)
    s.add_encounter(
        waypoint_id=wp_knot.waypoint_id,
        encounter_type=EncounterType.TRAVEL_HINT,
        participants=["WALKMAN_A"],
        dialogue_hint=(
            "WALKMAN_A: (渋谷駅KNOTゾーンで Trip.com ルートヒントを受信)\n"
            "「天城行きパッケージが表示されました。"
            "渋谷→明治神宮→竹下通り→渋谷駅→天城。"
            "AMAGI_ROUTE_BONUS=0.820、宿泊込み78,000円。」"
        ),
        route_hint="KNOT → MOUNTAIN (天城高地目的地: 旅行アフィリエイト最終ヒント)",
        affiliate_link="trip.com/package/shibuya-amagi-r51",
    )

    # ── 1 route (WALKMAN_A: 5経由地点, BINGOルート) ──────────────────────────
    # エンカウンター3件(SCOUT_CATCH+MUSICIAN_ARTIST+TRAVEL_HINT) ≥ BINGO_THRESHOLD(3)
    s.add_route(
        walker_id="WALKMAN_A",
        waypoint_ids=[
            wp_circle.waypoint_id,
            wp_cross.waypoint_id,
            wp_triangle.waypoint_id,
            wp_spiral.waypoint_id,
            wp_knot.waypoint_id,
        ],
        total_distance_m=4_820,  # 渋谷エリア概算距離
        status=RouteStatus.COMPLETED,
    )

    # ── compute result ────────────────────────────────────────────────────────
    s.compute_walk_result()
    return s
