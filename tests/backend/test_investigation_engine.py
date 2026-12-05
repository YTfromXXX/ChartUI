"""tests/backend/test_investigation_engine.py — Investigation Progress Engine tests.

cure-{era}-r28 — B地点第三十一画面 (Phase AJ) — 24 tests in 2 classes:
  TestInvestigationEngineModule     (16) — unit tests for investigation_engine.py
  TestInvestigationEngineEndpoint    (8) — FastAPI GET /candy/investigation/progress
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

def _session(session_id: str = "inv-test-00"):
    from cure_oracle.investigation_engine import default_investigation_session
    return default_investigation_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestInvestigationEngineModule ─────────────────────────────────────────────

class TestInvestigationEngineModule:
    """Unit tests for cure_oracle/investigation_engine.py."""

    def test_current_rev_is_28(self):
        from cure_oracle.investigation_engine import CURRENT_REV
        assert CURRENT_REV == 28

    def test_constants(self):
        from cure_oracle.investigation_engine import (
            AMAGI_FIELD_BONUS, HONEY_BUNNY_TASK_GAIN,
            GUILTY_EVIDENCE_THRESHOLD, MOUNTAIN_CENTER_Q_MIN,
            INVESTIGATION_MAX,
        )
        assert abs(AMAGI_FIELD_BONUS - 0.820) < 1e-9
        assert abs(HONEY_BUNNY_TASK_GAIN - 0.10) < 1e-9
        assert abs(GUILTY_EVIDENCE_THRESHOLD - 1.0) < 1e-9
        assert abs(MOUNTAIN_CENTER_Q_MIN - 0.75) < 1e-9
        assert INVESTIGATION_MAX == 5.0

    def test_evidence_type_values(self):
        from cure_oracle.investigation_engine import EvidenceType
        values = {e.value for e in EvidenceType}
        assert "PHYSICAL" in values
        assert "TESTIMONY" in values
        assert "DIGITAL" in values
        assert "WITNESS" in values

    def test_task_type_values(self):
        from cure_oracle.investigation_engine import TaskType
        values = {t.value for t in TaskType}
        assert "SURVEILLANCE" in values
        assert "FIELD_WORK" in values
        assert "ANALYSIS" in values
        assert "INTERCEPT" in values

    def test_judgment_range_values(self):
        from cure_oracle.investigation_engine import JudgmentRange
        assert JudgmentRange.SINGLE_COLUMN.value == "SINGLE_COLUMN"
        assert JudgmentRange.ALL_COLUMNS.value == "ALL_COLUMNS"

    def test_field_effect_values(self):
        from cure_oracle.investigation_engine import FieldEffect
        assert FieldEffect.AMAGI_HIGH_GROUND.value == "AMAGI_HIGH_GROUND"
        assert FieldEffect.STANDARD.value == "STANDARD"

    def test_add_task_increases_progress(self):
        from cure_oracle.investigation_engine import InvestigationSession, TaskType
        s = InvestigationSession(session_id="task-test")
        s.add_task("Player_HoneyBunny", "HONEY_BUNNY", TaskType.FIELD_WORK, completed=True)
        assert abs(s.investigation_progress - 0.10) < 1e-9

    def test_add_task_incomplete_no_gain(self):
        from cure_oracle.investigation_engine import InvestigationSession, TaskType
        s = InvestigationSession(session_id="task-test-2")
        s.add_task("Player_HoneyBunny", "HONEY_BUNNY", TaskType.FIELD_WORK, completed=False)
        assert s.investigation_progress == 0.0

    def test_advance_tick_amagi_bonus(self):
        from cure_oracle.investigation_engine import (
            InvestigationSession, FieldEffect, AMAGI_FIELD_BONUS,
        )
        s = InvestigationSession(session_id="tick-test")
        rec = s.advance_tick(FieldEffect.AMAGI_HIGH_GROUND)
        assert abs(rec.bonus_applied - AMAGI_FIELD_BONUS) < 1e-9
        assert abs(s.investigation_progress - AMAGI_FIELD_BONUS) < 1e-9

    def test_advance_tick_standard_no_bonus(self):
        from cure_oracle.investigation_engine import InvestigationSession, FieldEffect
        s = InvestigationSession(session_id="tick-std-test")
        rec = s.advance_tick(FieldEffect.STANDARD)
        assert rec.bonus_applied == 0.0
        assert s.investigation_progress == 0.0

    def test_heaven_judgment_mountain_s4_all_columns(self):
        from cure_oracle.investigation_engine import (
            InvestigationSession, JudgmentRange, MenteZone,
        )
        s = InvestigationSession(session_id="hj-test")
        rec = s.heaven_judgment("Player_Kiral", center_q=0.82, target_ids=["P1", "P2", "P3"])
        assert rec.judgment_range == JudgmentRange.ALL_COLUMNS
        assert rec.mente_zone == MenteZone.S4
        assert rec.is_full_range() is True
        assert len(rec.target_ids) == 3

    def test_heaven_judgment_below_q_min_single_column(self):
        from cure_oracle.investigation_engine import (
            InvestigationSession, JudgmentRange,
        )
        s = InvestigationSession(session_id="hj-low-test")
        rec = s.heaven_judgment("Player_Kiral", center_q=0.60, target_ids=["P1"])
        assert rec.judgment_range == JudgmentRange.SINGLE_COLUMN
        assert rec.is_full_range() is False

    def test_collect_evidence_and_is_guilty(self):
        from cure_oracle.investigation_engine import (
            InvestigationSession, EvidenceType,
        )
        s = InvestigationSession(session_id="evidence-test")
        s.collect_evidence("Player_HoneyBunny", "HONEY_BUNNY",
                           EvidenceType.PHYSICAL, "Player_Kiral", weight=0.6)
        s.collect_evidence("Player_N", "N",
                           EvidenceType.TESTIMONY, "Player_Kiral", weight=0.5)
        assert s.total_evidence_weight("Player_Kiral") == pytest.approx(1.1)
        assert s.is_guilty("Player_Kiral") is True

    def test_progress_capped_at_max(self):
        from cure_oracle.investigation_engine import (
            InvestigationSession, FieldEffect, INVESTIGATION_MAX,
        )
        s = InvestigationSession(session_id="cap-test")
        for _ in range(10):
            s.advance_tick(FieldEffect.AMAGI_HIGH_GROUND)
        assert s.investigation_progress <= INVESTIGATION_MAX

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_tasks"] == 3
        assert summary["completed_tasks"] == 3
        assert summary["total_evidence"] == 2
        assert summary["total_ticks"] == 3
        assert summary["heaven_judgments"] == 1
        assert summary["full_range_judgments"] == 1
        assert abs(summary["amagi_field_bonus"] - 0.820) < 1e-9

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "evidence_records", "task_records",
                    "tick_records", "heaven_judgments", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 28


# ── TestInvestigationEngineEndpoint ───────────────────────────────────────────

class TestInvestigationEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/investigation/progress."""

    def test_investigation_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_investigation_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/investigation/progress")
        assert resp.status_code in (401, 403, 422)

    def test_investigation_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_tasks"] == 3
        assert summary["completed_tasks"] == 3
        assert summary["total_evidence"] == 2
        assert summary["total_ticks"] == 3
        assert summary["heaven_judgments"] == 1
        assert summary["full_range_judgments"] == 1

    def test_amagi_field_bonus_in_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json()["session_summary"]
        assert abs(summary["amagi_field_bonus"] - 0.820) < 1e-6

    def test_tick_records_all_amagi(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        ticks = resp.json().get("tick_records", [])
        assert len(ticks) == 3
        for t in ticks:
            assert t["field_effect"] == "AMAGI_HIGH_GROUND"
            assert abs(t["bonus_applied"] - 0.820) < 1e-6

    def test_heaven_judgment_all_columns(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        judgments = resp.json().get("heaven_judgments", [])
        assert len(judgments) == 1
        j = judgments[0]
        assert j["judgment_range"] == "ALL_COLUMNS"
        assert j["mente_zone"] == "S4"
        assert j["is_full_range"] is True
        assert j["center_q"] >= 0.75

    def test_evidence_records(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/investigation/progress",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        evidence = resp.json().get("evidence_records", [])
        assert len(evidence) == 2
        types = {e["evidence_type"] for e in evidence}
        assert "PHYSICAL" in types
        assert "TESTIMONY" in types

    def test_version_endpoint_has_investigation(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "investigation" in resp.json().get("endpoint_map", {})
