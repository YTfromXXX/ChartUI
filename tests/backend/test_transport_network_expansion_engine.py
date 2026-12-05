"""tests/backend/test_transport_network_expansion_engine.py — Transport Network Expansion Engine tests.

cure-S1-r54 — Phase BJ — 24 tests in 2 classes:
  TestTransportNetworkExpansionModule     (16) — unit tests for transport_network_expansion_engine.py
  TestTransportNetworkExpansionEndpoint    (8) — FastAPI GET /candy/transport/network/expansion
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

def _session(session_id: str = "transport-test-00"):
    from cure_oracle.transport_network_expansion_engine import default_transport_network_expansion_session
    return default_transport_network_expansion_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestTransportNetworkExpansionModule ───────────────────────────────────────

class TestTransportNetworkExpansionModule:
    """Unit tests for cure_oracle/transport_network_expansion_engine.py."""

    def test_current_rev_is_54(self):
        from cure_oracle.transport_network_expansion_engine import CURRENT_REV
        assert CURRENT_REV == 54

    def test_spec_rev_and_s1(self):
        from cure_oracle.transport_network_expansion_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r54"
        assert S1_MILESTONE == "S1"

    def test_network_constants(self):
        from cure_oracle.transport_network_expansion_engine import (
            TOTAL_STATIONS, SHINKANSEN_SERVICE_COUNT, FERRY_SERVICE_COUNT,
            TRANSPORT_BINGO_THRESHOLD, MAX_STATIONS,
        )
        assert TOTAL_STATIONS == 12
        assert SHINKANSEN_SERVICE_COUNT == 5
        assert FERRY_SERVICE_COUNT == 3
        assert TRANSPORT_BINGO_THRESHOLD == 3
        assert MAX_STATIONS == 30

    def test_amagi_and_bonus_constants(self):
        from cure_oracle.transport_network_expansion_engine import (
            AMAGI_TRANSPORT_BONUS, AMAGI_SEED,
            SHINKANSEN_SPEED_BONUS, FERRY_SEA_BONUS,
            TRANSPORT_BINGO_MULTIPLIER, GLOBAL_NETWORK_EVENT,
        )
        assert abs(AMAGI_TRANSPORT_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert abs(SHINKANSEN_SPEED_BONUS - 0.820) < 1e-9
        assert abs(FERRY_SEA_BONUS - 0.820) < 1e-9
        assert abs(TRANSPORT_BINGO_MULTIPLIER - 1.820) < 1e-9
        assert GLOBAL_NETWORK_EVENT == "TRANSPORT_NETWORK_FURUSATO_r54"

    def test_transport_mode_enum(self):
        from cure_oracle.transport_network_expansion_engine import TransportMode
        modes = {m.value for m in TransportMode}
        for expected in ("DRIVE", "SHINKANSEN", "FERRY", "WALK"):
            assert expected in modes

    def test_shinkansen_line_enum(self):
        from cure_oracle.transport_network_expansion_engine import ShinkansenLine
        lines = {l.value for l in ShinkansenLine}
        for expected in ("TOKAIDO", "SANYO", "TOHOKU", "KYUSHU", "HOKURIKU"):
            assert expected in lines

    def test_ferry_route_enum(self):
        from cure_oracle.transport_network_expansion_engine import FerryRoute
        routes = {r.value for r in FerryRoute}
        for expected in ("SEIKAN", "PACIFIC", "SETO_INLAND_SEA"):
            assert expected in routes

    def test_shinkansen_stations_have_shinkansen_mode(self):
        from cure_oracle.transport_network_expansion_engine import TransportMode
        s = _session()
        shinkansen_stations = [st for st in s.stations if st.shinkansen_lines]
        assert len(shinkansen_stations) > 0
        for st in shinkansen_stations:
            assert TransportMode.SHINKANSEN in st.available_modes, (
                f"{st.station_name} has shinkansen lines but no SHINKANSEN mode"
            )

    def test_amagi_station_transport_bonus(self):
        from cure_oracle.transport_network_expansion_engine import AMAGI_TRANSPORT_BONUS
        s = _session()
        amagi = next(st for st in s.stations if st.is_amagi_station)
        base = amagi.base_revenue_jpy   # 72,000
        expected = round(base * (1.0 + AMAGI_TRANSPORT_BONUS))
        assert amagi.total_revenue_jpy == expected
        assert expected == 131_040

    def test_shinkansen_speed_bonus_field(self):
        from cure_oracle.transport_network_expansion_engine import SHINKANSEN_SPEED_BONUS
        s = _session()
        for svc in s.shinkansen_services:
            assert abs(svc.speed_bonus - SHINKANSEN_SPEED_BONUS) < 1e-9

    def test_ferry_sea_bonus_field(self):
        from cure_oracle.transport_network_expansion_engine import FERRY_SEA_BONUS
        s = _session()
        for fv in s.ferry_services:
            assert abs(fv.sea_bonus - FERRY_SEA_BONUS) < 1e-9

    def test_default_session_12_stations(self):
        s = _session()
        assert len(s.stations) == 12

    def test_default_session_5_shinkansen_services(self):
        s = _session()
        assert len(s.shinkansen_services) == 5

    def test_default_session_3_ferry_services(self):
        s = _session()
        assert len(s.ferry_services) == 3

    def test_default_session_total_revenue(self):
        s = _session()
        result = s.compute_result()
        # Station: 1,282,040¥ + Shinkansen: 211,000¥ + Ferry: 145,000¥ = 1,638,040¥
        assert result.grand_total_revenue_jpy == 1_638_040

    def test_default_session_bingo_and_to_dict(self):
        from cure_oracle.transport_network_expansion_engine import TRANSPORT_BINGO_MULTIPLIER
        s = _session()
        result = s.compute_result()
        assert result.spec_rev == "cure-S1-r54"
        assert result.rev == 54
        assert result.s1_milestone == "S1"
        assert result.total_stations == 12
        assert result.visited_stations == 12
        assert result.shinkansen_services == 5
        assert result.ferry_services == 3
        # 12 visited ÷ 3 = 4
        assert result.bingo_count == 4
        expected_bonus = round(1_638_040 * (TRANSPORT_BINGO_MULTIPLIER - 1.0))
        assert result.bingo_revenue_bonus_jpy == expected_bonus
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968
        assert result.network_event_id == "TRANSPORT_NETWORK_FURUSATO_r54"

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "stations", "shinkansen_services",
                    "ferry_services", "network_stats", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 54
        assert d["s1_milestone"] == "S1"


# ── TestTransportNetworkExpansionEndpoint ─────────────────────────────────────

class TestTransportNetworkExpansionEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/transport/network/expansion."""

    def test_transport_network_expansion_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_transport_network_expansion_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/transport/network/expansion")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_54_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 54
        assert data.get("spec_rev") == "cure-S1-r54"

    def test_12_stations_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data.get("stations", [])) == 12

    def test_5_shinkansen_services_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert len(resp.json().get("shinkansen_services", [])) == 5

    def test_3_ferry_services_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert len(resp.json().get("ferry_services", [])) == 3

    def test_total_revenue_1638040(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transport/network/expansion",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        stats = resp.json().get("network_stats", {})
        assert stats.get("grand_total_revenue_jpy") == 1_638_040
        assert stats.get("bingo_count") == 4
        assert stats.get("network_event_id") == "TRANSPORT_NETWORK_FURUSATO_r54"

    def test_version_endpoint_has_transport_network_expansion(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "transport_network_expansion" in resp.json().get("endpoint_map", {})
