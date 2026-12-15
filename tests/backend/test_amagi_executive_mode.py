"""tests/backend/test_amagi_executive_mode.py — Amagi Executive Mode Engine tests.

cure-{era}-r26 — B地点第二十九画面 (Phase AH) — 24 tests in 2 classes:
  TestAmagiExecutiveModeModule     (16) — unit tests for amagi_executive_mode.py
  TestAmagiExecutiveModeEndpoint    (8) — FastAPI GET /candy/amagi/executive-mode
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

def _session(session_id: str = "exec-test-00"):
    from cure_oracle.amagi_executive_mode import default_executive_mode_session
    return default_executive_mode_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiExecutiveModeModule ──────────────────────────────────────────────

class TestAmagiExecutiveModeModule:
    """Unit tests for cure_oracle/amagi_executive_mode.py."""

    def test_current_rev_is_26(self):
        from cure_oracle.amagi_executive_mode import CURRENT_REV
        assert CURRENT_REV == 26

    def test_executive_counts(self):
        from cure_oracle.amagi_executive_mode import (
            EXECUTIVE_MAIN_COUNT, EXECUTIVE_SUPPORT_COUNT, EXECUTIVE_TOTAL,
        )
        assert EXECUTIVE_MAIN_COUNT == 10
        assert EXECUTIVE_SUPPORT_COUNT == 6
        assert EXECUTIVE_TOTAL == 16

    def test_ibm_node_id(self):
        from cure_oracle.amagi_executive_mode import IBM_NODE_ID, IBM_REGION, AMAGI_ALTITUDE
        assert IBM_NODE_ID == "AMA-820"
        assert IBM_REGION == "JP-AMA"
        assert AMAGI_ALTITUDE == 820

    def test_executive_role_values(self):
        from cure_oracle.amagi_executive_mode import ExecutiveRole
        values = {r.value for r in ExecutiveRole}
        assert "CEO" in values
        assert "CTO" in values
        assert "CMO" in values
        assert "CFO" in values
        assert "COO" in values
        assert "CISO" in values
        assert len(values) == 10

    def test_support_role_values(self):
        from cure_oracle.amagi_executive_mode import SupportRole
        values = {r.value for r in SupportRole}
        assert "ADVISOR" in values
        assert "OBSERVER" in values
        assert len(values) == 6

    def test_ppc_to_executive_mapping_ceo(self):
        from cure_oracle.amagi_executive_mode import PPC_TO_EXECUTIVE, ExecutiveRole
        assert PPC_TO_EXECUTIVE["CAMERAMAN_JR"] == ExecutiveRole.CEO
        assert PPC_TO_EXECUTIVE["N"]            == ExecutiveRole.CTO
        assert PPC_TO_EXECUTIVE["KIRAL"]        == ExecutiveRole.CMO

    def test_seminar_type_to_phase_mapping(self):
        from cure_oracle.amagi_executive_mode import SEMINAR_PHASE_MAP, SeminarType
        assert SEMINAR_PHASE_MAP[SeminarType.CORPORATE_TRANSFORMATION] == "ACTION_PHASE"
        assert SEMINAR_PHASE_MAP[SeminarType.INDUSTRY_SPECIFIC]        == "MEETING_PHASE"
        assert SEMINAR_PHASE_MAP[SeminarType.INDIVIDUAL]               == "UPDATE_CLIENT_ROLE_STATE"

    def test_register_ibm_node(self):
        from cure_oracle.amagi_executive_mode import AmagiExecutiveModeSession, IBM_NODE_ID
        s = AmagiExecutiveModeSession(session_id="ibm-test")
        node = s.register_ibm_node()
        assert node.node_id == IBM_NODE_ID
        assert node.altitude_m == 820
        assert s.ibm_node is not None

    def test_assign_executive_role(self):
        from cure_oracle.amagi_executive_mode import (
            AmagiExecutiveModeSession, ExecutiveRole,
        )
        s = AmagiExecutiveModeSession(session_id="assign-test")
        m = s.assign_executive("P_CEO", "CAMERAMAN_JR", team="BABYFACE")
        assert m.executive_role == ExecutiveRole.CEO
        assert m.is_support is False

    def test_assign_support_role_advisor(self):
        from cure_oracle.amagi_executive_mode import (
            AmagiExecutiveModeSession, SupportRole,
        )
        s = AmagiExecutiveModeSession(session_id="sup-test")
        m = s.assign_support("P_Mello", "MELLO", team="THIRD_PARTY")
        assert m.support_role == SupportRole.ADVISOR
        assert m.is_support is True

    def test_default_session_total_members(self):
        s = _session()
        total = len(s.main_members) + len(s.support_members)
        assert total == 16

    def test_default_session_main_count(self):
        s = _session()
        assert len(s.main_members) == 10

    def test_default_session_support_count(self):
        s = _session()
        assert len(s.support_members) == 6

    def test_default_session_three_seminars(self):
        s = _session()
        assert len(s.seminar_records) == 3

    def test_default_session_ibm_node_registered(self):
        from cure_oracle.amagi_executive_mode import IBM_NODE_ID
        s = _session()
        assert s.ibm_node is not None
        assert s.ibm_node.node_id == IBM_NODE_ID

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "main_members", "support_members",
                    "network_nodes", "seminar_records", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 26


# ── TestAmagiExecutiveModeEndpoint ────────────────────────────────────────────

class TestAmagiExecutiveModeEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/executive-mode."""

    def test_executive_mode_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_executive_mode_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/executive-mode")
        assert resp.status_code in (401, 403, 422)

    def test_executive_mode_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary.get("main_count") == 10
        assert summary.get("support_count") == 6
        assert summary.get("total_members") == 16
        assert summary.get("ibm_node_id") == "AMA-820"
        assert summary.get("amagi_altitude_m") == 820

    def test_executive_role_mapping(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        role_map = resp.json()["session_summary"]["role_mapping"]
        assert role_map.get("CAMERAMAN_JR") == "CEO"
        assert role_map.get("N")            == "CTO"
        assert role_map.get("KIRAL")        == "CMO"

    def test_ibm_node_in_network_nodes(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        nodes = resp.json().get("network_nodes", [])
        node_ids = [n["node_id"] for n in nodes]
        assert "AMA-820" in node_ids
        ama = next(n for n in nodes if n["node_id"] == "AMA-820")
        assert ama["altitude_m"] == 820
        assert ama["ibm_quantum_id"] == "AMA-820"

    def test_seminar_records(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        seminars = resp.json().get("seminar_records", [])
        assert len(seminars) == 3
        types = {s["seminar_type"] for s in seminars}
        assert "CORPORATE_TRANSFORMATION" in types
        assert "INDUSTRY_SPECIFIC" in types
        assert "INDIVIDUAL" in types

    def test_third_party_advisor_in_support(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive-mode",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        support = resp.json().get("support_members", [])
        advisors = [m for m in support if m["support_role"] == "ADVISOR"]
        assert len(advisors) == 2  # MELLO + LOVE

    def test_version_endpoint_has_executive_mode(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_executive_mode" in resp.json().get("endpoint_map", {})
