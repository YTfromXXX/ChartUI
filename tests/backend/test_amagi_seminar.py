"""tests/backend/test_amagi_seminar.py — Amagi Seminar Phase Engine tests.

cure-{era}-r22 — B地点第二十五画面 (Phase AD) — 24 tests in 2 classes:
  TestAmagiSeminarModule     (16) — unit tests for amagi_seminar.py
  TestAmagiSeminarEndpoint    (8) — FastAPI GET /candy/amagi/seminar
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

def _session(session_id: str = "seminar-test-00"):
    from cure_oracle.amagi_seminar import default_seminar_session
    return default_seminar_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiSeminarModule ────────────────────────────────────────────────────

class TestAmagiSeminarModule:
    """Unit tests for cure_oracle/amagi_seminar.py."""

    def test_current_rev_is_22(self):
        from cure_oracle.amagi_seminar import CURRENT_REV
        assert CURRENT_REV == 22

    def test_investigation_bonus_is_0820(self):
        from cure_oracle.amagi_seminar import INVESTIGATION_BONUS
        assert abs(INVESTIGATION_BONUS - 0.820) < 1e-9

    def test_max_evidence_cards_is_21(self):
        from cure_oracle.amagi_seminar import MAX_EVIDENCE_CARDS
        assert MAX_EVIDENCE_CARDS == 21

    def test_confirmed_threshold_is_2(self):
        from cure_oracle.amagi_seminar import CONFIRMED_THRESHOLD
        assert abs(CONFIRMED_THRESHOLD - 2.0) < 1e-9

    def test_seminar_phase_order(self):
        from cure_oracle.amagi_seminar import SeminarPhase, _PHASE_ORDER
        assert _PHASE_ORDER[0] == SeminarPhase.ACTION_PHASE
        assert _PHASE_ORDER[1] == SeminarPhase.MEETING_PHASE
        assert _PHASE_ORDER[2] == SeminarPhase.UPDATE_CLIENT_ROLE_STATE
        assert _PHASE_ORDER[3] == SeminarPhase.COMPLETED

    def test_evidence_card_valid_when_honey_bunny(self):
        from cure_oracle.amagi_seminar import build_evidence_card, EvidenceType
        card = build_evidence_card(
            "P_HB", "HONEY_BUNNY", EvidenceType.WIRE_TAP, "P_Target", tick=1
        )
        assert card.is_valid() is True

    def test_evidence_card_invalid_when_not_honey_bunny(self):
        from cure_oracle.amagi_seminar import build_evidence_card, EvidenceType
        card = build_evidence_card(
            "P_Other", "ACTIVIST", EvidenceType.WIRE_TAP, "P_Target", tick=1
        )
        assert card.is_valid() is False

    def test_investigation_progress_verdict_confirmed(self):
        from cure_oracle.amagi_seminar import (
            InvestigationProgress, InvestigationVerdict,
            build_evidence_card, EvidenceType,
        )
        prog = InvestigationProgress(target_player="P_K")
        c1 = build_evidence_card("P_HB", "HONEY_BUNNY", EvidenceType.WIRE_TAP,      "P_K", 1)
        c2 = build_evidence_card("P_HB", "HONEY_BUNNY", EvidenceType.IDENTITY_MATCH, "P_K", 2)
        prog.add_evidence(c1)
        prog.add_evidence(c2)
        prog.apply_high_ground_bonus(2)   # 2 × 0.820 = 1.640  → total ≥ 2.0
        assert prog.get_verdict() == InvestigationVerdict.CONFIRMED

    def test_investigation_progress_verdict_probable(self):
        from cure_oracle.amagi_seminar import (
            InvestigationProgress, InvestigationVerdict,
            build_evidence_card, EvidenceType,
        )
        prog = InvestigationProgress(target_player="P_K2")
        c = build_evidence_card("P_HB", "HONEY_BUNNY", EvidenceType.WIRE_TAP, "P_K2", 1)
        prog.add_evidence(c)
        prog.apply_high_ground_bonus(1)   # 0.40 + 0.820 = 1.22 → PROBABLE
        assert prog.get_verdict() == InvestigationVerdict.PROBABLE

    def test_investigation_invalid_evidence_excluded_from_total(self):
        from cure_oracle.amagi_seminar import (
            InvestigationProgress, build_evidence_card, EvidenceType,
        )
        prog = InvestigationProgress(target_player="P_X")
        bad = build_evidence_card("P_X", "ACTIVIST", EvidenceType.WIRE_TAP, "P_X", 0)
        prog.add_evidence(bad)
        assert prog.evidence_total == 0.0

    def test_advance_phase_sequence(self):
        from cure_oracle.amagi_seminar import AmagiSeminarSession, SeminarPhase
        s = AmagiSeminarSession(session_id="adv-test")
        assert s.current_phase == SeminarPhase.ACTION_PHASE
        s.advance_phase()
        assert s.current_phase == SeminarPhase.MEETING_PHASE
        s.advance_phase()
        assert s.current_phase == SeminarPhase.UPDATE_CLIENT_ROLE_STATE
        s.advance_phase()
        assert s.current_phase == SeminarPhase.COMPLETED

    def test_role_state_update_recorded(self):
        from cure_oracle.amagi_seminar import AmagiSeminarSession
        s = AmagiSeminarSession(session_id="role-test")
        upd = s.update_role_state("P_HB", "HONEY_BUNNY", "INVESTIGATOR_LEAD")
        assert upd.old_role == "HONEY_BUNNY"
        assert upd.new_role == "INVESTIGATOR_LEAD"
        assert len(s.role_updates) == 1

    def test_default_session_phase_completed(self):
        from cure_oracle.amagi_seminar import SeminarPhase
        s = _session()
        assert s.current_phase == SeminarPhase.COMPLETED

    def test_default_session_kiral_verdict_confirmed(self):
        from cure_oracle.amagi_seminar import InvestigationVerdict
        s = _session()
        prog = s.investigations["Player_Kiral"]
        assert prog.get_verdict() == InvestigationVerdict.CONFIRMED

    def test_default_session_role_updates_count(self):
        s = _session()
        assert len(s.role_updates) == 2

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "seminar_summary", "phase_records",
                    "investigations", "role_updates", "seminar_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 22


# ── TestAmagiSeminarEndpoint ──────────────────────────────────────────────────

class TestAmagiSeminarEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/seminar."""

    def test_seminar_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_seminar_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/seminar")
        assert resp.status_code in (401, 403, 422)

    def test_seminar_summary_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("seminar_summary", {})
        assert summary.get("phases_completed") == 3
        assert summary.get("confirmed_verdicts") == 1
        assert summary.get("role_updates") == 2

    def test_seminar_investigation_confirmed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        investigations = resp.json().get("investigations", {})
        kiral = investigations.get("Player_Kiral", {})
        assert kiral.get("verdict") == "CONFIRMED"
        assert kiral.get("progress_total", 0) >= 2.0

    def test_seminar_role_updates(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        updates = resp.json().get("role_updates", [])
        assert len(updates) == 2
        new_roles = {u["new_role"] for u in updates}
        assert "INVESTIGATOR_LEAD" in new_roles
        assert "FIELD_AGENT" in new_roles

    def test_seminar_phase_records(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("phase_records", [])
        assert len(records) == 3
        phases = [r["phase"] for r in records]
        assert "ACTION_PHASE" in phases
        assert "MEETING_PHASE" in phases
        assert "UPDATE_CLIENT_ROLE_STATE" in phases

    def test_seminar_high_ground_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/seminar",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        kiral = resp.json()["investigations"]["Player_Kiral"]
        assert kiral.get("high_ground_ticks") == 2
        assert abs(kiral.get("high_ground_bonus", 0) - 1.640) < 0.001

    def test_version_endpoint_has_amagi_seminar(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_seminar" in resp.json().get("endpoint_map", {})
