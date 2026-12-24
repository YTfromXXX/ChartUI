"""tests/backend/test_punch_card_os_engine.py — PunchCard OS Engine tests.

cure-S1-r56 — Phase BL — 24 tests in 2 classes:
  TestPunchCardOSModule     (16) — unit tests for punch_card_os_engine.py
  TestPunchCardOSEndpoint    (8) — FastAPI GET /candy/punch/card/os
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

def _session(session_id: str = "punch-card-test-00"):
    from cure_oracle.punch_card_os_engine import default_punch_card_os_session
    return default_punch_card_os_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestPunchCardOSModule ─────────────────────────────────────────────────────

class TestPunchCardOSModule:
    """Unit tests for cure_oracle/punch_card_os_engine.py."""

    def test_current_rev_is_56(self):
        from cure_oracle.punch_card_os_engine import CURRENT_REV
        assert CURRENT_REV == 56

    def test_spec_rev_and_s1(self):
        from cure_oracle.punch_card_os_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r56"
        assert S1_MILESTONE == "S1"

    def test_hdna_constants(self):
        from cure_oracle.punch_card_os_engine import (
            HDNA_BPM_AMAGI, HDNA_MEMORY_LIMIT_BYTES,
            HDNA_NOTES_PER_CARD, HDNA_OCTAVES, HDNA_MAX_CARDS,
        )
        assert HDNA_BPM_AMAGI == 820
        assert HDNA_MEMORY_LIMIT_BYTES == 820
        assert HDNA_NOTES_PER_CARD == 12
        assert HDNA_OCTAVES == 7
        assert HDNA_MAX_CARDS == 50

    def test_sanctuary_and_fiku_counts(self):
        from cure_oracle.punch_card_os_engine import (
            SANCTUARY_COUNT, FIKU_CIRCUIT_SHAPES,
        )
        assert SANCTUARY_COUNT == 12
        assert FIKU_CIRCUIT_SHAPES == 7

    def test_total_circuit_bytes_fits_in_memory(self):
        from cure_oracle.punch_card_os_engine import (
            TOTAL_CIRCUIT_BYTES, HDNA_MEMORY_LIMIT_BYTES, OS_FREE_BYTES_AFTER_LOAD,
        )
        assert TOTAL_CIRCUIT_BYTES <= HDNA_MEMORY_LIMIT_BYTES
        assert OS_FREE_BYTES_AFTER_LOAD >= 0
        assert TOTAL_CIRCUIT_BYTES + OS_FREE_BYTES_AFTER_LOAD == HDNA_MEMORY_LIMIT_BYTES

    def test_opcode_enum_12_values(self):
        from cure_oracle.punch_card_os_engine import PunchCardOpcode
        assert len(list(PunchCardOpcode)) == 12
        for name in ("LOAD", "STORE", "EXEC", "BRANCH", "HALT",
                     "SYNC", "ROUTE", "FIKU", "QPU", "INT", "NOOP", "PRESYNC"):
            assert name in [o.value for o in PunchCardOpcode]

    def test_fiku_circuit_type_enum_7_values(self):
        from cure_oracle.punch_card_os_engine import FikuCircuitType
        assert len(list(FikuCircuitType)) == 7

    def test_os_build_state_enum(self):
        from cure_oracle.punch_card_os_engine import OSBuildState
        states = {s.value for s in OSBuildState}
        for s in ("INIT", "LOADING", "RUNNING", "HALTED", "VIRTUAL_SAVED"):
            assert s in states

    def test_punch_card_instruction_from_note(self):
        from cure_oracle.punch_card_os_engine import (
            PunchCardInstruction, PunchCardOpcode,
        )
        instr = PunchCardInstruction.from_note("C", 2, 500)
        assert instr.opcode == PunchCardOpcode.LOAD
        assert instr.octave == 2
        assert instr.operand == 50
        assert instr.byte_size() == 3

    def test_hdna_card_total_bytes(self):
        from cure_oracle.punch_card_os_engine import (
            HdnaCard, PunchCardInstruction, FikuCircuitType,
        )
        card = HdnaCard(
            card_id="test-card", bpm=820,
            fiku_shape=FikuCircuitType.MOUNTAIN, memory_page=0,
        )
        for note in ("C", "F", "B"):
            card.instructions.append(PunchCardInstruction.from_note(note, 0, 100))
        assert card.total_bytes() == 9  # 3 instructions × 3 bytes

    def test_default_session_builds_successfully(self):
        s = _session()
        result = s.compute_result()
        assert result.os_build_success is True
        assert result.build_state == "RUNNING"
        assert result.qpu_circuit_gate_passed is True

    def test_default_session_sanctuary_count(self):
        s = _session()
        result = s.compute_result()
        assert result.sanctuaries_total == 12
        assert result.sanctuaries_loaded == 12

    def test_default_session_hdna_cards_50(self):
        s = _session()
        result = s.compute_result()
        assert result.hdna_cards_total == 50

    def test_default_session_vfs_files(self):
        s = _session()
        result = s.compute_result()
        assert result.vfs_files_total == 5
        assert result.vfs_total_bytes > 0

    def test_default_session_memory_within_limit(self):
        from cure_oracle.punch_card_os_engine import HDNA_MEMORY_LIMIT_BYTES
        s = _session()
        result = s.compute_result()
        assert result.total_memory_bytes == HDNA_MEMORY_LIMIT_BYTES
        assert result.used_memory_bytes <= HDNA_MEMORY_LIMIT_BYTES
        assert result.free_memory_bytes >= 0

    def test_qpu_gate_false_when_prep_not_ready(self):
        from cure_oracle.punch_card_os_engine import default_punch_card_os_session
        s = default_punch_card_os_session("gate-test", qpu_circuit_prep_ready=False)
        result = s.compute_result()
        assert result.os_build_success is False
        assert result.build_state == "HALTED"


# ── TestPunchCardOSEndpoint ───────────────────────────────────────────────────

class TestPunchCardOSEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/punch/card/os."""

    def test_punch_card_os_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_punch_card_os_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/punch/card/os")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_56_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 56
        assert data.get("spec_rev") == "cure-S1-r56"

    def test_os_build_success_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        summary = data.get("session_summary", {})
        assert summary.get("os_build_success") is True
        assert summary.get("build_state") == "RUNNING"
        assert summary.get("qpu_circuit_gate_passed") is True

    def test_sanctuary_circuits_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        circuits = data.get("sanctuary_circuits", [])
        assert len(circuits) == 12
        amagi = [c for c in circuits if c.get("is_amagi")]
        assert len(amagi) == 1
        assert amagi[0]["fiku_type"] == "MOUNTAIN"

    def test_hdna_cards_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_summary"]["hdna_cards_total"] == 50
        cards = data.get("hdna_cards", [])
        assert len(cards) == 50
        for card in cards:
            assert card.get("bpm") == 820

    def test_vfs_files_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/punch/card/os",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        vfs = data.get("virtual_files", [])
        assert len(vfs) == 5
        for f in vfs:
            assert f["path"].startswith("/vfs/hdna/")
            assert f["path"].endswith(".hdna")
            assert len(f["checksum"]) == 12

    def test_version_endpoint_has_punch_card_os(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "punch_card_os" in resp.json().get("endpoint_map", {})
