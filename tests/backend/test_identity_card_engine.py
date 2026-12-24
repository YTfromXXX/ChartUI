"""tests/backend/test_identity_card_engine.py — Identity Card Engine tests.

cure-{era}-r27 — B地点第三十画面 (Phase AI) — 24 tests in 2 classes:
  TestIdentityCardEngineModule     (16) — unit tests for identity_card_engine.py
  TestIdentityCardEngineEndpoint    (8) — FastAPI GET /candy/identity/cards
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

def _session(session_id: str = "id-card-test-00"):
    from cure_oracle.identity_card_engine import default_identity_card_session
    return default_identity_card_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestIdentityCardEngineModule ──────────────────────────────────────────────

class TestIdentityCardEngineModule:
    """Unit tests for cure_oracle/identity_card_engine.py."""

    def test_current_rev_is_27(self):
        from cure_oracle.identity_card_engine import CURRENT_REV
        assert CURRENT_REV == 27

    def test_constants(self):
        from cure_oracle.identity_card_engine import (
            NOTE_MAX_TRANSFERS, SPK_SURVEILLANCE_RANGE,
            DOLLAR_DISRUPTION_AMOUNT, SUPER_METAL_USES,
        )
        assert NOTE_MAX_TRANSFERS == 1
        assert SPK_SURVEILLANCE_RANGE == 3
        assert DOLLAR_DISRUPTION_AMOUNT == 100
        assert SUPER_METAL_USES == 1

    def test_card_type_values(self):
        from cure_oracle.identity_card_engine import CardType
        values = {c.value for c in CardType}
        assert "IDENTITY" in values
        assert "NOTE" in values
        assert "TRANSCEIVER" in values
        assert "COMMAND" in values

    def test_special_ability_values(self):
        from cure_oracle.identity_card_engine import SpecialAbility
        values = {a.value for a in SpecialAbility}
        assert "SPK_SURVEILLANCE" in values
        assert "DOLLAR_DISRUPTION" in values
        assert "EMERGENCY_MEETING" in values
        assert "STEAL_IDENTITY" in values
        assert "TRIAL" in values
        assert "CONVERT" in values

    def test_action_result_values(self):
        from cure_oracle.identity_card_engine import ActionResult
        values = {r.value for r in ActionResult}
        assert "SUCCESS" in values
        assert "FAILED" in values
        assert "BLOCKED" in values
        assert "INTERCEPTED" in values

    def test_trial_verdict_values(self):
        from cure_oracle.identity_card_engine import TrialVerdict
        values = {v.value for v in TrialVerdict}
        assert "GUILTY" in values
        assert "NOT_GUILTY" in values
        assert "DEFERRED" in values

    def test_issue_card(self):
        from cure_oracle.identity_card_engine import IdentityCardSession
        s = IdentityCardSession(session_id="issue-test")
        c = s.issue_card("Player_A", "CAMERAMAN_JR", "BABYFACE")
        assert c.holder_id == "Player_A"
        assert c.holder_role == "CAMERAMAN_JR"
        assert c.team == "BABYFACE"
        assert c.is_stolen is False

    def test_steal_card_success(self):
        from cure_oracle.identity_card_engine import IdentityCardSession, ActionResult
        s = IdentityCardSession(session_id="steal-test")
        s.issue_card("Player_Target", "HONEY_BUNNY", "BABYFACE")
        result = s.steal_card("Player_Ninja", "SUPER_NINJA", "Player_Target")
        assert result == ActionResult.SUCCESS
        stolen = [c for c in s.cards if c.is_stolen]
        assert len(stolen) == 1
        assert stolen[0].stolen_by == "Player_Ninja"

    def test_steal_card_no_target_fails(self):
        from cure_oracle.identity_card_engine import IdentityCardSession, ActionResult
        s = IdentityCardSession(session_id="steal-fail-test")
        result = s.steal_card("Player_Ninja", "SUPER_NINJA", "Player_Nobody")
        assert result == ActionResult.FAILED

    def test_transfer_note_raises_on_second_call(self):
        from cure_oracle.identity_card_engine import IdentityCardSession
        s = IdentityCardSession(session_id="note-test")
        s.transfer_note("Player_Kiral", "KIRAL", "Player_KiralClone", "KIRAL_CLONE")
        with pytest.raises(ValueError, match="NOTE_MAX_TRANSFERS"):
            s.transfer_note("Player_Kiral", "KIRAL", "Player_KiralClone", "KIRAL_CLONE")

    def test_emergency_meeting_raises_on_second_call(self):
        from cure_oracle.identity_card_engine import IdentityCardSession
        s = IdentityCardSession(session_id="emg-test")
        s.emergency_meeting(caller_id="Player_SuperMetal")
        with pytest.raises(ValueError, match="SUPER_METAL_USES"):
            s.emergency_meeting(caller_id="Player_SuperMetal")

    def test_spk_surveillance_success_within_range(self):
        from cure_oracle.identity_card_engine import IdentityCardSession, ActionResult
        s = IdentityCardSession(session_id="spk-test")
        rec = s.spk_surveillance("Player_N", "Player_Kiral", "KIRAL", range_used=3, found_identity=True)
        assert rec.result == ActionResult.SUCCESS
        assert rec.found_identity is True

    def test_spk_surveillance_failed_out_of_range(self):
        from cure_oracle.identity_card_engine import IdentityCardSession, ActionResult
        s = IdentityCardSession(session_id="spk-fail-test")
        rec = s.spk_surveillance("Player_N", "Player_Kiral", "KIRAL", range_used=4, found_identity=False)
        assert rec.result == ActionResult.FAILED

    def test_trial_identity_card_used_when_stolen(self):
        from cure_oracle.identity_card_engine import (
            IdentityCardSession, TrialVerdict,
        )
        s = IdentityCardSession(session_id="trial-test")
        s.issue_card("Player_Target", "CAMERAMAN_JR", "BABYFACE")
        # Ninja steals card and gives info to Kiral
        c = next(c for c in s.cards if c.holder_id == "Player_Target")
        c.is_stolen = True
        c.stolen_by = "Player_Kiral"
        rec = s.trial_by_kiral("Player_Kiral", "Player_Target", "CAMERAMAN_JR", TrialVerdict.GUILTY)
        assert rec.identity_card_used is True
        assert rec.verdict == TrialVerdict.GUILTY

    def test_convert_player_new_allegiance(self):
        from cure_oracle.identity_card_engine import IdentityCardSession, ActionResult
        s = IdentityCardSession(session_id="conv-test")
        rec = s.convert_player("Player_KiralClone", "Player_Activist", "ACTIVIST", ActionResult.SUCCESS)
        assert rec.new_allegiance == "KIRA_BELIEVER"
        assert rec.result == ActionResult.SUCCESS

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        # 7 initial + 1 SuperMetal added before emergency meeting = 8 total
        assert summary["total_cards"] == 8
        assert summary["stolen_cards"] == 1
        assert summary["note_transfers"] == 1
        assert summary["trials"] == 1
        assert summary["guilty_verdicts"] == 1
        assert summary["conversions"] == 1
        assert summary["successful_converts"] == 1
        assert summary["surveillance_records"] == 1
        assert summary["dollar_disruptions"] == 1
        assert summary["emergency_meetings"] == 1
        assert summary["super_metal_used"] is True

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "cards", "note_transfers",
                    "surveillance_records", "disruptions",
                    "emergency_meetings", "trial_records",
                    "convert_records", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 27


# ── TestIdentityCardEngineEndpoint ────────────────────────────────────────────

class TestIdentityCardEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/identity/cards."""

    def test_identity_cards_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_identity_cards_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/identity/cards")
        assert resp.status_code in (401, 403, 422)

    def test_identity_cards_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_cards"] == 8
        assert summary["stolen_cards"] == 1
        assert summary["note_transfers"] == 1
        assert summary["note_max_transfers"] == 1
        assert summary["trials"] == 1
        assert summary["guilty_verdicts"] == 1
        assert summary["emergency_meetings"] == 1

    def test_identity_cards_trial_records(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        trials = resp.json().get("trial_records", [])
        assert len(trials) == 1
        assert trials[0]["verdict"] == "GUILTY"

    def test_identity_cards_note_transfers(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        notes = resp.json().get("note_transfers", [])
        assert len(notes) == 1
        assert notes[0]["is_kira_contract"] is True
        assert notes[0]["from_role"] == "KIRAL"

    def test_identity_cards_surveillance(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        recs = resp.json().get("surveillance_records", [])
        assert len(recs) == 1
        assert recs[0]["result"] == "SUCCESS"
        assert recs[0]["found_identity"] is True
        assert recs[0]["range_used"] <= 3

    def test_identity_cards_emergency_meeting(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/identity/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        meetings = resp.json().get("emergency_meetings", [])
        assert len(meetings) == 1
        assert meetings[0]["action_phase_stopped"] is True

    def test_version_endpoint_has_identity_cards(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "identity_cards" in resp.json().get("endpoint_map", {})
