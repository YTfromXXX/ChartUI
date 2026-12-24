"""tests/backend/test_third_party_engine.py — Third Party Intrusion Engine tests.

cure-{era}-r24 — B地点第二十七画面 (Phase AF) — 24 tests in 2 classes:
  TestThirdPartyEngineModule     (16) — unit tests for third_party_engine.py
  TestThirdPartyEngineEndpoint    (8) — FastAPI GET /candy/third/party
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

def _session(session_id: str = "tp-test-00"):
    from cure_oracle.third_party_engine import default_third_party_session
    return default_third_party_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestThirdPartyEngineModule ────────────────────────────────────────────────

class TestThirdPartyEngineModule:
    """Unit tests for cure_oracle/third_party_engine.py."""

    def test_current_rev_is_24(self):
        from cure_oracle.third_party_engine import CURRENT_REV
        assert CURRENT_REV == 24

    def test_gun_range_max_is_5(self):
        from cure_oracle.third_party_engine import GUN_RANGE_MAX
        assert GUN_RANGE_MAX == 5

    def test_third_party_size_is_2(self):
        from cure_oracle.third_party_engine import THIRD_PARTY_SIZE
        assert THIRD_PARTY_SIZE == 2

    def test_knot_intrusion_ticks_is_3(self):
        from cure_oracle.third_party_engine import KNOT_INTRUSION_TICKS
        assert KNOT_INTRUSION_TICKS == 3

    def test_mello_love_contract_values(self):
        from cure_oracle.third_party_engine import MelloLoveContract
        assert MelloLoveContract.MELLO.value == "MELLO"
        assert MelloLoveContract.LOVE.value == "LOVE"

    def test_assault_result_values(self):
        from cure_oracle.third_party_engine import AssaultResult
        values = {r.value for r in AssaultResult}
        assert values == {"HIT", "MISS", "INTERCEPTED"}

    def test_third_party_phase_values(self):
        from cure_oracle.third_party_engine import ThirdPartyPhase
        values = {p.value for p in ThirdPartyPhase}
        assert "DORMANT" in values
        assert "STALKING" in values
        assert "INTRUSION" in values
        assert "VICTORY" in values

    def test_victory_condition_values(self):
        from cure_oracle.third_party_engine import VictoryCondition
        values = {v.value for v in VictoryCondition}
        assert "BOTH_FACTIONS_WEAKENED" in values
        assert "MEETING_CHAOS" in values

    def test_gun_assault_range_exceeds_max_raises(self):
        from cure_oracle.third_party_engine import ThirdPartySession, MelloLoveContract
        s = ThirdPartySession(session_id="range-test")
        s.initialize_contract(MelloLoveContract.MELLO)
        s.activate()
        from cure_oracle.third_party_engine import AssaultResult
        with pytest.raises(ValueError):
            s.fire_assault(
                attacker_id="Player_Mello",
                target_id="P_T",
                target_role="KIRAL",
                target_team="NIGHT_SAFARI",
                range_used=6,         # exceeds GUN_RANGE_MAX=5
                result=AssaultResult.HIT,
            )

    def test_initialize_contract_creates_two_members(self):
        from cure_oracle.third_party_engine import ThirdPartySession, MelloLoveContract
        s = ThirdPartySession(session_id="init-test")
        s.initialize_contract(MelloLoveContract.MELLO)
        assert len(s.members) == 2
        roles = {m.role for m in s.members}
        assert "MELLO" in roles
        assert "LOVE" in roles

    def test_activate_sets_stalking_phase(self):
        from cure_oracle.third_party_engine import (
            ThirdPartySession, MelloLoveContract, ThirdPartyPhase,
        )
        s = ThirdPartySession(session_id="act-test")
        s.initialize_contract(MelloLoveContract.MELLO)
        s.activate()
        assert s.phase == ThirdPartyPhase.STALKING

    def test_knot_activates_after_intrusion_ticks(self):
        from cure_oracle.third_party_engine import (
            ThirdPartySession, MelloLoveContract, ThirdPartyPhase,
            KNOT_INTRUSION_TICKS,
        )
        s = ThirdPartySession(session_id="knot-test")
        s.initialize_contract(MelloLoveContract.LOVE)
        s.activate()
        s.establish_knot(col=5, row=5)
        assert s.knots[0].is_active is False
        s.advance_ticks(KNOT_INTRUSION_TICKS)
        assert s.knots[0].is_active is True
        assert s.phase == ThirdPartyPhase.INTRUSION

    def test_check_victory_both_factions_weakened(self):
        s = _session()
        # default session has HITs on NIGHT_SAFARI and BABYFACE
        from cure_oracle.third_party_engine import VictoryCondition
        assert s.victory_condition == VictoryCondition.BOTH_FACTIONS_WEAKENED

    def test_check_victory_meeting_chaos(self):
        from cure_oracle.third_party_engine import (
            ThirdPartySession, MelloLoveContract, MeetingRedirectOutcome, VictoryCondition,
        )
        s = ThirdPartySession(session_id="chaos-test")
        s.initialize_contract(MelloLoveContract.LOVE)
        s.activate()
        for i in range(3):
            s.redirect_meeting(
                disruptor_id="Player_Love",
                meeting_id=f"m-{i}",
                outcome=MeetingRedirectOutcome.REDIRECTED,
            )
        vc = s.check_victory()
        assert vc == VictoryCondition.MEETING_CHAOS

    def test_default_session_intrusion_phase(self):
        from cure_oracle.third_party_engine import ThirdPartyPhase
        s = _session()
        # BOTH_FACTIONS_WEAKENED → VICTORY
        assert s.phase == ThirdPartyPhase.VICTORY

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "members", "assaults",
                    "redirects", "knots", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 24

    def test_assault_is_effective_hit(self):
        from cure_oracle.third_party_engine import GunAssaultRecord, AssaultResult
        rec = GunAssaultRecord(
            assault_id="a1", attacker_id="P_M", attacker_role="MELLO",
            target_id="P_K", target_role="KIRAL", target_team="NIGHT_SAFARI",
            range_used=3, result=AssaultResult.HIT, tick=1,
        )
        assert rec.is_effective() is True

    def test_assault_not_effective_intercepted(self):
        from cure_oracle.third_party_engine import GunAssaultRecord, AssaultResult
        rec = GunAssaultRecord(
            assault_id="a2", attacker_id="P_L", attacker_role="LOVE",
            target_id="P_C", target_role="L", target_team="BABYFACE",
            range_used=2, result=AssaultResult.INTERCEPTED, tick=2,
        )
        assert rec.is_effective() is False


# ── TestThirdPartyEngineEndpoint ──────────────────────────────────────────────

class TestThirdPartyEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/third/party."""

    def test_third_party_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_third_party_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/third/party")
        assert resp.status_code in (401, 403, 422)

    def test_third_party_summary_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary.get("contract") == "MELLO"
        assert summary.get("assault_count") == 3
        assert summary.get("assault_hits") == 2
        assert summary.get("active_knots") == 1
        assert summary.get("famidance_style") == "breakdance"

    def test_third_party_members(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        members = resp.json().get("members", [])
        assert len(members) == 2
        roles = {m["role"] for m in members}
        assert roles == {"MELLO", "LOVE"}

    def test_third_party_assaults(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assaults = resp.json().get("assaults", [])
        assert len(assaults) == 3
        results = [a["result"] for a in assaults]
        assert "HIT" in results
        assert "INTERCEPTED" in results

    def test_third_party_knots(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        knots = resp.json().get("knots", [])
        assert len(knots) == 1
        assert knots[0]["col"] == 10
        assert knots[0]["row"] == 10
        assert knots[0]["is_active"] is True

    def test_third_party_victory_condition(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/third/party",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json()["session_summary"]
        assert summary["victory_condition"] == "BOTH_FACTIONS_WEAKENED"

    def test_version_endpoint_has_third_party(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "third_party" in resp.json().get("endpoint_map", {})
