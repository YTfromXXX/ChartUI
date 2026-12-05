"""tests/backend/test_city_walk_simulation_engine.py — City Walk Simulation Engine tests.

cure-S1-r51 — B地点第五十四画面 (Phase BG) — 24 tests in 2 classes:
  TestCityWalkSimulationModule     (16) — unit tests for city_walk_simulation_engine.py
  TestCityWalkSimulationEndpoint    (8) — FastAPI GET /candy/city/walk/simulation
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

def _session(session_id: str = "city-walk-test-00"):
    from cure_oracle.city_walk_simulation_engine import default_city_walk_simulation_session
    return default_city_walk_simulation_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestCityWalkSimulationModule ──────────────────────────────────────────────

class TestCityWalkSimulationModule:
    """Unit tests for cure_oracle/city_walk_simulation_engine.py."""

    def test_current_rev_is_51(self):
        from cure_oracle.city_walk_simulation_engine import CURRENT_REV
        assert CURRENT_REV == 51

    def test_spec_rev_and_s1(self):
        from cure_oracle.city_walk_simulation_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r51"
        assert S1_MILESTONE == "S1"

    def test_constants(self):
        from cure_oracle.city_walk_simulation_engine import (
            AMAGI_ROUTE_BONUS, AMAGI_SEED, SCOUT_CATCH_BONUS,
            MAX_WAYPOINTS, MAX_WALKERS, BINGO_ENCOUNTER_THRESHOLD,
            ROUTE_BINGO_MULTIPLIER,
        )
        assert abs(AMAGI_ROUTE_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert abs(SCOUT_CATCH_BONUS - 0.820) < 1e-9
        assert MAX_WAYPOINTS == 7
        assert MAX_WALKERS == 20
        assert BINGO_ENCOUNTER_THRESHOLD == 3
        assert abs(ROUTE_BINGO_MULTIPLIER - 1.820) < 1e-9

    def test_fiku_zone_all_seven_shapes(self):
        from cure_oracle.city_walk_simulation_engine import FikuZoneShape
        shapes = {s.value for s in FikuZoneShape}
        assert shapes == {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"}

    def test_zone_banner_density_spiral_max(self):
        from cure_oracle.city_walk_simulation_engine import FikuZoneShape, _ZONE_BANNER_DENSITY
        assert _ZONE_BANNER_DENSITY[FikuZoneShape.SPIRAL] == 1.0
        assert _ZONE_BANNER_DENSITY[FikuZoneShape.LINE] < 1.0

    def test_zone_primary_affiliate_map(self):
        from cure_oracle.city_walk_simulation_engine import (
            FikuZoneShape, AffiliatePlatform, _ZONE_PRIMARY_AFFILIATE,
        )
        assert _ZONE_PRIMARY_AFFILIATE[FikuZoneShape.KNOT] == AffiliatePlatform.TRIP_COM
        assert _ZONE_PRIMARY_AFFILIATE[FikuZoneShape.MOUNTAIN] == AffiliatePlatform.TRIP_COM
        assert _ZONE_PRIMARY_AFFILIATE[FikuZoneShape.CIRCLE] == AffiliatePlatform.APPLE_MUSIC
        assert _ZONE_PRIMARY_AFFILIATE[FikuZoneShape.TRIANGLE] == AffiliatePlatform.APPLE_MUSIC

    def test_scout_catch_bonus_on_encounter(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, WalkerRole, DeviceType,
            EncounterType, SCOUT_CATCH_BONUS,
        )
        s = CityWalkSimulationSession("enc-test")
        wp = s.add_waypoint("Test Cross", FikuZoneShape.CROSS, 1)
        s.add_walker("W1", WalkerRole.SCOUT, DeviceType.SMARTPHONE, wp.waypoint_id)
        enc = s.add_encounter(
            wp.waypoint_id, EncounterType.SCOUT_CATCH, ["W1"],
            "scout dialogue",
        )
        assert enc.scout_bonus == SCOUT_CATCH_BONUS
        assert enc.encounter_type == EncounterType.SCOUT_CATCH

    def test_musician_artist_encounter_no_scout_bonus(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, WalkerRole, DeviceType,
            EncounterType,
        )
        s = CityWalkSimulationSession("ma-test")
        wp = s.add_waypoint("Test Triangle", FikuZoneShape.TRIANGLE, 1)
        s.add_walker("M1", WalkerRole.MUSICIAN, DeviceType.MR_HEADSET, wp.waypoint_id)
        enc = s.add_encounter(
            wp.waypoint_id, EncounterType.MUSICIAN_ARTIST, ["M1"],
            "musician dialogue", music_ref="Sonnet-Score track",
        )
        assert enc.scout_bonus == 0.0
        assert enc.music_ref == "Sonnet-Score track"

    def test_retail_event_coupon_goes_to_coupons(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, WalkerRole, DeviceType,
            BannerType, AffiliatePlatform,
        )
        s = CityWalkSimulationSession("coupon-test")
        wp = s.add_waypoint("SPIRAL zone", FikuZoneShape.SPIRAL, 1)
        s.add_walker("W1", WalkerRole.WALKMAN, DeviceType.WALKMAN_PLAYER, wp.waypoint_id)
        ev = s.add_retail_event(
            wp.waypoint_id, BannerType.COUPON, "Test Coupon", "desc",
            AffiliatePlatform.LOCAL_RETAIL, "W1", discount_pct=20.0, revenue_jpy=5000,
        )
        assert ev.banner_type == BannerType.COUPON
        assert ev.event_id in s.walkers["W1"].received_coupons
        assert ev.event_id not in s.walkers["W1"].received_banners

    def test_add_waypoint_max_limit(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, MAX_WAYPOINTS,
        )
        s = CityWalkSimulationSession("max-wp-test")
        shapes = list(FikuZoneShape)
        for i in range(MAX_WAYPOINTS):
            s.add_waypoint(f"WP{i}", shapes[i % len(shapes)], i + 1)
        with pytest.raises(ValueError):
            s.add_waypoint("OVERFLOW", FikuZoneShape.LINE, MAX_WAYPOINTS + 1)

    def test_bingo_route_threshold(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, WalkerRole, DeviceType,
            EncounterType, RouteStatus, BINGO_ENCOUNTER_THRESHOLD,
        )
        s = CityWalkSimulationSession("bingo-test")
        wp = s.add_waypoint("Cross", FikuZoneShape.CROSS, 1)
        s.add_walker("W1", WalkerRole.WALKMAN, DeviceType.WALKMAN_PLAYER, wp.waypoint_id)
        for i in range(BINGO_ENCOUNTER_THRESHOLD):
            s.add_encounter(wp.waypoint_id, EncounterType.SCOUT_CATCH, ["W1"], f"enc{i}")
        route = s.add_route("W1", [wp.waypoint_id], 500, RouteStatus.COMPLETED)
        assert route.bingo_count == 1

    def test_no_bingo_below_threshold(self):
        from cure_oracle.city_walk_simulation_engine import (
            CityWalkSimulationSession, FikuZoneShape, WalkerRole, DeviceType,
            EncounterType, RouteStatus, BINGO_ENCOUNTER_THRESHOLD,
        )
        s = CityWalkSimulationSession("no-bingo-test")
        wp = s.add_waypoint("Cross", FikuZoneShape.CROSS, 1)
        s.add_walker("W1", WalkerRole.WALKMAN, DeviceType.WALKMAN_PLAYER, wp.waypoint_id)
        for i in range(BINGO_ENCOUNTER_THRESHOLD - 1):
            s.add_encounter(wp.waypoint_id, EncounterType.SCOUT_CATCH, ["W1"], f"enc{i}")
        route = s.add_route("W1", [wp.waypoint_id], 500, RouteStatus.COMPLETED)
        assert route.bingo_count == 0

    def test_default_session_seven_waypoints(self):
        s = _session()
        assert len(s.waypoints) == 7
        shapes = {wp.fiku_shape.value for wp in s.waypoints.values()}
        assert shapes == {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"}

    def test_default_session_three_walkers(self):
        s = _session()
        assert len(s.walkers) == 3
        walker_ids = set(s.walkers.keys())
        assert "WALKMAN_A" in walker_ids
        assert "SCOUT_X" in walker_ids
        assert "MUSICIAN_M" in walker_ids
        assert s.walkers["MUSICIAN_M"].device_type.value == "MR_HEADSET"

    def test_default_session_scout_catch_musician_artist(self):
        s = _session()
        assert len(s.encounters) == 3
        types = {e.encounter_type.value for e in s.encounters}
        assert "SCOUT_CATCH" in types
        assert "MUSICIAN_ARTIST" in types
        assert "TRAVEL_HINT" in types
        scout_enc = next(e for e in s.encounters if e.encounter_type.value == "SCOUT_CATCH")
        assert abs(scout_enc.scout_bonus - 0.820) < 1e-9
        musician_enc = next(e for e in s.encounters if e.encounter_type.value == "MUSICIAN_ARTIST")
        assert musician_enc.music_ref is not None
        assert musician_enc.route_hint is not None

    def test_default_session_result_and_to_dict(self):
        s = _session()
        result = s.results[0]
        assert result.spec_rev == "cure-S1-r51"
        assert result.s1_milestone == "S1"
        assert result.total_waypoints == 7
        assert result.active_walkers == 3
        assert result.total_retail_events == 3
        assert result.total_encounters == 3
        assert result.scout_catch_count == 1
        assert result.musician_artist_count == 1
        assert result.total_affiliate_hints == 3
        assert result.bingo_routes == 1   # WALKMAN_A: 2enc + 1 travel_hint ≥ 3
        assert result.top_affiliate in ("TRIP_COM", "APPLE_MUSIC", "LOCAL_RETAIL")
        assert abs(result.amagi_route_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "waypoints", "walkers", "retail_events",
                    "encounters", "affiliate_hints", "routes", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 51
        assert d["s1_milestone"] == "S1"
        assert len(d["waypoints"]) == 7
        # waypoints sorted by order
        orders = [wp["order"] for wp in d["waypoints"]]
        assert orders == sorted(orders)


# ── TestCityWalkSimulationEndpoint ────────────────────────────────────────────

class TestCityWalkSimulationEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/city/walk/simulation."""

    def test_city_walk_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_city_walk_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/city/walk/simulation")
        assert resp.status_code in (401, 403, 422)

    def test_s1_rev51_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 51
        assert data.get("spec_rev") == "cure-S1-r51"

    def test_seven_waypoints_all_fiku_shapes(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        waypoints = resp.json().get("waypoints", [])
        assert len(waypoints) == 7
        shapes = {wp["fiku_shape"] for wp in waypoints}
        assert shapes == {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"}

    def test_scout_catch_musician_artist_encounters(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        encounters = resp.json().get("encounters", [])
        assert len(encounters) == 3
        types = {e["encounter_type"] for e in encounters}
        assert "SCOUT_CATCH" in types
        assert "MUSICIAN_ARTIST" in types
        assert "TRAVEL_HINT" in types
        scout = next(e for e in encounters if e["encounter_type"] == "SCOUT_CATCH")
        assert abs(scout["scout_bonus"] - 0.820) < 1e-3
        musician = next(e for e in encounters if e["encounter_type"] == "MUSICIAN_ARTIST")
        assert musician["music_ref"] is not None
        assert musician["route_hint"] is not None

    def test_three_retail_events_banner_coupon_affiliate(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        events = resp.json().get("retail_events", [])
        assert len(events) == 3
        platforms = {e["affiliate_platform"] for e in events}
        assert "APPLE_MUSIC" in platforms
        assert "TRIP_COM" in platforms
        assert "LOCAL_RETAIL" in platforms
        coupon = next((e for e in events if e["banner_type"] == "COUPON"), None)
        assert coupon is not None
        assert coupon["discount_pct"] == 20.0

    def test_three_affiliate_hints_trip_apple_local(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/city/walk/simulation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        hints = resp.json().get("affiliate_hints", [])
        assert len(hints) == 3
        platforms = {h["platform"] for h in hints}
        assert "TRIP_COM" in platforms
        assert "APPLE_MUSIC" in platforms
        assert "LOCAL_RETAIL" in platforms
        trip_hint = next(h for h in hints if h["platform"] == "TRIP_COM")
        assert trip_hint["bingo_eligible"] is True
        assert len(trip_hint["waypoint_sequence"]) >= 5

    def test_version_endpoint_has_city_walk(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "city_walk" in resp.json().get("endpoint_map", {})
