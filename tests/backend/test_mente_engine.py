"""tests/backend/test_mente_engine.py — MENTE Score Engine + Four Kings tests.

cure-{era}-r21 — B地点第二十四画面 (Phase AC) — 24 tests in 2 classes:
  TestMenteEngineModule     (16) — unit tests for mente_engine.py
  TestMenteEngineEndpoint    (8) — FastAPI GET /candy/mente/engine
"""

from __future__ import annotations

import math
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

def _session(session_id: str = "mente-test-00"):
    from cure_oracle.mente_engine import default_mente_session
    return default_mente_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestMenteEngineModule ─────────────────────────────────────────────────────

class TestMenteEngineModule:
    """Unit tests for cure_oracle/mente_engine.py."""

    def test_current_rev_is_21(self):
        from cure_oracle.mente_engine import CURRENT_REV
        assert CURRENT_REV == 21

    def test_phi_is_golden_ratio(self):
        from cure_oracle.mente_engine import PHI
        assert abs(PHI - (1 + math.sqrt(5)) / 2) < 1e-9

    def test_mente_const_is_phi_times_sqrt2(self):
        from cure_oracle.mente_engine import MENTE_CONST, PHI
        expected = PHI * math.sqrt(2)
        assert abs(MENTE_CONST - expected) < 1e-9

    def test_mente_threshold_equals_mente_const(self):
        from cure_oracle.mente_engine import MENTE_CONST, MENTE_THRESHOLD
        assert abs(MENTE_THRESHOLD - MENTE_CONST) < 1e-9

    def test_q_to_slot_s4(self):
        from cure_oracle.mente_engine import MenteSlot, q_to_slot
        assert q_to_slot(0.820) == MenteSlot.S4
        assert q_to_slot(0.75)  == MenteSlot.S4

    def test_q_to_slot_s3(self):
        from cure_oracle.mente_engine import MenteSlot, q_to_slot
        assert q_to_slot(0.600) == MenteSlot.S3
        assert q_to_slot(0.50)  == MenteSlot.S3

    def test_q_to_slot_s1(self):
        from cure_oracle.mente_engine import MenteSlot, q_to_slot
        assert q_to_slot(0.10) == MenteSlot.S1
        assert q_to_slot(0.0)  == MenteSlot.S1

    def test_era_for_total_baroque(self):
        from cure_oracle.mente_engine import era_for_total
        assert era_for_total(0.0) == "baroque"

    def test_era_for_total_romantic(self):
        from cure_oracle.mente_engine import MENTE_CONST, era_for_total
        assert era_for_total(MENTE_CONST * 0.9) == "romantic"

    def test_four_kings_complete_when_all_slots_filled(self):
        from cure_oracle.mente_engine import MenteRun
        run = MenteRun(run_id="test-r")
        run.add_slot("PA", "L",          0.820)   # S4
        run.add_slot("PB", "N",          0.600)   # S3
        run.add_slot("PC", "ACTIVIST",   0.350)   # S2
        run.add_slot("PD", "HONEY_BUNNY",0.100)   # S1
        assert run.four_kings.is_four_kings() is True

    def test_four_kings_incomplete_missing_s1(self):
        from cure_oracle.mente_engine import MenteRun
        run = MenteRun(run_id="test-r2")
        run.add_slot("PA", "L", 0.820)   # S4
        run.add_slot("PB", "N", 0.600)   # S3
        run.add_slot("PC", "A", 0.350)   # S2
        assert run.four_kings.is_four_kings() is False
        assert "S1" in run.missing_slots()

    def test_run1_mente_achieved(self):
        s = _session()
        run1 = s.runs[0]
        assert run1.mente_achieved is True

    def test_run2_mente_not_achieved(self):
        s = _session()
        run2 = s.runs[1]
        assert run2.mente_achieved is False

    def test_engine_summary_has_expected_keys(self):
        s = _session()
        summary = s.get_engine_summary()
        for key in ("session_id", "total_runs", "achieved_runs",
                    "four_kings_runs", "cumulative_mente",
                    "current_era", "phi", "mente_const",
                    "mente_threshold", "era_order"):
            assert key in summary, f"missing key: {key}"
        assert summary["total_runs"] == 2
        assert summary["achieved_runs"] == 1

    def test_slot_weight_s4_is_largest(self):
        from cure_oracle.mente_engine import MenteSlot, slot_weight
        assert slot_weight(MenteSlot.S4) > slot_weight(MenteSlot.S3)
        assert slot_weight(MenteSlot.S3) > slot_weight(MenteSlot.S2)
        assert slot_weight(MenteSlot.S2) > slot_weight(MenteSlot.S1)

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "engine_summary", "runs", "current_run", "engine_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 21


# ── TestMenteEngineEndpoint ───────────────────────────────────────────────────

class TestMenteEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/mente/engine."""

    def test_mente_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_mente_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/mente/engine")
        assert resp.status_code in (401, 403, 422)

    def test_mente_engine_summary_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("engine_summary", {})
        assert summary.get("total_runs") == 2
        assert summary.get("achieved_runs") == 1
        assert abs(summary.get("mente_const", 0) - 2.2882) < 0.001

    def test_mente_runs_count(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        runs = resp.json().get("runs", [])
        assert len(runs) == 2

    def test_mente_run1_four_kings_complete(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        run1 = resp.json()["runs"][0]
        assert run1["four_kings"]["four_kings_complete"] is True
        assert run1["mente_achieved"] is True

    def test_mente_run2_not_achieved(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        run2 = resp.json()["runs"][1]
        assert run2["mente_achieved"] is False
        assert len(run2["four_kings"]["missing_slots"]) > 0

    def test_mente_new_run_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/engine",
            params={"token": "testtoken123", "new_run": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["engine_summary"]["total_runs"] >= 2

    def test_version_endpoint_has_mente_engine(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "mente_engine" in resp.json().get("endpoint_map", {})
