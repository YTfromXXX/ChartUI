"""tests/backend/test_note_system_engine.py — Note System Engine tests.

cure-{era}-r35 — B地点第三十八画面 (Phase AQ) — 24 tests in 2 classes:
  TestNoteSystemModule     (16) — unit tests for note_system_engine.py
  TestNoteSystemEndpoint    (8) — FastAPI GET /candy/note/system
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

def _session(session_id: str = "note-test-00"):
    from cure_oracle.note_system_engine import default_note_session
    return default_note_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestNoteSystemModule ──────────────────────────────────────────────────────

class TestNoteSystemModule:
    """Unit tests for cure_oracle/note_system_engine.py."""

    def test_current_rev_is_35(self):
        from cure_oracle.note_system_engine import CURRENT_REV
        assert CURRENT_REV == 35

    def test_constants(self):
        from cure_oracle.note_system_engine import (
            NOTE_MAX_ENTRIES, NOTE_VERDICT_EXPIRY_TICKS,
            NOTE_AMAGI_SEAL_BITS, AMAGI_SEAL_SEED,
        )
        assert NOTE_MAX_ENTRIES == 16
        assert NOTE_VERDICT_EXPIRY_TICKS == 10
        assert NOTE_AMAGI_SEAL_BITS == 256
        assert AMAGI_SEAL_SEED == 1968

    def test_verdict_type_values(self):
        from cure_oracle.note_system_engine import VerdictType
        values = {v.value for v in VerdictType}
        assert "EXECUTION" in values
        assert "ACQUITTAL" in values
        assert "SUSPENDED" in values

    def test_note_state_values(self):
        from cure_oracle.note_system_engine import NoteState
        values = {s.value for s in NoteState}
        assert "ACTIVE" in values
        assert "PASSED" in values
        assert "SEALED" in values
        assert "BURNED" in values

    def test_seal_method_values(self):
        from cure_oracle.note_system_engine import SealMethod
        values = {m.value for m in SealMethod}
        assert "AMAGI_PRINCIPLE" in values
        assert "ZKP_COMMITMENT" in values
        assert "PLAIN" in values

    def test_write_entry_concealed(self):
        from cure_oracle.note_system_engine import NoteSession, VerdictType
        s = NoteSession(session_id="write-test")
        entry = s.write_entry(
            "NB_01", "Player_Kiral", "KIRAL",
            "Player_Target", VerdictType.EXECUTION,
            "天裁テスト", is_concealed=True,
        )
        assert entry.verdict_type == VerdictType.EXECUTION
        assert entry.is_concealed is True
        d = entry.to_dict()
        assert d["writer_id"] == "CONCEALED"
        assert d["target_id"] == "CONCEALED"
        assert d["verdict_text"] == "CONCEALED"

    def test_write_entry_plain(self):
        from cure_oracle.note_system_engine import NoteSession, VerdictType
        s = NoteSession(session_id="plain-test")
        entry = s.write_entry(
            "NB_02", "Player_Kiral", "KIRAL",
            "Player_Target", VerdictType.ACQUITTAL,
            "無罪テスト", is_concealed=False,
        )
        d = entry.to_dict()
        assert d["writer_id"] == "Player_Kiral"
        assert d["target_id"] == "Player_Target"

    def test_pass_note_updates_state(self):
        from cure_oracle.note_system_engine import NoteSession, NoteState, VerdictType
        s = NoteSession(session_id="pass-test")
        s.write_entry("NB_01", "k", "KIRAL", "t", VerdictType.EXECUTION, "txt")
        s.pass_note("NB_01", "k", "KIRAL", "kc", "KIRAL_CLONE")
        assert s._get_state("NB_01") == NoteState.PASSED
        assert len(s.pass_records) == 1

    def test_seal_note_amagi_principle(self):
        from cure_oracle.note_system_engine import NoteSession, NoteState, SealMethod, VerdictType
        s = NoteSession(session_id="seal-test")
        s.write_entry("NB_01", "k", "KIRAL", "t", VerdictType.EXECUTION, "txt")
        seal = s.seal_note("NB_01", SealMethod.AMAGI_PRINCIPLE)
        assert seal.seal_method == SealMethod.AMAGI_PRINCIPLE
        assert len(seal.commitment_hash) == 32
        assert s._get_state("NB_01") == NoteState.SEALED

    def test_amagi_commitment_uses_seed(self):
        from cure_oracle.note_system_engine import _amagi_commitment, AMAGI_SEAL_SEED
        import hashlib
        nb = "TEST_NB"
        expected = hashlib.sha256(f"{AMAGI_SEAL_SEED}:{nb}".encode()).hexdigest()[:32]
        assert _amagi_commitment(nb) == expected

    def test_steal_attempt_failed(self):
        from cure_oracle.note_system_engine import NoteSession, VerdictType
        s = NoteSession(session_id="steal-test")
        s.write_entry("NB_01", "k", "KIRAL", "t", VerdictType.EXECUTION, "txt")
        attempt = s.steal_attempt("NB_01", "mello", "MELLO", succeeded=False)
        assert attempt.succeeded is False
        assert len(s.steal_attempts) == 1

    def test_execute_verdict(self):
        from cure_oracle.note_system_engine import NoteSession, VerdictType
        s = NoteSession(session_id="exec-test")
        entry = s.write_entry(
            "NB_01", "k", "KIRAL", "Player_CameramanJr",
            VerdictType.EXECUTION, "天裁", is_concealed=True,
        )
        result = s.execute_verdict(entry.entry_id)
        assert result.verdict_type == VerdictType.EXECUTION
        assert result.target_id == "Player_CameramanJr"
        assert len(s.results) == 1

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_entries"] == 4
        assert summary["total_notebooks"] == 1
        assert summary["pass_records"] == 1
        assert summary["sealed_notebooks"] == 1
        assert summary["steal_attempts"] == 1
        assert summary["successful_steals"] == 0
        assert summary["verdicts_executed"] == 2
        assert summary["executions"] == 2
        assert summary["amagi_seal_seed"] == 1968

    def test_default_session_notebook_sealed(self):
        s = _session()
        from cure_oracle.note_system_engine import NoteState
        assert s._get_state("KIRAL_NOTE_01") == NoteState.SEALED

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick", "notebook_states",
                    "session_summary", "entries", "pass_records", "seals",
                    "steal_attempts", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 35


# ── TestNoteSystemEndpoint ────────────────────────────────────────────────────

class TestNoteSystemEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/note/system."""

    def test_note_system_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_note_system_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/note/system")
        assert resp.status_code in (401, 403, 422)

    def test_note_system_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_entries"] == 4
        assert summary["pass_records"] == 1
        assert summary["sealed_notebooks"] == 1
        assert summary["steal_attempts"] == 1
        assert summary["successful_steals"] == 0
        assert summary["executions"] == 2
        assert summary["amagi_seal_seed"] == 1968

    def test_note_entries_concealed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        entries = resp.json().get("entries", [])
        assert len(entries) == 4
        # 全エントリが秘匿されている
        for e in entries:
            assert e["is_concealed"] is True
            assert e["writer_id"] == "CONCEALED"
            assert e["target_id"] == "CONCEALED"

    def test_note_amagi_seal_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        seals = resp.json().get("seals", [])
        assert len(seals) == 1
        assert seals[0]["seal_method"] == "AMAGI_PRINCIPLE"
        assert len(seals[0]["commitment_hash"]) == 32

    def test_note_mello_steal_failed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        attempts = resp.json().get("steal_attempts", [])
        assert len(attempts) == 1
        assert attempts[0]["actor_role"] == "MELLO"
        assert attempts[0]["succeeded"] is False

    def test_note_executions_two(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/note/system",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 2
        for r in results:
            assert r["verdict_type"] == "EXECUTION"

    def test_version_endpoint_has_note_system(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "note_system" in resp.json().get("endpoint_map", {})
