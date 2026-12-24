"""tests/backend/test_tension_gauge_engine.py — Tension Gauge Engine tests.

cure-{era}-r30 — B地点第三十三画面 (Phase AL) — 24 tests in 2 classes:
  TestTensionGaugeEngineModule     (16) — unit tests for tension_gauge_engine.py
  TestTensionGaugeEngineEndpoint    (8) — FastAPI GET /candy/tension/gauge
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

def _session(session_id: str = "tg-test-00"):
    from cure_oracle.tension_gauge_engine import default_tension_gauge_session
    return default_tension_gauge_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestTensionGaugeEngineModule ──────────────────────────────────────────────

class TestTensionGaugeEngineModule:
    """Unit tests for cure_oracle/tension_gauge_engine.py."""

    def test_current_rev_is_30(self):
        from cure_oracle.tension_gauge_engine import CURRENT_REV
        assert CURRENT_REV == 30

    def test_constants(self):
        from cure_oracle.tension_gauge_engine import (
            GAUGE_MAX, GAUGE_NEUTRAL, PUSH_INCREMENT,
            AMAGI_PUSH_BONUS, DECISIVE_THRESHOLD,
        )
        assert GAUGE_MAX == 100.0
        assert GAUGE_NEUTRAL == 50.0
        assert abs(PUSH_INCREMENT - 5.0) < 1e-9
        assert abs(AMAGI_PUSH_BONUS - 0.820) < 1e-9
        assert DECISIVE_THRESHOLD == 75.0

    def test_faction_values(self):
        from cure_oracle.tension_gauge_engine import Faction
        values = {f.value for f in Faction}
        assert "BABYFACE" in values
        assert "NIGHTSAFARI" in values

    def test_gauge_event_type_values(self):
        from cure_oracle.tension_gauge_engine import GaugeEventType
        values = {e.value for e in GaugeEventType}
        assert "EVIDENCE_FOUND" in values
        assert "CONVERSION" in values
        assert "INTERCEPTION" in values
        assert "TRIAL_GUILTY" in values
        assert "TASK_COMPLETE" in values

    def test_tension_level_values(self):
        from cure_oracle.tension_gauge_engine import TensionLevel
        assert TensionLevel.NEUTRAL.value == "NEUTRAL"
        assert TensionLevel.TILTED.value == "TILTED"
        assert TensionLevel.DECISIVE.value == "DECISIVE"

    def test_babyface_push_increases_gauge(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType,
        )
        s = TensionGaugeSession(session_id="push-test")
        ev = s.apply_event(Faction.BABYFACE, GaugeEventType.TASK_COMPLETE, push_amount=5.0)
        assert abs(s.gauge - 55.0) < 1e-9
        assert ev.faction == Faction.BABYFACE
        assert ev.amagi_bonus_applied is False

    def test_nightsafari_push_decreases_gauge(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType,
        )
        s = TensionGaugeSession(session_id="ns-push-test")
        ev = s.apply_event(Faction.NIGHTSAFARI, GaugeEventType.CONVERSION, push_amount=5.0)
        assert abs(s.gauge - 45.0) < 1e-9
        assert ev.faction == Faction.NIGHTSAFARI

    def test_amagi_bonus_adds_to_push(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType, AMAGI_PUSH_BONUS,
        )
        s = TensionGaugeSession(session_id="amagi-test")
        ev = s.apply_event(Faction.BABYFACE, GaugeEventType.EVIDENCE_FOUND,
                           push_amount=5.0, amagi_bonus=True)
        assert abs(ev.push_amount - (5.0 + AMAGI_PUSH_BONUS)) < 1e-9
        assert ev.amagi_bonus_applied is True
        assert abs(s.gauge - (50.0 + 5.0 + AMAGI_PUSH_BONUS)) < 1e-9

    def test_gauge_clamped_at_max(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType, GAUGE_MAX,
        )
        s = TensionGaugeSession(session_id="clamp-max-test")
        for _ in range(20):
            s.apply_event(Faction.BABYFACE, GaugeEventType.TASK_COMPLETE, push_amount=10.0)
        assert s.gauge <= GAUGE_MAX

    def test_gauge_clamped_at_zero(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType,
        )
        s = TensionGaugeSession(session_id="clamp-zero-test")
        for _ in range(20):
            s.apply_event(Faction.NIGHTSAFARI, GaugeEventType.CONVERSION, push_amount=10.0)
        assert s.gauge >= 0.0

    def test_tension_level_decisive_babyface(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType, TensionLevel,
        )
        s = TensionGaugeSession(session_id="decisive-test")
        for _ in range(6):
            s.apply_event(Faction.BABYFACE, GaugeEventType.EVIDENCE_FOUND, push_amount=5.0)
        assert s.get_tension_level() == TensionLevel.DECISIVE

    def test_tension_level_neutral_at_start(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, TensionLevel,
        )
        s = TensionGaugeSession(session_id="neutral-test")
        assert s.get_tension_level() == TensionLevel.NEUTRAL

    def test_winner_babyface_when_decisive(self):
        from cure_oracle.tension_gauge_engine import (
            TensionGaugeSession, Faction, GaugeEventType,
        )
        s = TensionGaugeSession(session_id="winner-test")
        for _ in range(6):
            s.apply_event(Faction.BABYFACE, GaugeEventType.TASK_COMPLETE, push_amount=5.0)
        assert s.get_winner() == Faction.BABYFACE

    def test_winner_none_when_tilted(self):
        s = _session()
        assert s.get_winner() is None

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_events"] == 6
        assert summary["babyface_events"] == 4
        assert summary["nightsafari_events"] == 2
        assert summary["amagi_events"] == 2
        assert abs(summary["final_gauge"] - 61.640) < 1e-3
        assert summary["tension_level"] == "TILTED"
        assert summary["winner"] is None
        assert abs(summary["amagi_push_bonus"] - 0.820) < 1e-9

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "gauge", "tension_level", "winner",
                    "session_summary", "events", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 30


# ── TestTensionGaugeEngineEndpoint ────────────────────────────────────────────

class TestTensionGaugeEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/tension/gauge."""

    def test_tension_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_tension_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/tension/gauge")
        assert resp.status_code in (401, 403, 422)

    def test_tension_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_events"] == 6
        assert summary["babyface_events"] == 4
        assert summary["nightsafari_events"] == 2
        assert summary["amagi_events"] == 2
        assert summary["tension_level"] == "TILTED"
        assert summary["winner"] is None

    def test_tension_gauge_value(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert abs(data["gauge"] - 61.640) < 1e-3
        assert data["tension_level"] == "TILTED"
        assert data["winner"] is None

    def test_events_contain_both_factions(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        events = resp.json().get("events", [])
        factions = {e["faction"] for e in events}
        assert "BABYFACE" in factions
        assert "NIGHTSAFARI" in factions

    def test_amagi_bonus_events_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        events = resp.json().get("events", [])
        amagi_events = [e for e in events if e["amagi_bonus_applied"]]
        assert len(amagi_events) == 2
        for e in amagi_events:
            assert abs(e["push_amount"] - 5.820) < 1e-3

    def test_event_types_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/tension/gauge",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        events = resp.json().get("events", [])
        types = {e["event_type"] for e in events}
        assert "EVIDENCE_FOUND" in types
        assert "CONVERSION" in types
        assert "TASK_COMPLETE" in types

    def test_version_endpoint_has_tension(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "tension" in resp.json().get("endpoint_map", {})
