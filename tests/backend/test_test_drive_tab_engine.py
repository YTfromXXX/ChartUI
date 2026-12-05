"""tests/backend/test_test_drive_tab_engine.py — Test Drive Tab Engine tests.

cure-S1-r52 — Phase BH — 24 tests in 2 classes:
  TestTestDriveTabModule     (16) — unit tests for test_drive_tab_engine.py
  TestTestDriveTabEndpoint    (8) — FastAPI GET /candy/test/drive/tabs
"""

from __future__ import annotations

from typing import Iterator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _patch_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CURE_API_TOKENS", "op:OPERATOR:testtoken123")


@pytest.fixture(autouse=True)
def _mock_qiskit() -> Iterator[None]:
    va_mock = MagicMock()
    va_mock.run.return_value = MagicMock(
        runs=[], synthesized=MagicMock(
            mente_total=1.5, mente_achieved=False, four_kings=False,
            missing_slots=[], slots={},
        ),
        observe_receipt={}, run_id="test-run-id",
        born_at="2026-01-01T00:00:00+00:00",
    )
    with (
        patch("cure_oracle.accelerator.VirtualAccelerator.run", va_mock.run),
        patch("cure_oracle.round_circuit.round_circuit", MagicMock(
            return_value={"result": "mocked", "era": "baroque"}
        )),
        patch("cure_oracle.round_circuit.spiral_preview", MagicMock(return_value="mock_b64")),
    ):
        yield


# ── helpers ───────────────────────────────────────────────────────────────────

def _session(session_id: str = "drive-test-00"):
    from cure_oracle.test_drive_tab_engine import default_test_drive_tab_session
    return default_test_drive_tab_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestTestDriveTabModule ────────────────────────────────────────────────────

