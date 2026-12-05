"""tests/backend/test_campaign_pipeline_engine.py — Campaign Pipeline Engine tests.

cure-S1-r50 — B地点第五十三画面 (Phase BF) — 24 tests in 2 classes:
  TestCampaignPipelineModule     (16) — unit tests for campaign_pipeline_engine.py
  TestCampaignPipelineEndpoint    (8) — FastAPI GET /candy/campaign/pipeline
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

def _session(session_id: str = "pipeline-test-00"):
    from cure_oracle.campaign_pipeline_engine import default_campaign_pipeline_session
    return default_campaign_pipeline_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestCampaignPipelineModule ────────────────────────────────────────────────

class TestCampaignPipelineModule:
    """Unit tests for cure_oracle/campaign_pipeline_engine.py."""

    def test_current_rev_is_50(self):
        from cure_oracle.campaign_pipeline_engine import CURRENT_REV
        assert CURRENT_REV == 50

    def test_spec_rev_and_s1(self):
        from cure_oracle.campaign_pipeline_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r50"
        assert S1_MILESTONE == "S1"

    def test_s1_r50_checkpoint_true(self):
        from cure_oracle.campaign_pipeline_engine import S1_R50_CHECKPOINT, S1_COMPLETE_THRESHOLD
        assert S1_R50_CHECKPOINT is True
        assert S1_COMPLETE_THRESHOLD == 50

    def test_constants(self):
        from cure_oracle.campaign_pipeline_engine import (
            AMAGI_PLATFORM_BONUS, AMAGI_SEED,
            CAMPAIGN_BINGO_THRESHOLD, BINGO_REVENUE_MULTIPLIER,
            MAX_ACTIVE_CAMPAIGNS,
        )
        assert abs(AMAGI_PLATFORM_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert CAMPAIGN_BINGO_THRESHOLD == 5
        assert abs(BINGO_REVENUE_MULTIPLIER - 1.820) < 1e-9
        assert MAX_ACTIVE_CAMPAIGNS == 10

    def test_channel_primary_metric_map(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignChannel, CampaignMetricType, _CHANNEL_PRIMARY_METRIC,
        )
        assert _CHANNEL_PRIMARY_METRIC[CampaignChannel.APPLE_MUSIC] == CampaignMetricType.STREAM
        assert _CHANNEL_PRIMARY_METRIC[CampaignChannel.TRIP_COM] == CampaignMetricType.BOOKING
        assert _CHANNEL_PRIMARY_METRIC[CampaignChannel.IBM_QUANTUM] == CampaignMetricType.CONVERSION
        assert _CHANNEL_PRIMARY_METRIC[CampaignChannel.WATSON_ROOM] == CampaignMetricType.IMPRESSION
        assert _CHANNEL_PRIMARY_METRIC[CampaignChannel.MULTI_PLATFORM] == CampaignMetricType.CLICK

    def test_add_campaign_run_bingo_above_threshold(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignPipelineSession, CampaignChannel, PipelineStage,
            CAMPAIGN_BINGO_THRESHOLD,
        )
        s = CampaignPipelineSession("bingo-test")
        run = s.add_campaign_run(
            channel=CampaignChannel.APPLE_MUSIC,
            agenda_ref="MUSIC_BANNER",
            title="Test",
            stage=PipelineStage.MONITORING,
            impressions=10_000,
            clicks=500,
            conversions=100,
            revenue_jpy=50_000,
            primary_count=CAMPAIGN_BINGO_THRESHOLD,  # exactly at threshold
        )
        assert run.bingo_count == 1

    def test_add_campaign_run_no_bingo_below_threshold(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignPipelineSession, CampaignChannel, PipelineStage,
            CAMPAIGN_BINGO_THRESHOLD,
        )
        s = CampaignPipelineSession("no-bingo-test")
        run = s.add_campaign_run(
            channel=CampaignChannel.TRIP_COM,
            agenda_ref="AFFILIATE_LINK",
            title="Test",
            stage=PipelineStage.ACTIVE,
            impressions=5_000,
            clicks=250,
            conversions=50,
            revenue_jpy=20_000,
            primary_count=CAMPAIGN_BINGO_THRESHOLD - 1,  # just below
        )
        assert run.bingo_count == 0

    def test_add_campaign_run_max_limit(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignPipelineSession, CampaignChannel, PipelineStage, MAX_ACTIVE_CAMPAIGNS,
        )
        s = CampaignPipelineSession("max-test")
        for i in range(MAX_ACTIVE_CAMPAIGNS):
            s.add_campaign_run(
                channel=CampaignChannel.MULTI_PLATFORM,
                agenda_ref="TEST",
                title=f"Run{i}",
                stage=PipelineStage.DRAFT,
                impressions=100, clicks=10, conversions=1,
                revenue_jpy=1000, primary_count=0,
            )
        with pytest.raises(ValueError):
            s.add_campaign_run(
                channel=CampaignChannel.MULTI_PLATFORM,
                agenda_ref="TEST",
                title="Overflow",
                stage=PipelineStage.DRAFT,
                impressions=100, clicks=10, conversions=1,
                revenue_jpy=1000, primary_count=0,
            )

    def test_add_center_event(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignPipelineSession, CampaignChannel, CenterEventType,
        )
        s = CampaignPipelineSession("event-test")
        ev = s.add_center_event(
            CenterEventType.BINGO_ACHIEVED, CampaignChannel.APPLE_MUSIC,
            "Test BINGO", trigger_value=8.0,
        )
        assert ev.event_type == CenterEventType.BINGO_ACHIEVED
        assert ev.trigger_value == 8.0
        assert len(s.events) == 1

    def test_generate_dashboard_aggregates(self):
        from cure_oracle.campaign_pipeline_engine import (
            CampaignPipelineSession, CampaignChannel, PipelineStage,
        )
        s = CampaignPipelineSession("dash-test")
        s.add_campaign_run(
            CampaignChannel.APPLE_MUSIC, "MB", "A", PipelineStage.MONITORING,
            100, 10, 2, 5000, 6,
        )
        s.add_campaign_run(
            CampaignChannel.TRIP_COM, "AL", "B", PipelineStage.ACTIVE,
            200, 20, 4, 3000, 2,
        )
        db = s.generate_dashboard("2026-11")
        assert db.total_impressions == 300
        assert db.total_clicks == 30
        assert db.total_revenue_jpy == 8000
        assert db.top_channel == "APPLE_MUSIC"  # higher revenue
        assert db.bingo_count == 1  # only Apple Music ≥ threshold(5)

    def test_default_session_two_runs(self):
        s = _session()
        assert len(s.runs) == 2
        channels = {r.channel.value for r in s.runs}
        assert "APPLE_MUSIC" in channels
        assert "TRIP_COM" in channels

    def test_default_session_apple_music_bingo(self):
        s = _session()
        apple = next(r for r in s.runs if r.channel.value == "APPLE_MUSIC")
        assert apple.bingo_count == 1
        assert apple.metrics.primary_count == 8
        assert apple.metrics.primary_count >= 5  # BINGO_THRESHOLD
        assert apple.stage.value == "MONITORING"

    def test_default_session_trip_com_no_bingo(self):
        s = _session()
        trip = next(r for r in s.runs if r.channel.value == "TRIP_COM")
        assert trip.bingo_count == 0
        assert trip.metrics.primary_count == 3
        assert trip.metrics.primary_count < 5   # below BINGO_THRESHOLD
        assert trip.stage.value == "ACTIVE"

    def test_default_session_total_revenue(self):
        s = _session()
        db = s.dashboard
        assert db is not None
        assert db.total_revenue_jpy == 118_500 + 89_200  # = 207_700
        assert db.top_channel == "APPLE_MUSIC"

    def test_default_session_three_center_events(self):
        s = _session()
        assert len(s.events) == 3
        event_types = [e.event_type.value for e in s.events]
        assert event_types.count("CAMPAIGN_STARTED") == 2
        assert "BINGO_ACHIEVED" in event_types
        bingo_ev = next(e for e in s.events if e.event_type.value == "BINGO_ACHIEVED")
        assert bingo_ev.channel.value == "APPLE_MUSIC"
        assert bingo_ev.trigger_value == 8.0

    def test_default_session_result_and_to_dict(self):
        s = _session()
        result = s.results[0]
        assert result.spec_rev == "cure-S1-r50"
        assert result.s1_milestone == "S1"
        assert result.s1_r50_checkpoint is True
        assert result.total_runs == 2
        assert result.active_runs == 1
        assert result.monitoring_runs == 1
        assert result.completed_runs == 0
        assert result.total_revenue_jpy == 207_700
        assert result.bingo_total == 1
        assert result.bingo_revenue_bonus == round(207_700 * (1.820 - 1.0))
        assert result.top_channel == "APPLE_MUSIC"
        assert result.center_events == 3
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "s1_r50_checkpoint",
                    "session_id", "tick", "session_summary", "campaign_runs",
                    "dashboard", "center_events", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 50
        assert d["s1_milestone"] == "S1"
        assert d["s1_r50_checkpoint"] is True


# ── TestCampaignPipelineEndpoint ──────────────────────────────────────────────

class TestCampaignPipelineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/campaign/pipeline."""

    def test_campaign_pipeline_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_campaign_pipeline_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/campaign/pipeline")
        assert resp.status_code in (401, 403, 422)

    def test_s1_rev50_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 50
        assert data.get("spec_rev") == "cure-S1-r50"
        assert data.get("s1_r50_checkpoint") is True

    def test_two_campaign_runs_apple_music_and_trip_com(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        runs = resp.json().get("campaign_runs", [])
        assert len(runs) == 2
        channels = {r["channel"] for r in runs}
        assert "APPLE_MUSIC" in channels
        assert "TRIP_COM" in channels

    def test_apple_music_bingo_trip_com_no_bingo(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        runs = resp.json().get("campaign_runs", [])
        apple = next(r for r in runs if r["channel"] == "APPLE_MUSIC")
        trip  = next(r for r in runs if r["channel"] == "TRIP_COM")
        assert apple["bingo_count"] == 1
        assert apple["metrics"]["primary_metric"] == "STREAM"
        assert trip["bingo_count"] == 0
        assert trip["metrics"]["primary_metric"] == "BOOKING"

    def test_dashboard_top_channel_and_revenue(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        db = resp.json().get("dashboard", {})
        assert db["top_channel"] == "APPLE_MUSIC"
        assert db["total_revenue_jpy"] == 207_700
        assert db["bingo_count"] == 1
        assert abs(db["amagi_bonus_applied"] - 0.820) < 1e-3

    def test_three_center_events_bingo_achieved(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/campaign/pipeline",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        events = resp.json().get("center_events", [])
        assert len(events) == 3
        bingo_events = [e for e in events if e["event_type"] == "BINGO_ACHIEVED"]
        assert len(bingo_events) == 1
        assert bingo_events[0]["channel"] == "APPLE_MUSIC"
        assert bingo_events[0]["trigger_value"] == 8.0

    def test_version_endpoint_has_campaign_pipeline(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "campaign_pipeline" in resp.json().get("endpoint_map", {})
