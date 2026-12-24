"""tests/backend/test_feedback_system_engine.py — Feedback System Engine tests.

cure-{era}-r46 — B地点第四十九画面 (Phase BB) — 24 tests in 2 classes:
  TestFeedbackSystemModule     (16) — unit tests for feedback_system_engine.py
  TestFeedbackSystemEndpoint    (8) — FastAPI GET /candy/feedback/system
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

def _session(session_id: str = "feedback-test-00"):
    from cure_oracle.feedback_system_engine import default_feedback_system_session
    return default_feedback_system_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestFeedbackSystemModule ──────────────────────────────────────────────────

class TestFeedbackSystemModule:
    """Unit tests for cure_oracle/feedback_system_engine.py."""

    def test_current_rev_is_46(self):
        from cure_oracle.feedback_system_engine import CURRENT_REV
        assert CURRENT_REV == 46

    def test_constants(self):
        from cure_oracle.feedback_system_engine import (
            FEEDBACK_ROUNDS, GEMINI_API_VERSION, GLOBAL_CPU_CAPACITY,
            AMAGI_FEEDBACK_BONUS, AMAGI_SEED, BANNER_DELIVERY_COUNT, GEMINI_EXT_COUNT,
        )
        assert FEEDBACK_ROUNDS == 3
        assert GEMINI_API_VERSION == "1.5"
        assert GLOBAL_CPU_CAPACITY == 46
        assert abs(AMAGI_FEEDBACK_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert BANNER_DELIVERY_COUNT == 3
        assert GEMINI_EXT_COUNT == 3

    def test_feedback_source_values(self):
        from cure_oracle.feedback_system_engine import FeedbackSource
        values = {s.value for s in FeedbackSource}
        assert {"GEMINI_API", "SS_SYSTEM", "BANNER_DELIVERY", "GLOBAL_COUNCIL"} == values

    def test_feedback_phase_sequence(self):
        from cure_oracle.feedback_system_engine import FeedbackPhase, _FEEDBACK_PHASE_SEQUENCE
        assert _FEEDBACK_PHASE_SEQUENCE[0] == FeedbackPhase.COLLECTION
        assert _FEEDBACK_PHASE_SEQUENCE[1] == FeedbackPhase.ANALYSIS
        assert _FEEDBACK_PHASE_SEQUENCE[2] == FeedbackPhase.DISTRIBUTION

    def test_banner_delivery_status_values(self):
        from cure_oracle.feedback_system_engine import BannerDeliveryStatus
        values = {s.value for s in BannerDeliveryStatus}
        assert "PENDING" in values
        assert "DELIVERED" in values
        assert "FEEDBACK_RECEIVED" in values
        assert "ARCHIVED" in values

    def test_gemini_ext_task_values(self):
        from cure_oracle.feedback_system_engine import GeminiExtTask
        values = {t.value for t in GeminiExtTask}
        assert {"BANNER_OPTIMIZE", "ROUTE_PREDICT", "COUNCIL_SUMMARY"} == values

    def test_add_feedback_valid(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, FeedbackSource, FeedbackPhase,
        )
        s = FeedbackSystemSession("fb-test")
        rec = s.add_feedback(FeedbackSource.GEMINI_API, FeedbackPhase.COLLECTION,
                             "test content", score=0.75)
        assert rec.source == FeedbackSource.GEMINI_API
        assert rec.phase == FeedbackPhase.COLLECTION
        assert rec.score == 0.75
        assert len(s.feedback_records) == 1

    def test_add_feedback_invalid_score_raises(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, FeedbackSource, FeedbackPhase,
        )
        s = FeedbackSystemSession("fb-oob")
        with pytest.raises(ValueError):
            s.add_feedback(FeedbackSource.SS_SYSTEM, FeedbackPhase.ANALYSIS,
                           "bad", score=1.5)

    def test_deliver_banner_feedback_received(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, BannerDeliveryStatus,
        )
        s = FeedbackSystemSession("banner-test")
        rec = s.deliver_banner("BNR-00", url_count=3, feedback_score=0.9)
        assert rec.status == BannerDeliveryStatus.FEEDBACK_RECEIVED
        assert rec.feedback_score == 0.9
        assert rec.url_count == 3

    def test_deliver_banner_no_feedback(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, BannerDeliveryStatus,
        )
        s = FeedbackSystemSession("banner-nofb")
        rec = s.deliver_banner("BNR-01", url_count=2, feedback_score=None)
        assert rec.status == BannerDeliveryStatus.DELIVERED
        assert rec.feedback_score is None

    def test_add_gemini_ext(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, GeminiExtTask, GEMINI_API_VERSION,
        )
        s = FeedbackSystemSession("gemini-test")
        rec = s.add_gemini_ext(GeminiExtTask.BANNER_OPTIMIZE, "INPUT", "RESULT")
        assert rec.task == GeminiExtTask.BANNER_OPTIMIZE
        assert rec.api_version == GEMINI_API_VERSION
        assert rec.result == "RESULT"

    def test_compute_cpu_load_level(self):
        from cure_oracle.feedback_system_engine import (
            FeedbackSystemSession, FeedbackSource, FeedbackPhase,
            GeminiExtTask, CpuLoadLevel,
        )
        s = FeedbackSystemSession("cpu-test")
        # 6+3+3=12 / 46 ≈ 0.261 → LOW
        for i in range(6):
            s.add_feedback(FeedbackSource.GEMINI_API, FeedbackPhase.COLLECTION,
                           f"fb{i}", score=0.8)
        for i in range(3):
            s.deliver_banner(f"BNR-{i:02d}", feedback_score=0.8)
        for i in range(3):
            s.add_gemini_ext(GeminiExtTask.BANNER_OPTIMIZE, f"in{i}", f"out{i}")
        result = s.compute_feedback_result()
        assert result.cpu_load_level == CpuLoadLevel.LOW
        assert result.cpu_utilization <= 0.333

    def test_default_session_six_feedback_records(self):
        s = _session()
        assert len(s.feedback_records) == 6
        sources = {r.source.value for r in s.feedback_records}
        assert "GEMINI_API" in sources
        assert "SS_SYSTEM" in sources
        assert "GLOBAL_COUNCIL" in sources
        assert "BANNER_DELIVERY" in sources

    def test_default_session_banners_and_gemini(self):
        s = _session()
        assert len(s.banner_deliveries) == 3
        assert len(s.gemini_exts) == 3
        gemini_tasks = {g.task.value for g in s.gemini_exts}
        assert gemini_tasks == {"BANNER_OPTIMIZE", "ROUTE_PREDICT", "COUNCIL_SUMMARY"}

    def test_default_session_summary_and_to_dict(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_feedback"] == 6
        assert summary["delivered_banners"] == 3
        assert summary["gemini_exts"] == 3
        assert summary["global_cpu_capacity"] == 46
        assert abs(summary["amagi_feedback_bonus"] - 0.820) < 1e-9
        assert summary["amagi_seed"] == 1968

        result = s.results[0]
        assert result.cpu_load_level.value == "LOW"
        assert result.feedback_received_banners == 2  # BNR-00 and BNR-01

        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "feedback_records", "banner_deliveries",
                    "gemini_exts", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 46


# ── TestFeedbackSystemEndpoint ────────────────────────────────────────────────

class TestFeedbackSystemEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/feedback/system."""

    def test_feedback_system_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_feedback_system_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/feedback/system")
        assert resp.status_code in (401, 403, 422)

    def test_feedback_system_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_feedback"] == 6
        assert summary["delivered_banners"] == 3
        assert summary["gemini_exts"] == 3
        assert summary["global_cpu_capacity"] == 46
        assert abs(summary["amagi_feedback_bonus"] - 0.820) < 1e-9

    def test_six_feedback_records_all_sources(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("feedback_records", [])
        assert len(records) == 6
        sources = {r["source"] for r in records}
        assert {"GEMINI_API", "SS_SYSTEM", "GLOBAL_COUNCIL", "BANNER_DELIVERY"} == sources

    def test_gemini_ext_three_tasks(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        exts = resp.json().get("gemini_exts", [])
        assert len(exts) == 3
        tasks = {e["task"] for e in exts}
        assert tasks == {"BANNER_OPTIMIZE", "ROUTE_PREDICT", "COUNCIL_SUMMARY"}
        for ext in exts:
            assert ext["api_version"] == "1.5"

    def test_banner_deliveries_status(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        deliveries = resp.json().get("banner_deliveries", [])
        assert len(deliveries) == 3
        fb_received = [d for d in deliveries if d["status"] == "FEEDBACK_RECEIVED"]
        delivered = [d for d in deliveries if d["status"] == "DELIVERED"]
        assert len(fb_received) == 2
        assert len(delivered) == 1

    def test_result_cpu_load_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/feedback/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        r = results[0]
        assert r["cpu_load_level"] == "LOW"
        assert r["total_feedback"] == 6
        assert r["gemini_exts"] == 3
        assert abs(r["amagi_bonus"] - 0.820) < 1e-3

    def test_version_endpoint_has_feedback_system(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "feedback_system" in resp.json().get("endpoint_map", {})
