"""cure_oracle/mente_amagi_dual_loop_engine.py — MENTE-AMAGI Dual Loop Synchronization Engine.

cure-S1-r55 — Phase BK
  LOOP-A: AMAGI axis  (bonus ×0.820, rotation 0°,   hub: AMAGI)
  LOOP-B: MENTE axis  (target 1.5,  rotation 135°,  hub: MENTE)
Galaxy routes classified as ANIMATION (3) or WHITE_PAPER (3).
QPU circuit synthesis preparation: sync_ratio ≥ 0.820 activates QPU_CIRCUIT_SYNTHESIS_PREP_r55.
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# ── constants ─────────────────────────────────────────────────────────────────

CURRENT_REV: int = 55
SPEC_REV: str = "cure-S1-r55"
S1_MILESTONE: str = "S1"

AMAGI_DUAL_BONUS: float = 0.820
AMAGI_SEED: int = 1968
MENTE_TARGET_SCORE: float = 1.5
MENTE_SYNC_ROTATION_DEG: int = 135      # counterclockwise degrees from AMAGI axis
DUAL_LOOP_SYNC_MULTIPLIER: float = 1.820
QPU_CIRCUIT_PREP_THRESHOLD: float = 0.820

AMAGI_LOOP_TABS: int = 25
MENTE_LOOP_TABS: int = 25
TOTAL_DUAL_LOOP_TABS: int = AMAGI_LOOP_TABS + MENTE_LOOP_TABS   # 50

DUAL_LOOP_BINGO_THRESHOLD: int = 10     # tabs per bingo
GALAXY_ANIMATION_COUNT: int = 3
GALAXY_WHITEPAPER_COUNT: int = 3
TOTAL_GALAXY_ROUTES: int = GALAXY_ANIMATION_COUNT + GALAXY_WHITEPAPER_COUNT  # 6

# ── computed revenue constants (module-level, deterministic) ──────────────────

_CITY_TAB_BASE_REVENUES: tuple[int, ...] = (
    18200, 15800, 22100, 16500, 19800, 17200, 21000, 15500, 20300, 18900,
    16700, 22500, 17800, 19100, 21300, 16000, 18600, 20800, 17400, 19500,
)
_BANNER_TAB_BASE_REVENUES: tuple[int, ...] = (62000, 71500, 58000, 78000, 55000)
_ALL_TAB_BASE: tuple[int, ...] = (*_CITY_TAB_BASE_REVENUES, *_BANNER_TAB_BASE_REVENUES)

_AMAGI_FACTOR: float = 1.0 + AMAGI_DUAL_BONUS                           # 1.820
_MENTE_ROTATION_BONUS: float = MENTE_SYNC_ROTATION_DEG / 360.0 * AMAGI_DUAL_BONUS  # 0.3075
_MENTE_FACTOR: float = 1.0 + _MENTE_ROTATION_BONUS                      # 1.3075

AMAGI_LOOP_BASE_REVENUE_JPY: int = sum(round(r * _AMAGI_FACTOR) for r in _ALL_TAB_BASE)
MENTE_LOOP_BASE_REVENUE_JPY: int = sum(round(r * _MENTE_FACTOR) for r in _ALL_TAB_BASE)
PRESYNC_TOTAL_JPY: int = AMAGI_LOOP_BASE_REVENUE_JPY + MENTE_LOOP_BASE_REVENUE_JPY
DUAL_SYNC_BONUS_JPY: int = round(PRESYNC_TOTAL_JPY * (DUAL_LOOP_SYNC_MULTIPLIER - 1.0))
GRAND_TOTAL_DUAL_LOOP_JPY: int = PRESYNC_TOTAL_JPY + DUAL_SYNC_BONUS_JPY

DUAL_LOOP_BONUS_EVENT: str = "MENTE_AMAGI_DUAL_SYNC_r55"
GLOBAL_QPU_CIRCUIT_EVENT: str = "QPU_CIRCUIT_SYNTHESIS_PREP_r55"

# ── enums ─────────────────────────────────────────────────────────────────────

class LoopType(str, Enum):
    AMAGI = "AMAGI"
    MENTE = "MENTE"


class GalaxyRouteCategory(str, Enum):
    ANIMATION = "ANIMATION"
    WHITE_PAPER = "WHITE_PAPER"


class SyncStatus(str, Enum):
    DESYNC = "DESYNC"
    PARTIAL_SYNC = "PARTIAL_SYNC"
    FULL_SYNC = "FULL_SYNC"


# ── dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class DualLoopTab:
    tab_id: str
    loop_type: LoopType
    tab_index: int
    rotation_offset_deg: float          # 0.0 for AMAGI, 135.0 for MENTE
    base_revenue_jpy: int
    scratched: bool = False
    fiku_shape: str = ""

    @property
    def total_revenue_jpy(self) -> int:
        factor = _AMAGI_FACTOR if self.loop_type == LoopType.AMAGI else _MENTE_FACTOR
        return round(self.base_revenue_jpy * factor)


@dataclass
class GalaxyRoute:
    route_id: str
    from_station: str
    to_station: str
    transport_type: str
    category: GalaxyRouteCategory
    display_name: str
    is_amagi_route: bool = False


@dataclass
class MenteAmagiStats:
    amagi_scratched: int
    mente_scratched: int
    amagi_revenue_jpy: int
    mente_revenue_jpy: int
    presync_total_jpy: int
    dual_sync_bonus_jpy: int
    grand_total_jpy: int
    sync_ratio: float
    sync_status: SyncStatus
    dual_bonus_activated: bool
    bingo_count: int
    animation_routes: int
    whitepaper_routes: int
    qpu_circuit_prep_ready: bool


@dataclass
class DualLoopResult:
    spec_rev: str
    rev: int
    s1_milestone: str
    session_id: str
    tick: str
    amagi_loop_tabs: int
    mente_loop_tabs: int
    total_dual_loop_tabs: int
    mente_sync_rotation_deg: int
    amagi_loop_revenue_jpy: int
    mente_loop_revenue_jpy: int
    presync_total_jpy: int
    dual_sync_bonus_jpy: int
    grand_total_jpy: int
    sync_status: str
    sync_ratio: float
    dual_bonus_activated: bool
    bingo_count: int
    animation_routes: int
    whitepaper_routes: int
    total_galaxy_routes: int
    qpu_circuit_prep_ready: bool
    amagi_bonus: float
    amagi_seed: int
    network_event_id: str
    qpu_event_id: str


# ── session class ─────────────────────────────────────────────────────────────

class MenteAmagiDualLoopSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.created_at: datetime.datetime = datetime.datetime.now(datetime.timezone.utc)
        self.amagi_tabs: list[DualLoopTab] = []
        self.mente_tabs: list[DualLoopTab] = []
        self.galaxy_routes: list[GalaxyRoute] = []
        self.session_log: list[str] = []

    def add_amagi_tab(self, tab: DualLoopTab) -> None:
        self.amagi_tabs.append(tab)
        self.session_log.append(f"[AMAGI] tab {tab.tab_index}: ¥{tab.base_revenue_jpy}")

    def add_mente_tab(self, tab: DualLoopTab) -> None:
        self.mente_tabs.append(tab)
        self.session_log.append(
            f"[MENTE+{MENTE_SYNC_ROTATION_DEG}°] tab {tab.tab_index}: ¥{tab.base_revenue_jpy}"
        )

    def add_galaxy_route(self, route: GalaxyRoute) -> None:
        self.galaxy_routes.append(route)
        self.session_log.append(f"[GALAXY/{route.category.value}] {route.display_name}")

    def compute_stats(self) -> MenteAmagiStats:
        amagi_sc = sum(1 for t in self.amagi_tabs if t.scratched)
        mente_sc = sum(1 for t in self.mente_tabs if t.scratched)
        amagi_rev = sum(t.total_revenue_jpy for t in self.amagi_tabs if t.scratched)
        mente_rev = sum(t.total_revenue_jpy for t in self.mente_tabs if t.scratched)
        presync = amagi_rev + mente_rev
        dual_activated = (amagi_sc == AMAGI_LOOP_TABS and mente_sc == MENTE_LOOP_TABS)
        sync_bonus = round(presync * (DUAL_LOOP_SYNC_MULTIPLIER - 1.0)) if dual_activated else 0
        grand = presync + sync_bonus
        total_sc = amagi_sc + mente_sc
        diff = abs(amagi_sc - mente_sc)
        sync_ratio = max(0.0, 1.0 - diff / (total_sc + 1)) if total_sc > 0 else 0.0
        if sync_ratio >= 1.0:
            sync_st = SyncStatus.FULL_SYNC
        elif sync_ratio >= 0.5:
            sync_st = SyncStatus.PARTIAL_SYNC
        else:
            sync_st = SyncStatus.DESYNC
        bingo = total_sc // DUAL_LOOP_BINGO_THRESHOLD
        anim = sum(1 for r in self.galaxy_routes if r.category == GalaxyRouteCategory.ANIMATION)
        wp = sum(1 for r in self.galaxy_routes if r.category == GalaxyRouteCategory.WHITE_PAPER)
        qpu_ready = dual_activated and sync_ratio >= QPU_CIRCUIT_PREP_THRESHOLD
        return MenteAmagiStats(
            amagi_scratched=amagi_sc, mente_scratched=mente_sc,
            amagi_revenue_jpy=amagi_rev, mente_revenue_jpy=mente_rev,
            presync_total_jpy=presync, dual_sync_bonus_jpy=sync_bonus,
            grand_total_jpy=grand, sync_ratio=sync_ratio, sync_status=sync_st,
            dual_bonus_activated=dual_activated, bingo_count=bingo,
            animation_routes=anim, whitepaper_routes=wp,
            qpu_circuit_prep_ready=qpu_ready,
        )

    def compute_result(self) -> DualLoopResult:
        st = self.compute_stats()
        tick = self.created_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        return DualLoopResult(
            spec_rev=SPEC_REV, rev=CURRENT_REV, s1_milestone=S1_MILESTONE,
            session_id=self.session_id, tick=tick,
            amagi_loop_tabs=len(self.amagi_tabs),
            mente_loop_tabs=len(self.mente_tabs),
            total_dual_loop_tabs=len(self.amagi_tabs) + len(self.mente_tabs),
            mente_sync_rotation_deg=MENTE_SYNC_ROTATION_DEG,
            amagi_loop_revenue_jpy=st.amagi_revenue_jpy,
            mente_loop_revenue_jpy=st.mente_revenue_jpy,
            presync_total_jpy=st.presync_total_jpy,
            dual_sync_bonus_jpy=st.dual_sync_bonus_jpy,
            grand_total_jpy=st.grand_total_jpy,
            sync_status=st.sync_status.value,
            sync_ratio=round(st.sync_ratio, 6),
            dual_bonus_activated=st.dual_bonus_activated,
            bingo_count=st.bingo_count,
            animation_routes=st.animation_routes,
            whitepaper_routes=st.whitepaper_routes,
            total_galaxy_routes=st.animation_routes + st.whitepaper_routes,
            qpu_circuit_prep_ready=st.qpu_circuit_prep_ready,
            amagi_bonus=AMAGI_DUAL_BONUS, amagi_seed=AMAGI_SEED,
            network_event_id=DUAL_LOOP_BONUS_EVENT,
            qpu_event_id=GLOBAL_QPU_CIRCUIT_EVENT,
        )

    def to_dict(self) -> dict[str, Any]:
        result = self.compute_result()
        stats = self.compute_stats()
        return {
            "spec_rev": result.spec_rev, "rev": result.rev,
            "s1_milestone": result.s1_milestone,
            "session_id": result.session_id, "tick": result.tick,
            "session_summary": {
                "amagi_loop_tabs": result.amagi_loop_tabs,
                "mente_loop_tabs": result.mente_loop_tabs,
                "total_dual_loop_tabs": result.total_dual_loop_tabs,
                "mente_sync_rotation_deg": result.mente_sync_rotation_deg,
                "grand_total_jpy": result.grand_total_jpy,
                "sync_status": result.sync_status,
                "dual_bonus_activated": result.dual_bonus_activated,
                "qpu_circuit_prep_ready": result.qpu_circuit_prep_ready,
            },
            "amagi_tabs": [
                {
                    "tab_id": t.tab_id, "loop_type": t.loop_type.value,
                    "tab_index": t.tab_index,
                    "rotation_offset_deg": t.rotation_offset_deg,
                    "base_revenue_jpy": t.base_revenue_jpy,
                    "total_revenue_jpy": t.total_revenue_jpy,
                    "scratched": t.scratched, "fiku_shape": t.fiku_shape,
                }
                for t in self.amagi_tabs
            ],
            "mente_tabs": [
                {
                    "tab_id": t.tab_id, "loop_type": t.loop_type.value,
                    "tab_index": t.tab_index,
                    "rotation_offset_deg": t.rotation_offset_deg,
                    "base_revenue_jpy": t.base_revenue_jpy,
                    "total_revenue_jpy": t.total_revenue_jpy,
                    "scratched": t.scratched, "fiku_shape": t.fiku_shape,
                }
                for t in self.mente_tabs
            ],
            "galaxy_routes": [
                {
                    "route_id": r.route_id, "from_station": r.from_station,
                    "to_station": r.to_station, "transport_type": r.transport_type,
                    "category": r.category.value, "display_name": r.display_name,
                    "is_amagi_route": r.is_amagi_route,
                }
                for r in self.galaxy_routes
            ],
            "stats": {
                "amagi_scratched": stats.amagi_scratched,
                "mente_scratched": stats.mente_scratched,
                "amagi_revenue_jpy": stats.amagi_revenue_jpy,
                "mente_revenue_jpy": stats.mente_revenue_jpy,
                "presync_total_jpy": stats.presync_total_jpy,
                "dual_sync_bonus_jpy": stats.dual_sync_bonus_jpy,
                "grand_total_jpy": stats.grand_total_jpy,
                "sync_ratio": round(stats.sync_ratio, 6),
                "sync_status": stats.sync_status.value,
                "bingo_count": stats.bingo_count,
                "animation_routes": stats.animation_routes,
                "whitepaper_routes": stats.whitepaper_routes,
                "qpu_circuit_prep_ready": stats.qpu_circuit_prep_ready,
            },
            "results": {
                "spec_rev": result.spec_rev, "rev": result.rev,
                "amagi_loop_revenue_jpy": result.amagi_loop_revenue_jpy,
                "mente_loop_revenue_jpy": result.mente_loop_revenue_jpy,
                "presync_total_jpy": result.presync_total_jpy,
                "dual_sync_bonus_jpy": result.dual_sync_bonus_jpy,
                "grand_total_jpy": result.grand_total_jpy,
                "bingo_count": result.bingo_count,
                "total_galaxy_routes": result.total_galaxy_routes,
                "amagi_bonus": result.amagi_bonus,
                "amagi_seed": result.amagi_seed,
                "network_event_id": result.network_event_id,
                "qpu_event_id": result.qpu_event_id,
            },
            "session_log": self.session_log,
        }


# ── factory ───────────────────────────────────────────────────────────────────

_FIKU_SHAPES: tuple[str, ...] = (
    "LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"
)
_MENTE_FIKU_OFFSET: int = MENTE_SYNC_ROTATION_DEG // 15  # 9


def default_mente_amagi_dual_loop_session(
    session_id: str,
) -> MenteAmagiDualLoopSession:
    """Return a completed dual-loop session: 25 AMAGI + 25 MENTE tabs, 6 galaxy routes."""
    s = MenteAmagiDualLoopSession(session_id)

    for i, rev in enumerate(_ALL_TAB_BASE):
        s.add_amagi_tab(DualLoopTab(
            tab_id=f"amagi-tab-{i:02d}", loop_type=LoopType.AMAGI,
            tab_index=i, rotation_offset_deg=0.0,
            base_revenue_jpy=rev, scratched=True,
            fiku_shape=_FIKU_SHAPES[i % len(_FIKU_SHAPES)],
        ))

    for i, rev in enumerate(_ALL_TAB_BASE):
        s.add_mente_tab(DualLoopTab(
            tab_id=f"mente-tab-{i:02d}", loop_type=LoopType.MENTE,
            tab_index=i, rotation_offset_deg=float(MENTE_SYNC_ROTATION_DEG),
            base_revenue_jpy=rev, scratched=True,
            fiku_shape=_FIKU_SHAPES[(i + _MENTE_FIKU_OFFSET) % len(_FIKU_SHAPES)],
        ))

    for route in (
        GalaxyRoute("gr-anim-01", "東京", "金沢", "SHINKANSEN",
                    GalaxyRouteCategory.ANIMATION, "東京→金沢(北陸新幹線かがやき)"),
        GalaxyRoute("gr-anim-02", "東京", "博多", "SHINKANSEN",
                    GalaxyRouteCategory.ANIMATION, "東京→博多(東海道/山陽のぞみ)"),
        GalaxyRoute("gr-anim-03", "広島", "松山", "FERRY",
                    GalaxyRouteCategory.ANIMATION, "広島→松山(瀬戸内フェリー)"),
        GalaxyRoute("gr-wp-01", "函館", "東京", "FERRY",
                    GalaxyRouteCategory.WHITE_PAPER, "函館→東京(青函フェリー航路)"),
        GalaxyRoute("gr-wp-02", "大阪", "鹿児島", "FERRY",
                    GalaxyRouteCategory.WHITE_PAPER, "大阪→鹿児島(太平洋フェリーきそ)"),
        GalaxyRoute("gr-wp-03", "仙台", "天城", "DRIVE",
                    GalaxyRouteCategory.WHITE_PAPER, "仙台→天城(DRIVE/AMAGI航路)",
                    is_amagi_route=True),
    ):
        s.add_galaxy_route(route)

    s.session_log.append(
        f"[DUAL_SYNC] AMAGI×0.820 ↔ MENTE×{MENTE_SYNC_ROTATION_DEG}° "
        f"PRESYNC=¥{PRESYNC_TOTAL_JPY:,} → GRAND=¥{GRAND_TOTAL_DUAL_LOOP_JPY:,}"
    )
    s.session_log.append(f"[QPU_PREP] {GLOBAL_QPU_CIRCUIT_EVENT} — READY")
    return s
