"""tests/backend/test_amagi_qpu_node_engine.py — Amagi QPU Node Engine tests.

cure-{era}-r37 — B地点第四十画面 (Phase AS) — 24 tests in 2 classes:
  TestAmagiQpuNodeModule     (16) — unit tests for amagi_qpu_node_engine.py
  TestAmagiQpuNodeEndpoint    (8) — FastAPI GET /candy/amagi/qpu/node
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

def _session(session_id: str = "qpu-test-00"):
    from cure_oracle.amagi_qpu_node_engine import default_amagi_qpu_node_session
    return default_amagi_qpu_node_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiQpuNodeModule ────────────────────────────────────────────────────

class TestAmagiQpuNodeModule:
    """Unit tests for cure_oracle/amagi_qpu_node_engine.py."""

    def test_current_rev_is_37(self):
        from cure_oracle.amagi_qpu_node_engine import CURRENT_REV
        assert CURRENT_REV == 37

    def test_constants(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AMAGI_QPU_NODE, AMAGI_ALTITUDE, IBM_QUANTUM_HUB,
            MAX_SHOTS_AMAGI, EXECUTIVE_TOTAL, S4_Q_MIN,
        )
        assert AMAGI_QPU_NODE == "AMA-820"
        assert AMAGI_ALTITUDE == 820
        assert IBM_QUANTUM_HUB == "ibm-q-amagi"
        assert MAX_SHOTS_AMAGI == 820
        assert EXECUTIVE_TOTAL == 16
        assert abs(S4_Q_MIN - 0.75) < 1e-9

    def test_coordinates(self):
        from cure_oracle.amagi_qpu_node_engine import AMAGI_LATITUDE, AMAGI_LONGITUDE
        assert abs(AMAGI_LATITUDE - 34.9139) < 1e-4
        assert abs(AMAGI_LONGITUDE - 139.0133) < 1e-4

    def test_qpu_node_type_values(self):
        from cure_oracle.amagi_qpu_node_engine import QpuNodeType
        values = {t.value for t in QpuNodeType}
        assert "AMA_820" in values
        assert "STANDARD" in values
        assert "BACKUP" in values

    def test_circuit_phase_values(self):
        from cure_oracle.amagi_qpu_node_engine import CircuitPhase
        values = {p.value for p in CircuitPhase}
        assert "INITIALIZATION" in values
        assert "ENTANGLEMENT" in values
        assert "MEASUREMENT" in values
        assert "COLLAPSE" in values

    def test_amagi_qpu_mode_executive(self):
        from cure_oracle.amagi_qpu_node_engine import AmagiQpuMode
        assert AmagiQpuMode.EXECUTIVE_10_6.value == "EXECUTIVE_10_6"

    def test_register_node(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode, QpuNodeType, NetworkStatus,
            AMAGI_ALTITUDE, AMAGI_LATITUDE, AMAGI_LONGITUDE,
        )
        s = AmagiQpuNodeSession("reg-test", AmagiQpuMode.STANDARD_5_5)
        node = s.register_node(QpuNodeType.AMA_820, AMAGI_ALTITUDE, AMAGI_LATITUDE, AMAGI_LONGITUDE)
        assert node.node_type == QpuNodeType.AMA_820
        assert node.altitude == 820
        assert node.status == NetworkStatus.DISCONNECTED

    def test_handshake_sets_connected(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode, QpuNodeType, NetworkStatus,
            AMAGI_ALTITUDE, AMAGI_LATITUDE, AMAGI_LONGITUDE, IBM_QUANTUM_HUB,
        )
        s = AmagiQpuNodeSession("hs-test", AmagiQpuMode.EXECUTIVE_10_6)
        node = s.register_node(QpuNodeType.AMA_820, AMAGI_ALTITUDE, AMAGI_LATITUDE, AMAGI_LONGITUDE)
        s.handshake(IBM_QUANTUM_HUB, node.node_id)
        assert node.status == NetworkStatus.CONNECTED
        assert len(s.handshakes) == 1

    def test_run_circuit_capped_shots(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode, CircuitPhase, MAX_SHOTS_AMAGI,
        )
        s = AmagiQpuNodeSession("shots-test", AmagiQpuMode.RESEARCH)
        run = s.run_circuit("AMA-820-00", CircuitPhase.MEASUREMENT, shots=9999, q_value=0.5)
        assert run.shots == MAX_SHOTS_AMAGI

    def test_run_circuit_amagi_bonus(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode, CircuitPhase,
        )
        s = AmagiQpuNodeSession("bonus-test", AmagiQpuMode.RESEARCH)
        run = s.run_circuit("AMA-820-00", CircuitPhase.ENTANGLEMENT, shots=100, q_value=1.0)
        # amagi_bonus = q × (820/1000) = 1.0 × 0.820
        assert abs(run.amagi_bonus - 0.820) < 1e-6

    def test_add_executive_player_slot_gt_10(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode,
        )
        s = AmagiQpuNodeSession("exec-test", AmagiQpuMode.EXECUTIVE_10_6)
        p = s.add_executive_player("Exec_A", "CAMERAMAN_JR", "CHAIRMAN", slot=11, q_value=0.78)
        assert p.is_executive is True
        assert p.is_s4 is True

    def test_add_regular_player_slot_lte_10(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode,
        )
        s = AmagiQpuNodeSession("reg-player-test", AmagiQpuMode.EXECUTIVE_10_6)
        p = s.add_executive_player("Player_1", "N", "CTO", slot=2, q_value=0.60)
        assert p.is_executive is False
        assert p.is_s4 is False

    def test_compute_result_decisive(self):
        from cure_oracle.amagi_qpu_node_engine import (
            AmagiQpuNodeSession, AmagiQpuMode, CircuitPhase,
        )
        s = AmagiQpuNodeSession("result-test", AmagiQpuMode.RESEARCH)
        run = s.run_circuit("AMA-820-00", CircuitPhase.MEASUREMENT, shots=820, q_value=0.82)
        result = s.compute_result(run.run_id)
        assert result.is_decisive is True  # 0.82 + 0.820×0.82 > 0.75

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_nodes"] == 1
        assert summary["connected_nodes"] == 1
        assert summary["handshakes"] == 1
        assert summary["circuit_runs"] == 3
        assert summary["total_players"] == 16
        assert summary["executive_players"] == 6
        assert summary["results_computed"] == 2
        assert summary["amagi_qpu_node"] == "AMA-820"
        assert summary["amagi_altitude"] == 820
        assert summary["max_shots"] == 820
        assert summary["executive_total"] == 16

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "mode", "tick",
                    "session_summary", "nodes", "handshakes", "circuit_runs",
                    "executive_players", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 37
        assert d["mode"] == "EXECUTIVE_10_6"


# ── TestAmagiQpuNodeEndpoint ──────────────────────────────────────────────────

class TestAmagiQpuNodeEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/qpu/node."""

    def test_qpu_node_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_qpu_node_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/qpu/node")
        assert resp.status_code in (401, 403, 422)

    def test_qpu_node_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_nodes"] == 1
        assert summary["connected_nodes"] == 1
        assert summary["circuit_runs"] == 3
        assert summary["total_players"] == 16
        assert summary["executive_players"] == 6
        assert summary["amagi_qpu_node"] == "AMA-820"
        assert summary["amagi_altitude"] == 820

    def test_ama_820_node_connected(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        nodes = resp.json().get("nodes", [])
        assert len(nodes) == 1
        assert nodes[0]["node_type"] == "AMA_820"
        assert nodes[0]["altitude"] == 820
        assert nodes[0]["status"] == "CONNECTED"

    def test_ibm_quantum_handshake(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        handshakes = resp.json().get("handshakes", [])
        assert len(handshakes) == 1
        assert handshakes[0]["hub_name"] == "ibm-q-amagi"
        assert handshakes[0]["status"] == "CONNECTED"

    def test_executive_10_6_players(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        players = resp.json().get("executive_players", [])
        assert len(players) == 16
        exec_players = [p for p in players if p["is_executive"]]
        regular_players = [p for p in players if not p["is_executive"]]
        assert len(exec_players) == 6
        assert len(regular_players) == 10

    def test_circuit_measurement_820_shots(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/qpu/node",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        runs = resp.json().get("circuit_runs", [])
        measurement = [r for r in runs if r["phase"] == "MEASUREMENT"]
        assert len(measurement) == 1
        assert measurement[0]["shots"] == 820

    def test_version_endpoint_has_amagi_qpu_node(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_qpu_node" in resp.json().get("endpoint_map", {})