class TestTestDriveTabModule:
    """Unit tests for cure_oracle/test_drive_tab_engine.py."""

    def test_current_rev_is_52(self):
        from cure_oracle.test_drive_tab_engine import CURRENT_REV
        assert CURRENT_REV == 52

    def test_spec_rev_and_s1(self):
        from cure_oracle.test_drive_tab_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r52"
        assert S1_MILESTONE == "S1"

    def test_grid_constants(self):
        from cure_oracle.test_drive_tab_engine import (
            CITY_GRID_SIZE, BANNER_SLOTS, TOTAL_TABS,
            MAGIC_CIRCLE_THRESHOLD, PARTIAL_CIRCLE_THRESHOLD,
        )
        assert CITY_GRID_SIZE == 20
        assert BANNER_SLOTS == 5
        assert TOTAL_TABS == 25
        assert MAGIC_CIRCLE_THRESHOLD == 25
        assert PARTIAL_CIRCLE_THRESHOLD == 15

    def test_drive_constants(self):
        from cure_oracle.test_drive_tab_engine import (
            AMAGI_DRIVE_BONUS, AMAGI_SEED,
            BINGO_DRIVE_THRESHOLD, DRIVE_BINGO_MULTIPLIER,
            GLOBAL_AD_CONFERENCE_ID,
        )
        assert abs(AMAGI_DRIVE_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert BINGO_DRIVE_THRESHOLD == 3
        assert abs(DRIVE_BINGO_MULTIPLIER - 1.820) < 1e-9
        assert GLOBAL_AD_CONFERENCE_ID == "WORLD_AD_CONFERENCE_r52"

    def test_all_nav_zone_shapes(self):
        from cure_oracle.test_drive_tab_engine import NavZoneShape
        shapes = {s.value for s in NavZoneShape}
        for expected in ("LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"):
            assert expected in shapes

    def test_all_banner_products(self):
        from cure_oracle.test_drive_tab_engine import BannerProduct
        products = {p.value for p in BannerProduct}
        for expected in ("APPLE_MUSIC", "TRIP_COM", "LOCAL_RETAIL", "IBM_QUANTUM", "MULTI_AD"):
            assert expected in products

    def test_magic_circle_status_world_conference(self):
        from cure_oracle.test_drive_tab_engine import (
            TestDriveTabSession, TabType, NavZoneShape, BannerProduct,
            MagicCircleStatus,
        )
        s = TestDriveTabSession("mc-test")
        s.init_board()
        # add 20 city + 5 banner, all activated
        for i in range(1, 21):
            s.add_tab(i, TabType.CITY_ZONE, f"Zone{i}", NavZoneShape.LINE, activated=True, revenue_jpy=1000)
        for idx, prod in enumerate(BannerProduct, start=21):
            s.add_tab(idx, TabType.BANNER_SLOT, f"Banner{idx}", banner_product=prod, activated=True, revenue_jpy=1000)
        s.board.update_status()
        assert s.board.status == MagicCircleStatus.WORLD_CONFERENCE
        assert s.board.conference_mode is True

    def test_magic_circle_status_partial(self):
        from cure_oracle.test_drive_tab_engine import (
            TestDriveTabSession, TabType, NavZoneShape, MagicCircleStatus,
        )
        s = TestDriveTabSession("partial-test")
        s.init_board()
        for i in range(1, 17):  # 16 activated < 25 but >= 15
            s.add_tab(i, TabType.CITY_ZONE, f"Zone{i}", NavZoneShape.CIRCLE, activated=True, revenue_jpy=1000)
        for i in range(17, 26):  # rest not activated
            s.add_tab(i, TabType.CITY_ZONE, f"Zone{i}", NavZoneShape.LINE, activated=False)
        s.board.update_status()
        assert s.board.status == MagicCircleStatus.PARTIAL

    def test_magic_circle_status_incomplete(self):
        from cure_oracle.test_drive_tab_engine import (
            TestDriveTabSession, TabType, NavZoneShape, MagicCircleStatus,
        )
        s = TestDriveTabSession("incomplete-test")
        s.init_board()
        for i in range(1, 11):  # only 10 activated < 15
            s.add_tab(i, TabType.CITY_ZONE, f"Zone{i}", NavZoneShape.CROSS, activated=True, revenue_jpy=500)
        for i in range(11, 26):
            s.add_tab(i, TabType.CITY_ZONE, f"Zone{i}", NavZoneShape.LINE, activated=False)
        s.board.update_status()
        assert s.board.status == MagicCircleStatus.INCOMPLETE

    def test_drive_route_bingo(self):
        from cure_oracle.test_drive_tab_engine import (
            TestDriveTabSession, DrivePhase, NavZoneShape, BINGO_DRIVE_THRESHOLD,
        )
        s = TestDriveTabSession("bingo-route-test")
        route = s.add_drive_route("r-bingo", "DRV", DrivePhase.COMPLETE)
        for i, shape in enumerate([
            NavZoneShape.LINE, NavZoneShape.CIRCLE, NavZoneShape.CROSS,
            NavZoneShape.TRIANGLE, NavZoneShape.SPIRAL, NavZoneShape.KNOT,
        ], start=1):
            route.add_waypoint(f"tab-{i:02d}", i, f"Loc{i}", shape, distance_km=1.0)
        # 6 unique tabs → 6 // 3 = 2
        assert route.bingo_count == 2

    def test_drive_route_max_limit(self):
        from cure_oracle.test_drive_tab_engine import (
            TestDriveTabSession, DrivePhase, MAX_DRIVE_ROUTES,
        )
        s = TestDriveTabSession("max-route-test")
        for i in range(MAX_DRIVE_ROUTES):
            s.add_drive_route(f"r-{i}", f"DRV{i}", DrivePhase.DEPARTURE)
        with pytest.raises(ValueError):
            s.add_drive_route("overflow", "DRV_OVF", DrivePhase.DEPARTURE)

    def test_default_session_25_tabs(self):
        s = _session()
        assert s.board is not None
        assert len(s.board.tabs) == 25

    def test_default_session_20_city_5_banner(self):
        from cure_oracle.test_drive_tab_engine import TabType
        s = _session()
        city = sum(1 for t in s.board.tabs if t.tab_type == TabType.CITY_ZONE)
        banner = sum(1 for t in s.board.tabs if t.tab_type == TabType.BANNER_SLOT)
        assert city == 20
        assert banner == 5

    def test_default_session_all_7_fiku_shapes(self):
        from cure_oracle.test_drive_tab_engine import TabType
        s = _session()
        city_tabs = [t for t in s.board.tabs if t.tab_type == TabType.CITY_ZONE]
        shapes = {t.zone_shape.value for t in city_tabs if t.zone_shape}
        for expected in ("LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"):
            assert expected in shapes, f"Missing shape: {expected}"

    def test_default_session_world_conference(self):
        from cure_oracle.test_drive_tab_engine import MagicCircleStatus
        s = _session()
        assert s.board.status == MagicCircleStatus.WORLD_CONFERENCE
        assert s.board.conference_mode is True

    def test_default_session_total_revenue(self):
        s = _session()
        # city total = 361,000; banner total = 319,000; grand = 680,000
        assert s.board.total_ad_revenue_jpy == 680_000

    def test_default_session_drive_route_bingo(self):
        s = _session()
        assert len(s.drive_routes) == 1
        route = s.drive_routes[0]
        assert len(route.waypoints) == 7
        # 7 unique tabs → 7 // 3 = 2
        assert route.bingo_count == 2

    def test_default_session_result_and_to_dict(self):
        s = _session()
        result = s._results[0] if s._results else s.compute_result()
        assert result.spec_rev == "cure-S1-r52"
        assert result.rev == 52
        assert result.s1_milestone == "S1"
        assert result.total_tabs == 25
        assert result.city_tabs == 20
        assert result.banner_tabs == 5
        assert result.activated_tabs == 25
        assert result.magic_circle_status == "WORLD_CONFERENCE"
        assert result.world_conference_triggered is True
        assert result.total_drive_routes == 1
        assert result.total_bingo_count == 2
        assert result.total_ad_revenue_jpy == 680_000
        assert result.bingo_revenue_bonus_jpy == round(680_000 * (1.820 - 1.0))
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968
        assert result.global_conference_id == "WORLD_AD_CONFERENCE_r52"

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "magic_circle_board", "drive_routes",
                    "ad_conference", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 52
        assert d["s1_milestone"] == "S1"


# ── TestTestDriveTabEndpoint ──────────────────────────────────────────────────

class TestTestDriveTabEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/test/drive/tabs."""

    def test_test_drive_tabs_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_test_drive_tabs_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/test/drive/tabs")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_52_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 52
        assert data.get("spec_rev") == "cure-S1-r52"

    def test_25_tabs_total(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        board = resp.json().get("magic_circle_board", {})
        assert board.get("total_tabs") == 25
        assert board.get("city_tabs") == 20
        assert board.get("banner_tabs") == 5

    def test_world_conference_triggered(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        board = resp.json().get("magic_circle_board", {})
        assert board.get("status") == "WORLD_CONFERENCE"
        assert board.get("conference_mode") is True
        assert board.get("total_ad_revenue_jpy") == 680_000

    def test_all_banner_slots_activated(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tabs = resp.json().get("magic_circle_board", {}).get("tabs", [])
        banner_tabs = [t for t in tabs if t["tab_type"] == "BANNER_SLOT"]
        assert len(banner_tabs) == 5
        products = {t["banner_product"] for t in banner_tabs}
        for expected in ("APPLE_MUSIC", "TRIP_COM", "LOCAL_RETAIL", "IBM_QUANTUM", "MULTI_AD"):
            assert expected in products
        assert all(t["activated"] for t in banner_tabs)

    def test_ad_conference_world_conference(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/test/drive/tabs",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        conf = resp.json().get("ad_conference", {})
        assert conf.get("conference_id") == "WORLD_AD_CONFERENCE_r52"
        assert conf.get("world_conference_triggered") is True
        assert conf.get("total_global_revenue_jpy") == 680_000
        assert conf.get("bingo_bonus_jpy") == round(680_000 * (1.820 - 1.0))

    def test_version_endpoint_has_test_drive_tabs(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "test_drive_tabs" in resp.json().get("endpoint_map", {})
