"""tests/backend/test_meeting_protocol.py — 緊急会議 + Death Note Protocol tests.

cure-{era}-r20 — B地点第二十三画面 (Phase AB) — 24 tests in 2 classes:
  TestMeetingProtocolModule     (16) — unit tests for meeting_protocol.py
  TestMeetingProtocolEndpoint    (8) — FastAPI GET /candy/meeting/protocol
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
    from cure_oracle.meeting_protocol import default_meeting_session
    return default_meeting_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestMeetingProtocolModule ─────────────────────────────────────────────────

class TestMeetingProtocolModule:
    """Unit tests for cure_oracle/meeting_protocol.py."""

    def test_current_rev_is_20(self):
        from cure_oracle.meeting_protocol import CURRENT_REV
        assert CURRENT_REV == 20

    def test_note_capacity_is_10(self):
        from cure_oracle.meeting_protocol import NOTE_CAPACITY
        assert NOTE_CAPACITY == 10

    def test_super_metal_uses_is_1(self):
        from cure_oracle.meeting_protocol import SUPER_METAL_USES
        assert SUPER_METAL_USES == 1

    def test_emergency_meeting_phase_sequence(self):
        from cure_oracle.meeting_protocol import MeetingPhase, EmergencyMeeting
        m = EmergencyMeeting(meeting_id="test-mid", caller_id="Player_SuperMetal")
        assert m.phase == MeetingPhase.DISCUSSION
        m.advance_phase()
        assert m.phase == MeetingPhase.VOTING
        m.advance_phase()
        assert m.phase == MeetingPhase.VERDICT

    def test_meeting_resolve_guilty_majority(self):
        from cure_oracle.meeting_protocol import (
            EmergencyMeeting, MeetingResult, VoteType,
        )
        m = EmergencyMeeting(meeting_id="gm", caller_id="Player_SuperMetal")
        m.cast_vote("P1", VoteType.GUILTY)
        m.cast_vote("P2", VoteType.GUILTY)
        m.cast_vote("P3", VoteType.INNOCENT)
        result = m.resolve()
        assert result == MeetingResult.GUILTY

    def test_meeting_resolve_dismissed_on_tie(self):
        from cure_oracle.meeting_protocol import (
            EmergencyMeeting, MeetingResult, VoteType,
        )
        m = EmergencyMeeting(meeting_id="tm", caller_id="Player_SuperMetal")
        m.cast_vote("P1", VoteType.GUILTY)
        m.cast_vote("P2", VoteType.INNOCENT)
        result = m.resolve()
        assert result == MeetingResult.DISMISSED

    def test_super_metal_uses_decremented(self):
        s = _session()
        assert s.super_metal_uses_remaining == 0

    def test_second_emergency_meeting_raises(self):
        from cure_oracle.meeting_protocol import MeetingSession
        s2 = MeetingSession(session_id="s2", super_metal_uses_remaining=0)
        with pytest.raises(ValueError, match="already used"):
            s2.call_emergency_meeting("Player_SuperMetal")

    def test_death_note_entries_count(self):
        s = _session()
        assert len(s.death_note.entries) == 3

    def test_death_note_transfer_to_spy(self):
        s = _session()
        assert s.death_note.holder_id == "Player_Spy"
        assert len(s.death_note.transfer_history) == 1
        assert s.death_note.transfer_history[0].from_holder == "Player_Kiral"

    def test_death_note_full_raises(self):
        from cure_oracle.meeting_protocol import DeathNote, NoteVerdict
        note = DeathNote(note_id="n1", holder_id="P_K")
        for i in range(10):
            note.write_entry(f"P_{i}", NoteVerdict.GUILTY, tick=i)
        with pytest.raises(ValueError, match="full"):
            note.write_entry("P_11", NoteVerdict.GUILTY, tick=11)

    def test_clone_kiral_success_on_convertible(self):
        from cure_oracle.meeting_protocol import CloneKiralAbility, ConversionOutcome
        ck = CloneKiralAbility()
        rec = ck.attempt_convert("P_HB", "HONEY_BUNNY", "mid1")
        assert rec.outcome == ConversionOutcome.SUCCESS

    def test_clone_kiral_blocked_on_immune(self):
        from cure_oracle.meeting_protocol import CloneKiralAbility, ConversionOutcome
        ck = CloneKiralAbility()
        rec = ck.attempt_convert("Player_N", "N", "mid1")
        assert rec.outcome == ConversionOutcome.BLOCKED

    def test_default_session_conversions(self):
        from cure_oracle.meeting_protocol import ConversionOutcome
        s = _session()
        outcomes = {c.outcome for c in s.clone_kiral.conversions}
        assert ConversionOutcome.SUCCESS in outcomes
        assert ConversionOutcome.BLOCKED in outcomes
        assert s.clone_kiral.success_count() == 2

    def test_meeting_summary_has_expected_keys(self):
        s = _session()
        summary = s.get_meeting_summary()
        for key in ("total_meetings", "super_metal_uses_remaining",
                    "note_entries", "note_holder",
                    "conversions_succeeded", "pending_meetings"):
            assert key in summary, f"missing key: {key}"

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "summary", "meetings", "death_note",
                    "clone_kiral", "meeting_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 20


# ── TestMeetingProtocolEndpoint ───────────────────────────────────────────────

class TestMeetingProtocolEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/meeting/protocol."""

    def test_meeting_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_meeting_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/meeting/protocol")
        assert resp.status_code in (401, 403, 422)

    def test_meeting_has_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("summary", {})
        assert summary.get("total_meetings") == 1
        assert summary.get("super_metal_uses_remaining") == 0

    def test_meeting_verdict_guilty(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        meetings = resp.json().get("meetings", [])
        assert len(meetings) == 1
        assert meetings[0]["result"] == "GUILTY"
        tally = meetings[0]["vote_tally"]
        assert tally["guilty"] == 4
        assert tally["innocent"] == 3

    def test_meeting_death_note_transferred(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        note = resp.json().get("death_note", {})
        assert note.get("holder_id") == "Player_Spy"
        assert note.get("entry_count") == 3

    def test_meeting_clone_kiral_conversions(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        ck = resp.json().get("clone_kiral", {})
        assert ck.get("success_count") == 2
        outcomes = {c["outcome"] for c in ck.get("conversions", [])}
        assert "SUCCESS" in outcomes
        assert "BLOCKED" in outcomes

    def test_meeting_new_meeting_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/meeting/protocol",
            params={"token": "testtoken123", "new_meeting": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["summary"]["total_meetings"] >= 1

    def test_version_endpoint_has_meeting_protocol(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "meeting_protocol" in resp.json().get("endpoint_map", {})
