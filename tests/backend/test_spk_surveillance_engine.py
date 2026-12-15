"""tests/backend/test_spk_surveillance_engine.py — SPK Surveillance Engine tests.

cure-{era}-r38 — B地点第四十一画面 (Phase AT) — 24 tests in 2 classes:
  TestSpkSurveillanceModule     (16) — unit tests for spk_surveillance_engine.py
  TestSpkSurveillanceEndpoint    (8) — FastAPI GET /candy/spk/surveillance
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

def _session(session_id: str = "spk-test-00"):
    from cure_oracle.spk_surveillance_engine import default_surveillance_session
    return default_surveillance_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestSpkSurveillanceModule ─────────────────────────────────────────────────

class TestSpkSurveillanceModule:
    """Unit tests for cure_oracle/spk_surveillance_engine.py."""

    def test_current_rev_is_38(self):
        from cure_oracle.spk_surveillance_engine import CURRENT_REV
        assert CURRENT_REV == 38

    def test_constants(self):
        from cure_oracle.spk_surveillance_engine import (
            SPK_TAIL_RANGE, DOLLAR_DISRUPTION_AMOUNT,
            NINJA_APPROACH_RANGE, N_SPECIAL_USES,
            SURVEILLANCE_CAMERA_COVERAGE, INVESTIGATION_BASE,
        )
        assert SPK_TAIL_RANGE == 3
        assert abs(DOLLAR_DISRUPTION_AMOUNT - 1.0) < 1e-9
        assert NINJA_APPROACH_RANGE == 1
        assert N_SPECIAL_USES == 2
        assert SURVEILLANCE_CAMERA_COVERAGE == 5
        assert abs(INVESTIGATION_BASE - 0.0) < 1e-9

    def test_surveillance_action_values(self):
        from cure_oracle.spk_surveillance_engine import SurveillanceAction
        values = {a.value for a in SurveillanceAction}
        assert "SPK_TAIL" in values
        assert "DOLLAR_DISRUPTION" in values
        assert "CAMERA_SWEEP" in values
        assert "NINJA_APPROACH" in values
        assert "ID_THEFT" in values
        assert "TRANSCEIVER_RELAY" in values

    def test_surveillance_outcome_values(self):
        from cure_oracle.spk_surveillance_engine import SurveillanceOutcome
        values = {o.value for o in SurveillanceOutcome}
        assert "SUCCESS" in values
        assert "FAILED" in values
        assert "PARTIAL" in values
        assert "INTERCEPTED" in values

    def test_camera_status_values(self):
        from cure_oracle.spk_surveillance_engine import CameraStatus
        values = {c.value for c in CameraStatus}
        assert "ACTIVE" in values
        assert "DISABLED" in values
        assert "BLIND_SPOT" in values

    def test_deploy_camera(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, CameraStatus, SURVEILLANCE_CAMERA_COVERAGE,
        )
        s = SurveillanceSession("cam-test")
        cam = s.deploy_camera(5, 10)
        assert cam.location_x == 5
        assert cam.location_y == 10
        assert cam.status == CameraStatus.ACTIVE
        assert cam.coverage == SURVEILLANCE_CAMERA_COVERAGE
        assert len(s.cameras) == 1

    def test_n_spk_tail_success_first_use(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome,
        )
        s = SurveillanceSession("spk-test")
        rec = s.use_spk_tail("Player_N", "N", "Player_Kiral")
        assert rec.outcome == SurveillanceOutcome.SUCCESS
        assert s._n_uses.get("SPK_TAIL", 0) == 1

    def test_n_spk_tail_fails_on_second_use(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome,
        )
        s = SurveillanceSession("spk-double-test")
        s.use_spk_tail("Player_N", "N", "Player_Kiral")
        rec2 = s.use_spk_tail("Player_N", "N", "Player_KiralClone")
        assert rec2.outcome == SurveillanceOutcome.FAILED

    def test_n_dollar_disruption_partial_first_use(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome, DOLLAR_DISRUPTION_AMOUNT,
        )
        s = SurveillanceSession("dollar-test")
        rec = s.use_dollar_disruption(
            "Player_N", "N", "Player_KiralClone",
            amount=DOLLAR_DISRUPTION_AMOUNT,
            outcome=SurveillanceOutcome.PARTIAL,
        )
        assert rec.outcome == SurveillanceOutcome.PARTIAL
        assert s._n_uses.get("DOLLAR_DISRUPTION", 0) == 1

    def test_n_dollar_disruption_fails_on_second_use(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome, DOLLAR_DISRUPTION_AMOUNT,
        )
        s = SurveillanceSession("dollar-double-test")
        s.use_dollar_disruption("Player_N", "N", "Player_KiralClone",
                                amount=DOLLAR_DISRUPTION_AMOUNT,
                                outcome=SurveillanceOutcome.PARTIAL)
        rec2 = s.use_dollar_disruption("Player_N", "N", "Player_Kiral",
                                       amount=DOLLAR_DISRUPTION_AMOUNT,
                                       outcome=SurveillanceOutcome.SUCCESS)
        assert rec2.outcome == SurveillanceOutcome.FAILED

    def test_ninja_approach_success(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome,
        )
        s = SurveillanceSession("ninja-test")
        rec = s.ninja_approach("Player_SuperNinja", "Player_HoneyBunny", succeeded=True)
        assert rec.outcome == SurveillanceOutcome.SUCCESS

    def test_steal_identity(self):
        from cure_oracle.spk_surveillance_engine import SurveillanceSession
        s = SurveillanceSession("steal-test")
        theft = s.steal_identity("Player_SuperNinja", "Player_HoneyBunny", "ID-HB-001")
        assert theft.ninja_id == "Player_SuperNinja"
        assert theft.victim_id == "Player_HoneyBunny"
        assert theft.identity_card_id == "ID-HB-001"
        assert len(s.id_thefts) == 1

    def test_relay_via_transceiver(self):
        from cure_oracle.spk_surveillance_engine import SurveillanceSession
        s = SurveillanceSession("relay-test")
        relay = s.relay_via_transceiver(
            "Player_SuperNinja", "SUPER_NINJA",
            "Player_Kiral", "KIRAL",
            "IDENTITY_ACQUIRED",
        )
        assert relay.message_code == "IDENTITY_ACQUIRED"
        assert relay.from_role == "SUPER_NINJA"
        assert relay.to_role == "KIRAL"
        assert len(s.transceiver_relays) == 1

    def test_compute_surveillance_result(self):
        from cure_oracle.spk_surveillance_engine import (
            SurveillanceSession, SurveillanceOutcome,
        )
        s = SurveillanceSession("compute-test")
        s.deploy_camera(5, 10)
        s.use_spk_tail("Player_N", "N", "Player_Kiral", SurveillanceOutcome.SUCCESS)
        s.steal_identity("Player_SuperNinja", "Player_HoneyBunny", "ID-001")
        result = s.compute_surveillance_result()
        # SPK: 1×0.3=0.3, camera: 1×0.1=0.1 → 0.4
        assert abs(result.investigation_progress - 0.4) < 1e-6
        assert result.thefts_succeeded == 1
        assert result.spk_tails_succeeded == 1

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["cameras_deployed"] == 3
        assert summary["spk_tails"] == 1
        assert summary["dollar_disruptions"] == 1
        assert summary["ninja_approaches"] == 1
        assert summary["id_thefts"] == 1
        assert summary["transceiver_relays"] == 1
        assert summary["results_computed"] == 1

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "surveillance_records", "cameras",
                    "id_thefts", "transceiver_relays", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 38


# ── TestSpkSurveillanceEndpoint ───────────────────────────────────────────────

class TestSpkSurveillanceEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/spk/surveillance."""

    def test_spk_surveillance_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_spk_surveillance_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/spk/surveillance")
        assert resp.status_code in (401, 403, 422)

    def test_spk_surveillance_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["cameras_deployed"] == 3
        assert summary["spk_tails"] == 1
        assert summary["dollar_disruptions"] == 1
        assert summary["ninja_approaches"] == 1
        assert summary["id_thefts"] == 1
        assert summary["transceiver_relays"] == 1

    def test_three_cameras_active(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        cameras = resp.json().get("cameras", [])
        assert len(cameras) == 3
        active = [c for c in cameras if c["status"] == "ACTIVE"]
        assert len(active) == 3

    def test_spk_tail_success(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("surveillance_records", [])
        spk = [r for r in records if r["action"] == "SPK_TAIL"]
        assert len(spk) == 1
        assert spk[0]["outcome"] == "SUCCESS"
        assert spk[0]["target_id"] == "Player_Kiral"

    def test_id_theft_honeybunny(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        thefts = resp.json().get("id_thefts", [])
        assert len(thefts) == 1
        assert thefts[0]["victim_id"] == "Player_HoneyBunny"
        assert thefts[0]["identity_card_id"] == "ID-HONEYBUNNY-001"

    def test_transceiver_relay_identity_acquired(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/spk/surveillance",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        relays = resp.json().get("transceiver_relays", [])
        assert len(relays) == 1
        assert relays[0]["message_code"] == "IDENTITY_ACQUIRED"
        assert relays[0]["from_role"] == "SUPER_NINJA"
        assert relays[0]["to_role"] == "KIRAL"

    def test_version_endpoint_has_spk_surveillance(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "spk_surveillance" in resp.json().get("endpoint_map", {})
