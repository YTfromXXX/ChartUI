"""tests/backend/test_meeting_vote_engine.py — Meeting Vote Engine tests.

cure-{era}-r34 — B地点第三十七画面 (Phase AP) — 24 tests in 2 classes:
  TestMeetingVoteModule     (16) — unit tests for meeting_vote_engine.py
  TestMeetingVoteEndpoint    (8) — FastAPI GET /candy/meeting/vote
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

def _session(session_id: str = "meeting-test-00"):
    from cure_oracle.meeting_vote_engine import default_meeting_vote_session
    return default_meeting_vote_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestMeetingVoteModule ─────────────────────────────────────────────────────

class TestMeetingVoteModule:
    """Unit tests for cure_oracle/meeting_vote_engine.py."""

    def test_current_rev_is_34(self):
        from cure_oracle.meeting_vote_engine import CURRENT_REV
        assert CURRENT_REV == 34

    def test_constants(self):
        from cure_oracle.meeting_vote_engine import (
            MEETING_QUORUM, MAX_MEETING_ROUNDS,
            MELLO_GUN_DAMAGE, LOVE_PERSUASION_RANGE,
        )
        assert abs(MEETING_QUORUM - 0.5) < 1e-9
        assert MAX_MEETING_ROUNDS == 3
        assert MELLO_GUN_DAMAGE == 1
        assert LOVE_PERSUASION_RANGE == 2

    def test_meeting_type_values(self):
        from cure_oracle.meeting_vote_engine import MeetingType
        values = {m.value for m in MeetingType}
        assert "EMERGENCY" in values
        assert "REGULAR" in values
        assert "FORCED_BY_THIRD_PARTY" in values

    def test_vote_choice_values(self):
        from cure_oracle.meeting_vote_engine import VoteChoice
        values = {v.value for v in VoteChoice}
        assert "GUILTY" in values
        assert "NOT_GUILTY" in values
        assert "ABSTAIN" in values

    def test_meeting_outcome_values(self):
        from cure_oracle.meeting_vote_engine import MeetingOutcome
        values = {o.value for o in MeetingOutcome}
        assert "EXPELLED" in values
        assert "ACQUITTED" in values
        assert "DISRUPTED" in values
        assert "DRAW" in values

    def test_third_party_action_values(self):
        from cure_oracle.meeting_vote_engine import ThirdPartyAction
        values = {a.value for a in ThirdPartyAction}
        assert "GUN_ATTACK" in values
        assert "MEETING_GUIDE" in values
        assert "KNOT_INTRUSION" in values

    def test_call_meeting_emergency(self):
        from cure_oracle.meeting_vote_engine import MeetingVoteSession, MeetingType
        s = MeetingVoteSession(session_id="call-test")
        m = s.call_meeting(
            "Player_SuperMetal", "SUPER_METAL",
            MeetingType.EMERGENCY, "テスト緊急会議",
        )
        assert m.meeting_type == MeetingType.EMERGENCY
        assert m.caller_role == "SUPER_METAL"
        assert len(s.meetings) == 1
        assert s.tick == 1

    def test_cast_vote_guilty(self):
        from cure_oracle.meeting_vote_engine import MeetingVoteSession, MeetingType, VoteChoice
        s = MeetingVoteSession(session_id="vote-test")
        m = s.call_meeting("p1", "ROLE", MeetingType.REGULAR, "agenda")
        v = s.cast_vote(m.meeting_id, "p2", "CAMERAMAN_JR", VoteChoice.GUILTY)
        assert v.choice == VoteChoice.GUILTY
        assert v.voter_role == "CAMERAMAN_JR"
        assert len(s.votes) == 1

    def test_convert_during_meeting(self):
        from cure_oracle.meeting_vote_engine import (
            MeetingVoteSession, MeetingType, ConvertedRole,
        )
        s = MeetingVoteSession(session_id="convert-test")
        m = s.call_meeting("actor", "KIRAL_CLONE", MeetingType.EMERGENCY, "転向テスト")
        c = s.convert_during_meeting(
            m.meeting_id, "actor", "KIRAL_CLONE",
            "target", "ACTIVIST", ConvertedRole.KIRA_BELIEVER,
        )
        assert c.converted_to == ConvertedRole.KIRA_BELIEVER
        assert c.target_role_before == "ACTIVIST"
        assert len(s.conversions) == 1

    def test_third_party_intervene_failed(self):
        from cure_oracle.meeting_vote_engine import (
            MeetingVoteSession, MeetingType, ThirdPartyAction,
        )
        s = MeetingVoteSession(session_id="intervene-test")
        m = s.call_meeting("p1", "ROLE", MeetingType.EMERGENCY, "agenda")
        iv = s.third_party_intervene(
            m.meeting_id, "mello", "MELLO",
            ThirdPartyAction.KNOT_INTRUSION, succeeded=False,
        )
        assert iv.succeeded is False
        assert iv.action_type == ThirdPartyAction.KNOT_INTRUSION

    def test_resolve_expelled_majority_guilty(self):
        from cure_oracle.meeting_vote_engine import (
            MeetingVoteSession, MeetingType, VoteChoice, MeetingOutcome,
        )
        s = MeetingVoteSession(session_id="expelled-test")
        m = s.call_meeting("p0", "ROLE", MeetingType.EMERGENCY, "追放テスト")
        s.cast_vote(m.meeting_id, "p1", "R1", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p2", "R2", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p3", "R3", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p4", "R4", VoteChoice.NOT_GUILTY)
        res = s.resolve_meeting(m.meeting_id, expelled_player_id="p_suspect")
        assert res.outcome == MeetingOutcome.EXPELLED
        assert res.expelled_player_id == "p_suspect"
        assert res.guilty_votes == 3
        assert res.not_guilty_votes == 1

    def test_resolve_acquitted_minority_guilty(self):
        from cure_oracle.meeting_vote_engine import (
            MeetingVoteSession, MeetingType, VoteChoice, MeetingOutcome,
        )
        s = MeetingVoteSession(session_id="acquit-test")
        m = s.call_meeting("p0", "ROLE", MeetingType.REGULAR, "無罪テスト")
        s.cast_vote(m.meeting_id, "p1", "R1", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p2", "R2", VoteChoice.NOT_GUILTY)
        s.cast_vote(m.meeting_id, "p3", "R3", VoteChoice.NOT_GUILTY)
        s.cast_vote(m.meeting_id, "p4", "R4", VoteChoice.NOT_GUILTY)
        res = s.resolve_meeting(m.meeting_id)
        assert res.outcome == MeetingOutcome.ACQUITTED
        assert res.expelled_player_id is None

    def test_resolve_disrupted_by_succeeded_intervention(self):
        from cure_oracle.meeting_vote_engine import (
            MeetingVoteSession, MeetingType, VoteChoice,
            ThirdPartyAction, MeetingOutcome,
        )
        s = MeetingVoteSession(session_id="disrupt-test")
        m = s.call_meeting("p0", "ROLE", MeetingType.EMERGENCY, "乱入テスト")
        s.cast_vote(m.meeting_id, "p1", "R1", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p2", "R2", VoteChoice.GUILTY)
        s.cast_vote(m.meeting_id, "p3", "R3", VoteChoice.GUILTY)
        s.third_party_intervene(
            m.meeting_id, "mello", "MELLO",
            ThirdPartyAction.GUN_ATTACK, succeeded=True,
        )
        res = s.resolve_meeting(m.meeting_id)
        assert res.outcome == MeetingOutcome.DISRUPTED
        assert res.expelled_player_id is None

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_meetings"] == 1
        assert summary["total_votes"] == 6
        assert summary["expulsions"] == 1
        assert summary["acquittals"] == 0
        assert summary["disruptions"] == 0
        assert summary["conversions_during_meeting"] == 1
        assert summary["third_party_interventions"] == 1
        assert summary["successful_interventions"] == 0

    def test_default_session_expelled_kiral_clone(self):
        s = _session()
        result = s.results[0]
        from cure_oracle.meeting_vote_engine import MeetingOutcome
        assert result.outcome == MeetingOutcome.EXPELLED
        assert result.expelled_player_id == "Player_KiralClone"
        assert result.guilty_votes == 4
        assert result.not_guilty_votes == 1
        assert result.abstain_votes == 1

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "meetings", "votes",
                    "conversions", "interventions", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 34


# ── TestMeetingVoteEndpoint ───────────────────────────────────────────────────

class TestMeetingVoteEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/meeting/vote."""

    def test_meeting_vote_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_meeting_vote_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/meeting/vote")
        assert resp.status_code in (401, 403, 422)

    def test_meeting_vote_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_meetings"] == 1
        assert summary["total_votes"] == 6
        assert summary["expulsions"] == 1
        assert summary["conversions_during_meeting"] == 1
        assert summary["third_party_interventions"] == 1
        assert summary["successful_interventions"] == 0

    def test_meeting_vote_expelled_result(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        assert results[0]["outcome"] == "EXPELLED"
        assert results[0]["expelled_player_id"] == "Player_KiralClone"
        assert results[0]["guilty_votes"] == 4

    def test_meeting_vote_conversion_in_meeting(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        conversions = resp.json().get("conversions", [])
        assert len(conversions) == 1
        assert conversions[0]["converted_to"] == "KIRA_BELIEVER"
        assert conversions[0]["target_role_before"] == "ACTIVIST"

    def test_meeting_vote_mello_intervention_failed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        interventions = resp.json().get("interventions", [])
        assert len(interventions) == 1
        assert interventions[0]["action_type"] == "KNOT_INTRUSION"
        assert interventions[0]["succeeded"] is False

    def test_meeting_vote_emergency_type(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/vote",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        meetings = resp.json().get("meetings", [])
        assert len(meetings) == 1
        assert meetings[0]["meeting_type"] == "EMERGENCY"
        assert meetings[0]["caller_role"] == "SUPER_METAL"

    def test_version_endpoint_has_meeting_vote(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "meeting_vote" in resp.json().get("endpoint_map", {})
