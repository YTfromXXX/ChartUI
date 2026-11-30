"""tests/backend/test_ibm_executive_council_engine.py — IBM Executive Council Engine tests.

cure-S1-r49 — B地点第五十二画面 (Phase BE) — 24 tests in 2 classes:
  TestIbmExecutiveCouncilModule     (16) — unit tests for ibm_executive_council_engine.py
  TestIbmExecutiveCouncilEndpoint    (8) — FastAPI GET /candy/ibm/executive/council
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

def _session(session_id: str = "ibm-council-test-00"):
    from cure_oracle.ibm_executive_council_engine import default_ibm_executive_council_session
    return default_ibm_executive_council_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestIbmExecutiveCouncilModule ─────────────────────────────────────────────

class TestIbmExecutiveCouncilModule:
    """Unit tests for cure_oracle/ibm_executive_council_engine.py."""

    def test_current_rev_is_49(self):
        from cure_oracle.ibm_executive_council_engine import CURRENT_REV
        assert CURRENT_REV == 49

    def test_spec_rev_and_s1(self):
        from cure_oracle.ibm_executive_council_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r49"
        assert S1_MILESTONE == "S1"

    def test_constants(self):
        from cure_oracle.ibm_executive_council_engine import (
            IBM_YOUTH_DIVISION, SHIBA_NOVEL, SHIBA_FIKU_AFFINITY,
            AMAGI_COUNCIL_BONUS, WATSON_COUNCIL_CAPACITY, MAX_COUNCIL_EXECUTIVES,
        )
        assert IBM_YOUTH_DIVISION == "IBM青年本部"
        assert "梟の城" in SHIBA_NOVEL
        assert SHIBA_FIKU_AFFINITY == "SPIRAL"
        assert abs(AMAGI_COUNCIL_BONUS - 0.820) < 1e-9
        assert WATSON_COUNCIL_CAPACITY == 49
        assert MAX_COUNCIL_EXECUTIVES == 10

    def test_shiba_fiku_affinity_spiral(self):
        from cure_oracle.ibm_executive_council_engine import SHIBA_FIKU_AFFINITY
        assert SHIBA_FIKU_AFFINITY == "SPIRAL"

    def test_ppt_track_labels(self):
        from cure_oracle.ibm_executive_council_engine import (
            PptTrack, _PPT_TRACK_LABEL, PPT_TRACK_A_LABEL, PPT_TRACK_B_LABEL,
        )
        assert _PPT_TRACK_LABEL[PptTrack.TRACK_A] == PPT_TRACK_A_LABEL
        assert _PPT_TRACK_LABEL[PptTrack.TRACK_B] == PPT_TRACK_B_LABEL
        assert "量子" in PPT_TRACK_A_LABEL
        assert "視覚デバイス" in PPT_TRACK_B_LABEL

    def test_agenda_track_affinity(self):
        from cure_oracle.ibm_executive_council_engine import (
            CouncilAgenda, PptTrack, _AGENDA_TRACK_AFFINITY,
        )
        assert _AGENDA_TRACK_AFFINITY[CouncilAgenda.MUSIC_BANNER] == PptTrack.TRACK_B
        assert _AGENDA_TRACK_AFFINITY[CouncilAgenda.AFFILIATE_LINK] == PptTrack.TRACK_B
        assert _AGENDA_TRACK_AFFINITY[CouncilAgenda.DASHBOARD_REPORT] == PptTrack.TRACK_A
        assert _AGENDA_TRACK_AFFINITY[CouncilAgenda.CAMPAIGN_CENTER] == PptTrack.TRACK_A

    def test_register_executive_spiral_affinity(self):
        from cure_oracle.ibm_executive_council_engine import (
            IbmExecutiveCouncilSession, MenteExecutiveRole, PptTrack, SHIBA_FIKU_AFFINITY,
        )
        s = IbmExecutiveCouncilSession("reg-test")
        e = s.register_executive("CEO_X", MenteExecutiveRole.CEO, PptTrack.TRACK_A)
        assert e.fiku_affinity == SHIBA_FIKU_AFFINITY
        assert e.division == "IBM青年本部"
        assert e.role == MenteExecutiveRole.CEO

    def test_register_executive_max_limit(self):
        from cure_oracle.ibm_executive_council_engine import (
            IbmExecutiveCouncilSession, MenteExecutiveRole, PptTrack, MAX_COUNCIL_EXECUTIVES,
        )
        s = IbmExecutiveCouncilSession("max-test")
        roles = list(MenteExecutiveRole)
        for i in range(MAX_COUNCIL_EXECUTIVES):
            s.register_executive(f"P{i}", roles[i % len(roles)], PptTrack.TRACK_A)
        with pytest.raises(ValueError):
            s.register_executive("OVERFLOW", MenteExecutiveRole.CEO, PptTrack.TRACK_A)

    def test_add_council_proposal(self):
        from cure_oracle.ibm_executive_council_engine import (
            IbmExecutiveCouncilSession, MenteExecutiveRole, PptTrack,
            CouncilAgenda, AffiliatePlatform, CampaignStatus,
        )
        s = IbmExecutiveCouncilSession("prop-test")
        s.register_executive("CEO_X", MenteExecutiveRole.CEO, PptTrack.TRACK_A)
        p = s.add_council_proposal(
            CouncilAgenda.MUSIC_BANNER, "Title", "Desc",
            "CEO_X", AffiliatePlatform.APPLE_MUSIC, CampaignStatus.APPROVED,
            revenue_estimate_jpy=50_000,
        )
        assert p.agenda == CouncilAgenda.MUSIC_BANNER
        assert p.campaign_status == CampaignStatus.APPROVED
        assert p.revenue_estimate_jpy == 50_000
        assert p.ppt_track_affinity.value == "TRACK_B"
        assert len(s.council_minutes) == 1

    def test_add_visual_device_track_b(self):
        from cure_oracle.ibm_executive_council_engine import (
            IbmExecutiveCouncilSession, VisualDeviceType, PptTrack,
        )
        s = IbmExecutiveCouncilSession("vd-test")
        d = s.add_visual_device(
            VisualDeviceType.SCORE_SCANNER, "violin", "C4", "C7",
            "TREBLE_CLEF_OVERLAY", 120, "test",
        )
        assert d.device_type == VisualDeviceType.SCORE_SCANNER
        assert d.ppt_track == PptTrack.TRACK_B
        assert d.osc_bpm == 120

    def test_add_quantum_task_track_a(self):
        from cure_oracle.ibm_executive_council_engine import (
            IbmExecutiveCouncilSession, QuantumTaskType, QuantumDifficulty,
            PptTrack, _DIFFICULTY_CIRCUIT_DEPTH,
        )
        s = IbmExecutiveCouncilSession("qt-test")
        t = s.add_quantum_task(
            QuantumTaskType.SECURITY_TRAINING, "desc",
            QuantumDifficulty.ADVANCED, training_hours=40.0,
        )
        assert t.ppt_track == PptTrack.TRACK_A
        assert t.circuit_depth == _DIFFICULTY_CIRCUIT_DEPTH[QuantumDifficulty.ADVANCED]
        assert t.circuit_depth == 20

    def test_default_session_four_executives(self):
        s = _session()
        assert len(s.executives) == 4
        roles = {e.role.value for e in s.executives}
        assert {"CEO", "CTO", "CIO", "COO"} == roles
        for e in s.executives:
            assert e.fiku_affinity == "SPIRAL"
            assert e.division == "IBM青年本部"

    def test_default_session_proposals(self):
        s = _session()
        assert len(s.proposals) == 4
        approved = [p for p in s.proposals if p.campaign_status.value == "APPROVED"]
        assert len(approved) == 2
        discussed = [p for p in s.proposals if p.campaign_status.value == "DISCUSSED"]
        assert len(discussed) == 1
        agendas = {p.agenda.value for p in s.proposals}
        assert {"MUSIC_BANNER", "AFFILIATE_LINK", "DASHBOARD_REPORT", "CAMPAIGN_CENTER"} == agendas

    def test_default_session_visual_and_quantum(self):
        s = _session()
        assert len(s.visual_devices) == 2
        assert len(s.quantum_tasks) == 2
        device_types = {d.device_type.value for d in s.visual_devices}
        assert "SCORE_SCANNER" in device_types
        assert "ABSOLUTE_PITCH_MR" in device_types
        task_types = {t.task_type.value for t in s.quantum_tasks}
        assert "SECURITY_TRAINING" in task_types
        assert "SIMULATION_GAME" in task_types

    def test_default_session_result_and_to_dict(self):
        s = _session()
        result = s.results[0]
        assert result.s1_milestone == "S1"
        assert result.total_executives == 4
        assert result.fiku_affinity == "SPIRAL"
        assert result.approved_proposals == 2
        assert result.total_revenue_estimate_jpy == 220_000
        assert result.visual_devices == 2
        assert result.quantum_tasks == 2
        assert result.track_a_tasks == 2
        assert result.track_b_devices == 2
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.council_capacity == 49

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "executives", "council_proposals",
                    "visual_devices", "quantum_tasks", "council_minutes",
                    "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 49
        assert d["s1_milestone"] == "S1"
        assert len(d["council_minutes"]) == 4


# ── TestIbmExecutiveCouncilEndpoint ───────────────────────────────────────────

class TestIbmExecutiveCouncilEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/ibm/executive/council."""

    def test_ibm_council_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_ibm_council_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/ibm/executive/council")
        assert resp.status_code in (401, 403, 422)

    def test_s1_rev49_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 49
        assert data.get("spec_rev") == "cure-S1-r49"

    def test_four_executives_all_spiral(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        execs = resp.json().get("executives", [])
        assert len(execs) == 4
        for e in execs:
            assert e["fiku_affinity"] == "SPIRAL"
            assert e["division"] == "IBM青年本部"

    def test_four_proposals_two_approved(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        proposals = resp.json().get("council_proposals", [])
        assert len(proposals) == 4
        approved = [p for p in proposals if p["campaign_status"] == "APPROVED"]
        assert len(approved) == 2
        platforms = {p["affiliate_platform"] for p in approved}
        assert "APPLE_MUSIC" in platforms
        assert "TRIP_COM" in platforms

    def test_visual_devices_score_scanner_and_mr(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        devices = resp.json().get("visual_devices", [])
        assert len(devices) == 2
        types = {d["device_type"] for d in devices}
        assert "SCORE_SCANNER" in types
        assert "ABSOLUTE_PITCH_MR" in types
        for d in devices:
            assert d["ppt_track"] == "TRACK_B"

    def test_result_revenue_and_council_capacity(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ibm/executive/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        r = results[0]
        assert r["s1_milestone"] == "S1"
        assert r["total_executives"] == 4
        assert r["fiku_affinity"] == "SPIRAL"
        assert r["approved_proposals"] == 2
        assert r["total_revenue_estimate_jpy"] == 220_000
        assert abs(r["amagi_bonus"] - 0.820) < 1e-3
        assert r["council_capacity"] == 49

    def test_version_endpoint_has_ibm_executive_council(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "ibm_executive_council" in resp.json().get("endpoint_map", {})
