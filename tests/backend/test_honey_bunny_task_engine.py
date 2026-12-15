"""tests/backend/test_honey_bunny_task_engine.py — Honey Bunny Task Engine tests.

cure-{era}-r40 — B地点第四十三画面 (Phase AV) — 24 tests in 2 classes:
  TestHoneyBunnyTaskModule     (16) — unit tests for honey_bunny_task_engine.py
  TestHoneyBunnyTaskEndpoint    (8) — FastAPI GET /candy/honey/bunny/task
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

def _session(session_id: str = "hb-test-00"):
    from cure_oracle.honey_bunny_task_engine import default_honey_bunny_task_session
    return default_honey_bunny_task_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestHoneyBunnyTaskModule ──────────────────────────────────────────────────

class TestHoneyBunnyTaskModule:
    """Unit tests for cure_oracle/honey_bunny_task_engine.py."""

    def test_current_rev_is_40(self):
        from cure_oracle.honey_bunny_task_engine import CURRENT_REV
        assert CURRENT_REV == 40

    def test_constants(self):
        from cure_oracle.honey_bunny_task_engine import (
            TASK_BASE_PROGRESS, EVIDENCE_WEIGHT, MAX_TASKS_PER_PHASE,
            AMAGI_TASK_BONUS, TASK_BPM_OPENING, TASK_BPM_MIDGAME,
            TASK_BPM_ENDGAME, GRID_SIZE, AMAGI_SEED,
        )
        assert abs(TASK_BASE_PROGRESS - 0.15) < 1e-9
        assert abs(EVIDENCE_WEIGHT - 0.25) < 1e-9
        assert MAX_TASKS_PER_PHASE == 5
        assert abs(AMAGI_TASK_BONUS - 0.820) < 1e-9
        assert TASK_BPM_OPENING == 90
        assert TASK_BPM_MIDGAME == 115
        assert TASK_BPM_ENDGAME == 140
        assert GRID_SIZE == 21
        assert AMAGI_SEED == 1968

    def test_task_type_values(self):
        from cure_oracle.honey_bunny_task_engine import TaskType
        values = {t.value for t in TaskType}
        assert "SURVEILLANCE" in values
        assert "EVIDENCE_COLLECT" in values
        assert "WITNESS_INTERVIEW" in values
        assert "CAMERA_DEPLOY" in values
        assert "FIELD_RECON" in values

    def test_board_phase_bpm_map(self):
        from cure_oracle.honey_bunny_task_engine import (
            BoardPhaseTask, TASK_BPM_OPENING, TASK_BPM_MIDGAME, TASK_BPM_ENDGAME,
            HoneyBunnyTaskSession, TaskType,
        )
        s = HoneyBunnyTaskSession("bpm-test")
        t_open = s.assign_task("hb", TaskType.SURVEILLANCE, BoardPhaseTask.OPENING)
        t_mid = s.assign_task("hb", TaskType.EVIDENCE_COLLECT, BoardPhaseTask.MIDGAME)
        t_end = s.assign_task("hb", TaskType.FIELD_RECON, BoardPhaseTask.ENDGAME)
        assert t_open.bpm == TASK_BPM_OPENING
        assert t_mid.bpm == TASK_BPM_MIDGAME
        assert t_end.bpm == TASK_BPM_ENDGAME

    def test_assign_task_in_progress(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, TaskType, BoardPhaseTask, TaskStatus,
        )
        s = HoneyBunnyTaskSession("assign-test")
        t = s.assign_task("hb", TaskType.SURVEILLANCE, BoardPhaseTask.OPENING)
        assert t.status == TaskStatus.IN_PROGRESS
        assert len(s.tasks) == 1

    def test_complete_task_success(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, TaskType, BoardPhaseTask, TaskStatus,
            TASK_BASE_PROGRESS,
        )
        s = HoneyBunnyTaskSession("complete-test")
        t = s.assign_task("hb", TaskType.SURVEILLANCE, BoardPhaseTask.OPENING)
        s.complete_task(t.task_id, "hb", succeeded=True)
        assert t.status == TaskStatus.COMPLETED
        assert abs(t.progress_gained - TASK_BASE_PROGRESS) < 1e-9

    def test_complete_task_failed(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, TaskType, BoardPhaseTask, TaskStatus,
        )
        s = HoneyBunnyTaskSession("fail-test")
        t = s.assign_task("hb", TaskType.WITNESS_INTERVIEW, BoardPhaseTask.MIDGAME)
        s.complete_task(t.task_id, "hb", succeeded=False)
        assert t.status == TaskStatus.FAILED
        assert t.progress_gained == 0.0

    def test_collect_evidence(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, EvidenceType,
        )
        s = HoneyBunnyTaskSession("ev-test")
        ev = s.collect_evidence("hb", EvidenceType.PHOTO, "監視映像")
        assert ev.evidence_type == EvidenceType.PHOTO
        assert len(s.evidence) == 1

    def test_apply_amagi_bonus(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, AMAGI_TASK_BONUS,
        )
        s = HoneyBunnyTaskSession("bonus-test")
        bonus = s.apply_amagi_bonus()
        assert abs(bonus - AMAGI_TASK_BONUS) < 1e-9
        assert s._amagi_bonus_applied is True

    def test_compute_result_no_bonus(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, TaskType, BoardPhaseTask,
            TASK_BASE_PROGRESS, EVIDENCE_WEIGHT, EvidenceType,
        )
        s = HoneyBunnyTaskSession("result-no-bonus")
        t = s.assign_task("hb", TaskType.EVIDENCE_COLLECT, BoardPhaseTask.MIDGAME)
        s.collect_evidence("hb", EvidenceType.DOCUMENT, "書類")
        s.complete_task(t.task_id, "hb", succeeded=True)
        result = s.compute_task_result()
        # 1 task × 0.15 + 1 evidence × 0.25 = 0.40
        assert abs(result.total_progress - (TASK_BASE_PROGRESS + EVIDENCE_WEIGHT)) < 1e-4
        assert result.amagi_bonus_applied is False

    def test_compute_result_with_amagi_bonus(self):
        from cure_oracle.honey_bunny_task_engine import (
            HoneyBunnyTaskSession, TaskType, BoardPhaseTask,
            TASK_BASE_PROGRESS, AMAGI_TASK_BONUS,
        )
        s = HoneyBunnyTaskSession("result-bonus")
        t = s.assign_task("hb", TaskType.FIELD_RECON, BoardPhaseTask.ENDGAME)
        s.complete_task(t.task_id, "hb", succeeded=True)
        s.apply_amagi_bonus()
        result = s.compute_task_result()
        expected = round(TASK_BASE_PROGRESS + AMAGI_TASK_BONUS, 4)
        assert abs(result.total_progress - expected) < 1e-4
        assert result.amagi_bonus_applied is True

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["tasks_assigned"] == 5
        assert summary["completed_tasks"] == 5
        assert summary["failed_tasks"] == 0
        assert summary["evidence_collected"] == 2
        assert summary["amagi_bonus_applied"] is True
        assert abs(summary["amagi_task_bonus"] - 0.820) < 1e-9
        assert summary["bpm_opening"] == 90
        assert summary["bpm_midgame"] == 115
        assert summary["bpm_endgame"] == 140
        assert summary["grid_size"] == 21

    def test_default_session_total_progress(self):
        s = _session()
        result = s.results[0]
        # 5×0.15 + 2×0.25 + 0.820 = 0.75+0.50+0.820 = 2.070
        assert abs(result.total_progress - 2.070) < 1e-3

    def test_endgame_tasks_bpm_140(self):
        s = _session()
        endgame = [t for t in s.tasks if t.board_phase.value == "ENDGAME"]
        assert len(endgame) == 2
        assert all(t.bpm == 140 for t in endgame)

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "tasks", "evidence", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 40


# ── TestHoneyBunnyTaskEndpoint ────────────────────────────────────────────────

class TestHoneyBunnyTaskEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/honey/bunny/task."""

    def test_honey_bunny_task_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_honey_bunny_task_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/honey/bunny/task")
        assert resp.status_code in (401, 403, 422)

    def test_honey_bunny_task_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["tasks_assigned"] == 5
        assert summary["completed_tasks"] == 5
        assert summary["evidence_collected"] == 2
        assert summary["amagi_bonus_applied"] is True

    def test_five_tasks_all_completed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tasks = resp.json().get("tasks", [])
        assert len(tasks) == 5
        completed = [t for t in tasks if t["status"] == "COMPLETED"]
        assert len(completed) == 5

    def test_bpm_progression(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tasks = resp.json().get("tasks", [])
        bpms = {t["board_phase"]: t["bpm"] for t in tasks}
        assert bpms.get("OPENING") == 90
        assert bpms.get("MIDGAME") == 115
        assert bpms.get("ENDGAME") == 140

    def test_evidence_photo_and_testimony(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        evidence = resp.json().get("evidence", [])
        assert len(evidence) == 2
        types = {e["evidence_type"] for e in evidence}
        assert "PHOTO" in types
        assert "TESTIMONY" in types

    def test_total_progress_with_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/honey/bunny/task",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        # 5×0.15 + 2×0.25 + 0.820 = 2.070
        assert abs(results[0]["total_progress"] - 2.070) < 1e-3
        assert results[0]["amagi_bonus_applied"] is True

    def test_version_endpoint_has_honey_bunny_task(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "honey_bunny_task" in resp.json().get("endpoint_map", {})
