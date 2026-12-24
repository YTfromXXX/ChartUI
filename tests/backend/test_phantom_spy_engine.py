"""tests/backend/test_phantom_spy_engine.py — Phantom Spy / General Engine tests.

cure-{era}-r39 — B地点第四十二画面 (Phase AU) — 24 tests in 2 classes:
  TestPhantomSpyModule     (16) — unit tests for phantom_spy_engine.py
  TestPhantomSpyEndpoint    (8) — FastAPI GET /candy/phantom/spy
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

def _session(session_id: str = "phantom-test-00"):
    from cure_oracle.phantom_spy_engine import default_phantom_spy_session
    return default_phantom_spy_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestPhantomSpyModule ──────────────────────────────────────────────────────

class TestPhantomSpyModule:
    """Unit tests for cure_oracle/phantom_spy_engine.py."""

    def test_current_rev_is_39(self):
        from cure_oracle.phantom_spy_engine import CURRENT_REV
        assert CURRENT_REV == 39

    def test_constants(self):
        from cure_oracle.phantom_spy_engine import (
            PHANTOM_APPROACH_RANGE, GENERAL_COMMAND_RANGE, DISRUPTION_RANGE,
            INTEL_STEAL_SUCCESS_RATE, KIRAL_SUPPORT_BONUS, AMAGI_SEED,
            VERDICT_ASSIST_MULTIPLIER,
        )
        assert PHANTOM_APPROACH_RANGE == 2
        assert GENERAL_COMMAND_RANGE == 4
        assert DISRUPTION_RANGE == 3
        assert abs(INTEL_STEAL_SUCCESS_RATE - 0.75) < 1e-9
        assert abs(KIRAL_SUPPORT_BONUS - 0.410) < 1e-9
        assert AMAGI_SEED == 1968
        assert abs(VERDICT_ASSIST_MULTIPLIER - 1.5) < 1e-9

    def test_phantom_role_values(self):
        from cure_oracle.phantom_spy_engine import PhantomRole
        values = {r.value for r in PhantomRole}
        assert "PHANTOM_SPY" in values
        assert "GENERAL" in values
        assert "DUAL" in values

    def test_phantom_action_values(self):
        from cure_oracle.phantom_spy_engine import PhantomAction
        values = {a.value for a in PhantomAction}
        assert "APPROACH" in values
        assert "ID_STEAL" in values
        assert "INTEL_DISRUPTION" in values
        assert "STRATEGY_COMMAND" in values
        assert "KIRAL_HANDOFF" in values
        assert "VERDICT_ASSIST" in values

    def test_strategy_type_values(self):
        from cure_oracle.phantom_spy_engine import StrategyType
        values = {s.value for s in StrategyType}
        assert "ENCIRCLE" in values
        assert "FLANK" in values
        assert "DECOY" in values
        assert "COORDINATE" in values

    def test_phantom_approach_success(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, PhantomOutcome,
        )
        s = PhantomSpySession("approach-test", PhantomRole.PHANTOM_SPY)
        rec = s.phantom_approach("Player_PhantomSpy", "Player_Activist", succeeded=True)
        assert rec.outcome == PhantomOutcome.SUCCESS
        assert len(s.action_records) == 1

    def test_phantom_approach_evaded(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, PhantomOutcome,
        )
        s = PhantomSpySession("evade-test", PhantomRole.PHANTOM_SPY)
        rec = s.phantom_approach("Player_PhantomSpy", "Player_N", succeeded=False)
        assert rec.outcome == PhantomOutcome.EVADED

    def test_steal_identity(self):
        from cure_oracle.phantom_spy_engine import PhantomSpySession, PhantomRole
        s = PhantomSpySession("steal-test", PhantomRole.PHANTOM_SPY)
        rec = s.steal_identity("Player_PhantomSpy", "Player_Activist", "ID-ACTIVIST-001")
        assert len(s.id_steals) == 1
        assert s.id_steals[0]["identity_card_id"] == "ID-ACTIVIST-001"
        assert rec.target_id == "Player_Activist"

    def test_handoff_to_kiral(self):
        from cure_oracle.phantom_spy_engine import PhantomSpySession, PhantomRole
        s = PhantomSpySession("handoff-test", PhantomRole.DUAL)
        handoff = s.handoff_to_kiral("Player_PhantomSpy", "Player_Kiral", "ID-ACTIVIST-001")
        assert handoff.kiral_id == "Player_Kiral"
        assert handoff.identity_card_id == "ID-ACTIVIST-001"
        assert len(s.id_handoffs) == 1

    def test_intel_disruption(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, DISRUPTION_RANGE,
        )
        s = PhantomSpySession("disrupt-test", PhantomRole.DUAL)
        rec = s.intel_disruption("Player_PhantomSpy", "ZONE_B", affected_count=3)
        assert rec.disruption_range == DISRUPTION_RANGE
        assert rec.affected_players == 3
        assert len(s.disruption_records) == 1

    def test_strategy_command_coordinate(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, StrategyType, KIRAL_SUPPORT_BONUS,
        )
        s = PhantomSpySession("strategy-test", PhantomRole.GENERAL)
        rec = s.strategy_command("Player_General", "Player_Kiral", StrategyType.COORDINATE)
        assert rec.strategy_type == StrategyType.COORDINATE
        assert abs(rec.support_bonus - KIRAL_SUPPORT_BONUS) < 1e-9
        assert len(s.strategy_records) == 1

    def test_verdict_assist(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, VERDICT_ASSIST_MULTIPLIER,
        )
        s = PhantomSpySession("verdict-test", PhantomRole.GENERAL)
        rec = s.verdict_assist("Player_General", "Player_Kiral", "Player_HoneyBunny")
        assert rec.verdict_target_id == "Player_HoneyBunny"
        assert abs(rec.multiplier - VERDICT_ASSIST_MULTIPLIER) < 1e-9
        assert len(s.verdict_assists) == 1

    def test_compute_phantom_result(self):
        from cure_oracle.phantom_spy_engine import (
            PhantomSpySession, PhantomRole, StrategyType, KIRAL_SUPPORT_BONUS,
        )
        s = PhantomSpySession("result-test", PhantomRole.DUAL)
        s.handoff_to_kiral("P_PhantomSpy", "P_Kiral", "ID-001")
        s.strategy_command("P_General", "P_Kiral", StrategyType.ENCIRCLE)
        result = s.compute_phantom_result()
        # support = 1×0.410 + 1×0.1 = 0.510
        expected = round(KIRAL_SUPPORT_BONUS + 0.1, 4)
        assert abs(result.kiral_support_total - expected) < 1e-4
        assert result.id_handoffs == 1
        assert result.verdict_assists == 0

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["approaches"] == 1
        assert summary["id_steals"] == 1
        assert summary["id_handoffs"] == 1
        assert summary["intel_disruptions"] == 1
        assert summary["strategy_commands"] == 1
        assert summary["verdict_assists"] == 1
        assert summary["results_computed"] == 1
        assert summary["phantom_role"] == "DUAL"

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "phantom_role", "tick",
                    "session_summary", "action_records", "disruption_records",
                    "strategy_records", "verdict_assists", "id_handoffs",
                    "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 39
        assert d["phantom_role"] == "DUAL"


# ── TestPhantomSpyEndpoint ────────────────────────────────────────────────────

class TestPhantomSpyEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/phantom/spy."""

    def test_phantom_spy_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_phantom_spy_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/phantom/spy")
        assert resp.status_code in (401, 403, 422)

    def test_phantom_spy_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["approaches"] == 1
        assert summary["id_steals"] == 1
        assert summary["id_handoffs"] == 1
        assert summary["intel_disruptions"] == 1
        assert summary["strategy_commands"] == 1
        assert summary["verdict_assists"] == 1

    def test_approach_success_activist(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("action_records", [])
        approaches = [r for r in records if r["action"] == "APPROACH"]
        assert len(approaches) == 1
        assert approaches[0]["outcome"] == "SUCCESS"
        assert approaches[0]["target_id"] == "Player_Activist"

    def test_id_handoff_to_kiral(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        handoffs = resp.json().get("id_handoffs", [])
        assert len(handoffs) == 1
        assert handoffs[0]["kiral_id"] == "Player_Kiral"
        assert handoffs[0]["identity_card_id"] == "ID-ACTIVIST-001"

    def test_strategy_command_coordinate(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        strategies = resp.json().get("strategy_records", [])
        assert len(strategies) == 1
        assert strategies[0]["strategy_type"] == "COORDINATE"
        assert strategies[0]["kiral_id"] == "Player_Kiral"

    def test_verdict_assist_honeybunny(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/phantom/spy",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assists = resp.json().get("verdict_assists", [])
        assert len(assists) == 1
        assert assists[0]["verdict_target_id"] == "Player_HoneyBunny"
        assert abs(assists[0]["multiplier"] - 1.5) < 1e-4

    def test_version_endpoint_has_phantom_spy(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "phantom_spy" in resp.json().get("endpoint_map", {})
