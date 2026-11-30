"""tests/backend/test_open_silicon_qpu_topology_engine.py — Open Silicon QPU Topology tests.

cure-S1-r57 — Phase BM — 24 tests in 2 classes:
  TestOpenSiliconQPUTopologyModule     (16) — unit tests for open_silicon_qpu_topology_engine.py
  TestOpenSiliconQPUTopologyEndpoint    (8) — FastAPI GET /candy/open/silicon/qpu/topology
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

def _session(session_id: str = "open-silicon-test-00"):
    from cure_oracle.open_silicon_qpu_topology_engine import (
        default_open_silicon_qpu_topology_session,
    )
    return default_open_silicon_qpu_topology_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestOpenSiliconQPUTopologyModule ─────────────────────────────────────────

class TestOpenSiliconQPUTopologyModule:
    """Unit tests for cure_oracle/open_silicon_qpu_topology_engine.py."""

    def test_current_rev_is_57(self):
        from cure_oracle.open_silicon_qpu_topology_engine import CURRENT_REV
        assert CURRENT_REV == 57

    def test_spec_rev_and_s1(self):
        from cure_oracle.open_silicon_qpu_topology_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r57"
        assert S1_MILESTONE == "S1"

    def test_silicon_trust_threshold(self):
        from cure_oracle.open_silicon_qpu_topology_engine import SILICON_TRUST_THRESHOLD
        assert SILICON_TRUST_THRESHOLD == 0.820

    def test_topology_node_and_edge_counts(self):
        from cure_oracle.open_silicon_qpu_topology_engine import (
            QPU_TOPOLOGY_NODES, QPU_TOPOLOGY_EDGES, SECURE_INSTANCE_MAX,
        )
        assert QPU_TOPOLOGY_NODES == 12
        assert QPU_TOPOLOGY_EDGES == 6
        assert SECURE_INSTANCE_MAX == 7

    def test_oclp_constants(self):
        from cure_oracle.open_silicon_qpu_topology_engine import (
            OCLP_MEMORY_BASE_GB, OCLP_MEMORY_MAX_GB, OCLP_MEMORY_RATIO, OCLP_STAGE_COUNT,
        )
        assert OCLP_MEMORY_BASE_GB == 4
        assert OCLP_MEMORY_MAX_GB == 32
        assert OCLP_MEMORY_RATIO == 8.0
        assert OCLP_STAGE_COUNT == 7

    def test_silicon_disclosure_level_enum(self):
        from cure_oracle.open_silicon_qpu_topology_engine import SiliconDisclosureLevel
        levels = {d.value for d in SiliconDisclosureLevel}
        assert "VERILOG" in levels
        assert "GDS" in levels
        assert "PDK" in levels
        assert "PHYSICAL" in levels
        assert len(levels) == 4

    def test_verification_method_enum(self):
        from cure_oracle.open_silicon_qpu_topology_engine import VerificationMethod
        methods = {m.value for m in VerificationMethod}
        assert "IRIS" in methods
        assert "FIB_SEM" in methods
        assert "FORMAL" in methods
        assert "CHAIN_OF_TRUST" in methods
        assert "OCLP_PATCH" in methods

    def test_oclp_stage_enum_7_values(self):
        from cure_oracle.open_silicon_qpu_topology_engine import OCLPStage
        stages = list(OCLPStage)
        assert len(stages) == 7
        stage_vals = [s.value for s in stages]
        assert "Mavericks" in stage_vals
        assert "Sequoia" in stage_vals

    def test_silicon_layer_attestation(self):
        from cure_oracle.open_silicon_qpu_topology_engine import (
            SiliconLayer, SiliconDisclosureLevel,
        )
        layer = SiliconLayer(
            layer_id="sl-test",
            disclosure_level=SiliconDisclosureLevel.GDS,
            gds_available=True,
            trust_score=0.900,
        )
        assert layer.meets_threshold() is True
        assert len(layer.attestation_hash) == 16

    def test_silicon_layer_below_threshold(self):
        from cure_oracle.open_silicon_qpu_topology_engine import (
            SiliconLayer, SiliconDisclosureLevel,
        )
        layer = SiliconLayer(
            layer_id="sl-low",
            disclosure_level=SiliconDisclosureLevel.VERILOG,
            gds_available=False,
            trust_score=0.500,
        )
        assert layer.meets_threshold() is False

    def test_kernel_instance_chain_signature(self):
        from cure_oracle.open_silicon_qpu_topology_engine import (
            KernelInstance, KernelInstanceState, OCLPStage,
        )
        ki = KernelInstance(
            instance_id="ki-00",
            page_id=0,
            oclp_stage=OCLPStage.MONTEREY,
            state=KernelInstanceState.VERIFIED,
            silicon_trust=0.820,
        )
        assert len(ki.chain_signature) == 12
        assert ki.byte_overhead() == 6

    def test_default_session_node_count(self):
        sess = _session()
        assert len(sess.topology_nodes) == 12

    def test_default_session_edge_count(self):
        sess = _session()
        assert len(sess.topology_edges) == 6

    def test_default_session_kernel_instances(self):
        sess = _session()
        assert len(sess.kernel_instances) == 7

    def test_default_session_oclp_patches(self):
        sess = _session()
        assert len(sess.oclp_patches) == 7
        assert all(p.applied for p in sess.oclp_patches)

    def test_default_session_multi_instance_ready(self):
        sess = _session()
        result = sess.compute_result()
        assert result.multi_instance_ready is True
        assert result.silicon_trust_met is True
        assert result.gds_disclosure_met is True
        assert result.kernel_instances_verified == 7


# ── TestOpenSiliconQPUTopologyEndpoint ───────────────────────────────────────

class TestOpenSiliconQPUTopologyEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/open/silicon/qpu/topology."""

    def test_open_silicon_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_open_silicon_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/open/silicon/qpu/topology")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_57_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 57
        assert data.get("spec_rev") == "cure-S1-r57"

    def test_multi_instance_ready_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        results = data.get("results", {})
        assert results.get("multi_instance_ready") is True
        assert results.get("silicon_trust_met") is True
        assert results.get("gds_disclosure_met") is True

    def test_topology_graph_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        graph = data.get("topology_graph", {})
        assert graph.get("node_count") == 12
        assert graph.get("edge_count") == 6
        assert graph.get("animation_edges") == 3
        assert graph.get("whitepaper_edges") == 3

    def test_kernel_instances_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        instances = data.get("kernel_instances", [])
        assert len(instances) == 7
        for ki in instances:
            assert ki.get("state") in ("VERIFIED", "PATCHED")
            assert len(ki.get("chain_signature", "")) == 12

    def test_oclp_patches_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/open/silicon/qpu/topology",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        patches = data.get("oclp_patches", [])
        assert len(patches) == 7
        stage_names = [p.get("stage") for p in patches]
        assert "Mavericks" in stage_names
        assert "Sequoia" in stage_names
        monterey = next(p for p in patches if p.get("stage") == "Monterey")
        assert monterey.get("stage_bpm") == 820

    def test_version_endpoint_has_open_silicon(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "open_silicon_qpu_topology" in resp.json().get("endpoint_map", {})
