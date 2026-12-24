"""tests/backend/test_mente_amagi_dual_loop_engine.py — MENTE-AMAGI Dual Loop Sync Engine tests.

cure-S1-r55 — Phase BK — 24 tests in 2 classes:
  TestMenteAmagiDualLoopModule     (16) — unit tests for mente_amagi_dual_loop_engine.py
  TestMenteAmagiDualLoopEndpoint    (8) — FastAPI GET /candy/mente/amagi/dual/loop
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

def _session(session_id: str = "mente-amagi-test-00"):
    from cure_oracle.mente_amagi_dual_loop_engine import default_mente_amagi_dual_loop_session
    return default_mente_amagi_dual_loop_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestMenteAmagiDualLoopModule ──────────────────────────────────────────────

class TestMenteAmagiDualLoopModule:
    """Unit tests for cure_oracle/mente_amagi_dual_loop_engine.py."""

    def test_current_rev_is_55(self):
        from cure_oracle.mente_amagi_dual_loop_engine import CURRENT_REV
        assert CURRENT_REV == 55

    def test_spec_rev_and_s1(self):
        from cure_oracle.mente_amagi_dual_loop_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r55"
        assert S1_MILESTONE == "S1"

    def test_mente_sync_rotation_135deg(self):
        from cure_oracle.mente_amagi_dual_loop_engine import MENTE_SYNC_ROTATION_DEG
        assert MENTE_SYNC_ROTATION_DEG == 135

    def test_dual_loop_tab_counts(self):
        from cure_oracle.mente_amagi_dual_loop_engine import (
            AMAGI_LOOP_TABS, MENTE_LOOP_TABS, TOTAL_DUAL_LOOP_TABS,
            DUAL_LOOP_BINGO_THRESHOLD,
        )
        assert AMAGI_LOOP_TABS == 25
        assert MENTE_LOOP_TABS == 25
        assert TOTAL_DUAL_LOOP_TABS == 50
        assert DUAL_LOOP_BINGO_THRESHOLD == 10

    def test_galaxy_route_counts(self):
        from cure_oracle.mente_amagi_dual_loop_engine import (
            GALAXY_ANIMATION_COUNT, GALAXY_WHITEPAPER_COUNT, TOTAL_GALAXY_ROUTES,
        )
        assert GALAXY_ANIMATION_COUNT == 3
        assert GALAXY_WHITEPAPER_COUNT == 3
        assert TOTAL_GALAXY_ROUTES == 6

    def test_amagi_and_mente_constants(self):
        from cure_oracle.mente_amagi_dual_loop_engine import (
            AMAGI_DUAL_BONUS, AMAGI_SEED, MENTE_TARGET_SCORE,
        )
        assert abs(AMAGI_DUAL_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert abs(MENTE_TARGET_SCORE - 1.5) < 1e-9

    def test_dual_loop_sync_multiplier(self):
        from cure_oracle.mente_amagi_dual_loop_engine import DUAL_LOOP_SYNC_MULTIPLIER
        assert abs(DUAL_LOOP_SYNC_MULTIPLIER - 1.820) < 1e-9

    def test_qpu_circuit_prep_threshold(self):
        from cure_oracle.mente_amagi_dual_loop_engine import QPU_CIRCUIT_PREP_THRESHOLD
        assert abs(QPU_CIRCUIT_PREP_THRESHOLD - 0.820) < 1e-9

    def test_galaxy_route_category_enum(self):
        from cure_oracle.mente_amagi_dual_loop_engine import GalaxyRouteCategory
        cats = {c.value for c in GalaxyRouteCategory}
        assert "ANIMATION" in cats
        assert "WHITE_PAPER" in cats

    def test_loop_type_enum(self):
        from cure_oracle.mente_amagi_dual_loop_engine import LoopType
        types = {t.value for t in LoopType}
        assert "AMAGI" in types
        assert "MENTE" in types

    def test_sync_status_enum(self):
        from cure_oracle.mente_amagi_dual_loop_engine import SyncStatus
        statuses = {s.value for s in SyncStatus}
        for expected in ("DESYNC", "PARTIAL_SYNC", "FULL_SYNC"):
            assert expected in statuses

    def test_amagi_loop_revenue_matches_constant(self):
        from cure_oracle.mente_amagi_dual_loop_engine import AMAGI_LOOP_BASE_REVENUE_JPY
        s = _session()
        result = s.compute_result()
        assert result.amagi_loop_revenue_jpy == AMAGI_LOOP_BASE_REVENUE_JPY

    def test_mente_loop_revenue_matches_constant(self):
        from cure_oracle.mente_amagi_dual_loop_engine import MENTE_LOOP_BASE_REVENUE_JPY
        s = _session()
        result = s.compute_result()
        assert result.mente_loop_revenue_jpy == MENTE_LOOP_BASE_REVENUE_JPY

    def test_grand_total_matches_constant(self):
        from cure_oracle.mente_amagi_dual_loop_engine import (
            GRAND_TOTAL_DUAL_LOOP_JPY, PRESYNC_TOTAL_JPY, DUAL_SYNC_BONUS_JPY,
        )
        s = _session()
        result = s.compute_result()
        assert result.presync_total_jpy == PRESYNC_TOTAL_JPY
        assert result.dual_sync_bonus_jpy == DUAL_SYNC_BONUS_JPY
        assert result.grand_total_jpy == GRAND_TOTAL_DUAL_LOOP_JPY

    def test_default_session_full_sync_and_qpu_ready(self):
        s = _session()
        result = s.compute_result()
        assert result.amagi_loop_tabs == 25
        assert result.mente_loop_tabs == 25
        assert result.total_dual_loop_tabs == 50
        assert result.mente_sync_rotation_deg == 135
        assert result.sync_status == "FULL_SYNC"
        assert abs(result.sync_ratio - 1.0) < 1e-6
        assert result.dual_bonus_activated is True
        assert result.qpu_circuit_prep_ready is True
        assert result.animation_routes == 3
        assert result.whitepaper_routes == 3
        assert result.total_galaxy_routes == 6
        assert result.network_event_id == "MENTE_AMAGI_DUAL_SYNC_r55"
        assert result.qpu_event_id == "QPU_CIRCUIT_SYNTHESIS_PREP_r55"
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968

    def test_default_session_bingo_count_5(self):
        from cure_oracle.mente_amagi_dual_loop_engine import (
            TOTAL_DUAL_LOOP_TABS, DUAL_LOOP_BINGO_THRESHOLD,
        )
        s = _session()
        result = s.compute_result()
        assert result.bingo_count == TOTAL_DUAL_LOOP_TABS // DUAL_LOOP_BINGO_THRESHOLD
        assert result.bingo_count == 5

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "amagi_tabs", "mente_tabs",
                    "galaxy_routes", "stats", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 55
        assert d["s1_milestone"] == "S1"


# ── TestMenteAmagiDualLoopEndpoint ────────────────────────────────────────────

class TestMenteAmagiDualLoopEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/mente/amagi/dual/loop."""

    def test_mente_amagi_dual_loop_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_mente_amagi_dual_loop_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/mente/amagi/dual/loop")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_55_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 55
        assert data.get("spec_rev") == "cure-S1-r55"

    def test_dual_loop_tab_counts_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data.get("amagi_tabs", [])) == 25
        assert len(data.get("mente_tabs", [])) == 25
        summary = data.get("session_summary", {})
        assert summary.get("total_dual_loop_tabs") == 50
        assert summary.get("mente_sync_rotation_deg") == 135

    def test_galaxy_route_classification_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        routes = resp.json().get("galaxy_routes", [])
        assert len(routes) == 6
        anim = [r for r in routes if r["category"] == "ANIMATION"]
        wp = [r for r in routes if r["category"] == "WHITE_PAPER"]
        assert len(anim) == 3
        assert len(wp) == 3

    def test_full_sync_and_dual_bonus_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        summary = data.get("session_summary", {})
        assert summary.get("sync_status") == "FULL_SYNC"
        assert summary.get("dual_bonus_activated") is True
        assert summary.get("qpu_circuit_prep_ready") is True
        stats = data.get("stats", {})
        assert stats.get("sync_status") == "FULL_SYNC"

    def test_grand_total_in_response(self):
        from cure_oracle.mente_amagi_dual_loop_engine import GRAND_TOTAL_DUAL_LOOP_JPY
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/amagi/dual/loop",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_summary"]["grand_total_jpy"] == GRAND_TOTAL_DUAL_LOOP_JPY
        assert data["results"]["grand_total_jpy"] == GRAND_TOTAL_DUAL_LOOP_JPY
        assert data["results"]["network_event_id"] == "MENTE_AMAGI_DUAL_SYNC_r55"
        assert data["results"]["qpu_event_id"] == "QPU_CIRCUIT_SYNTHESIS_PREP_r55"

    def test_version_endpoint_has_mente_amagi_dual_loop(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "mente_amagi_dual_loop" in resp.json().get("endpoint_map", {})
