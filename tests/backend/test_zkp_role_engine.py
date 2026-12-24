"""tests/backend/test_zkp_role_engine.py — ZKP Role Concealment Engine tests.

cure-{era}-r31 — B地点第三十四画面 (Phase AM) — 24 tests in 2 classes:
  TestZKPRoleEngineModule     (16) — unit tests for zkp_role_engine.py
  TestZKPRoleEngineEndpoint    (8) — FastAPI GET /candy/zkp/proof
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

def _session(session_id: str = "zkp-test-00"):
    from cure_oracle.zkp_role_engine import default_zkp_session
    return default_zkp_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestZKPRoleEngineModule ───────────────────────────────────────────────────

class TestZKPRoleEngineModule:
    """Unit tests for cure_oracle/zkp_role_engine.py."""

    def test_current_rev_is_31(self):
        from cure_oracle.zkp_role_engine import CURRENT_REV
        assert CURRENT_REV == 31

    def test_constants(self):
        from cure_oracle.zkp_role_engine import (
            ZKP_COMMITMENT_BITS, AMAGI_ZKP_SEED,
            MAX_PROOF_ROUNDS, REVEAL_THRESHOLD, INCONCLUSIVE_THRESHOLD,
        )
        assert ZKP_COMMITMENT_BITS == 256
        assert AMAGI_ZKP_SEED == 1968
        assert MAX_PROOF_ROUNDS == 3
        assert abs(REVEAL_THRESHOLD - 0.9) < 1e-9
        assert abs(INCONCLUSIVE_THRESHOLD - 0.5) < 1e-9

    def test_proof_type_values(self):
        from cure_oracle.zkp_role_engine import ProofType
        values = {p.value for p in ProofType}
        assert "IDENTITY_PROOF" in values
        assert "ROLE_DENIAL" in values
        assert "ALLIANCE_PROOF" in values

    def test_verification_result_values(self):
        from cure_oracle.zkp_role_engine import VerificationResult
        values = {v.value for v in VerificationResult}
        assert "VALID" in values
        assert "INVALID" in values
        assert "INCONCLUSIVE" in values

    def test_zkp_state_values(self):
        from cure_oracle.zkp_role_engine import ZKPState
        values = {s.value for s in ZKPState}
        assert "COMMITTED" in values
        assert "CHALLENGED" in values
        assert "VERIFIED" in values
        assert "REJECTED" in values

    def test_commit_role_creates_commitment(self):
        from cure_oracle.zkp_role_engine import ZKPSession, ProofType, ZKPState
        s = ZKPSession(session_id="commit-test")
        c = s.commit_role("P_CJ", "CAMERAMAN_JR", ProofType.IDENTITY_PROOF)
        assert c.state == ZKPState.COMMITTED
        assert c.player_id == "P_CJ"
        assert c.proof_type == ProofType.IDENTITY_PROOF
        assert len(c.role_hash) == 64  # sha256 hex

    def test_commit_role_hash_conceals_role(self):
        from cure_oracle.zkp_role_engine import ZKPSession, ProofType
        s = ZKPSession(session_id="hash-test")
        c = s.commit_role("P_K", "KIRAL", ProofType.ROLE_DENIAL)
        d = c.to_dict()
        assert "player_role" not in d
        assert "nonce" not in d
        assert "role_hash" in d

    def test_issue_challenge_updates_state(self):
        from cure_oracle.zkp_role_engine import ZKPSession, ProofType, ZKPState
        s = ZKPSession(session_id="challenge-test")
        c = s.commit_role("P_K", "KIRAL", ProofType.ROLE_DENIAL)
        s.issue_challenge("P_N", "N", c.commit_id, challenge_round=1)
        assert c.state == ZKPState.CHALLENGED

    def test_verify_proof_valid_above_threshold(self):
        from cure_oracle.zkp_role_engine import (
            ZKPSession, ProofType, VerificationResult, ZKPState,
        )
        s = ZKPSession(session_id="verify-valid-test")
        c = s.commit_role("P_CJ", "CAMERAMAN_JR", ProofType.IDENTITY_PROOF)
        v = s.verify_proof(c.commit_id, confidence=0.95)
        assert v.result == VerificationResult.VALID
        assert v.is_proven() is True
        assert c.state == ZKPState.VERIFIED

    def test_verify_proof_invalid_below_threshold(self):
        from cure_oracle.zkp_role_engine import (
            ZKPSession, ProofType, VerificationResult, ZKPState,
        )
        s = ZKPSession(session_id="verify-invalid-test")
        c = s.commit_role("P_X", "UNKNOWN", ProofType.ROLE_DENIAL)
        v = s.verify_proof(c.commit_id, confidence=0.3)
        assert v.result == VerificationResult.INVALID
        assert v.is_proven() is False
        assert c.state == ZKPState.REJECTED

    def test_verify_proof_inconclusive_mid_range(self):
        from cure_oracle.zkp_role_engine import (
            ZKPSession, ProofType, VerificationResult,
        )
        s = ZKPSession(session_id="verify-inc-test")
        c = s.commit_role("P_K", "KIRAL", ProofType.ROLE_DENIAL)
        v = s.verify_proof(c.commit_id, confidence=0.60)
        assert v.result == VerificationResult.INCONCLUSIVE
        assert v.is_proven() is False

    def test_amagi_seed_used_flag(self):
        from cure_oracle.zkp_role_engine import ZKPSession, ProofType
        s = ZKPSession(session_id="amagi-seed-test")
        c = s.commit_role("P_CJ", "CAMERAMAN_JR", ProofType.IDENTITY_PROOF)
        v = s.verify_proof(c.commit_id, confidence=0.95, amagi_seed_used=True)
        assert v.amagi_seed_used is True

    def test_amagi_nonce_deterministic(self):
        from cure_oracle.zkp_role_engine import _amagi_nonce
        n1 = _amagi_nonce("P_CJ", 0)
        n2 = _amagi_nonce("P_CJ", 0)
        assert n1 == n2
        n3 = _amagi_nonce("P_CJ", 1)
        assert n1 != n3

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_commitments"] == 2
        assert summary["total_challenges"] == 1
        assert summary["total_verifications"] == 2
        assert summary["verified_valid"] == 1
        assert summary["inconclusive"] == 1
        assert summary["verified_invalid"] == 0
        assert summary["amagi_seed_proofs"] == 2
        assert summary["amagi_zkp_seed"] == 1968

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "commitments", "challenges",
                    "verifications", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 31


# ── TestZKPRoleEngineEndpoint ─────────────────────────────────────────────────

class TestZKPRoleEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/zkp/proof."""

    def test_zkp_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_zkp_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/zkp/proof")
        assert resp.status_code in (401, 403, 422)

    def test_zkp_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_commitments"] == 2
        assert summary["total_challenges"] == 1
        assert summary["verified_valid"] == 1
        assert summary["inconclusive"] == 1
        assert summary["amagi_zkp_seed"] == 1968

    def test_commitments_role_concealed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        commits = resp.json().get("commitments", [])
        assert len(commits) == 2
        for c in commits:
            assert "player_role" not in c
            assert "nonce" not in c
            assert "role_hash" in c

    def test_proof_types_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        commits = resp.json().get("commitments", [])
        types = {c["proof_type"] for c in commits}
        assert "IDENTITY_PROOF" in types
        assert "ROLE_DENIAL" in types

    def test_verification_results(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        verifs = resp.json().get("verifications", [])
        assert len(verifs) == 2
        results = {v["result"] for v in verifs}
        assert "VALID" in results
        assert "INCONCLUSIVE" in results

    def test_amagi_seed_in_verifications(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/proof",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        verifs = resp.json().get("verifications", [])
        assert all(v["amagi_seed_used"] is True for v in verifs)

    def test_version_endpoint_has_zkp(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "zkp" in resp.json().get("endpoint_map", {})
