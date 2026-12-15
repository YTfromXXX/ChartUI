"""tests/backend/test_amagi_field.py — Amagi Homestead Field tests.

cure-{era}-r16 — B地点第十九画面 (Phase X) — 24 tests in 2 classes:
  TestAmagiFieldModule     (16) — unit tests for amagi_field.py
  TestAmagiFieldEndpoint    (8) — FastAPI GET /candy/amagi/field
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

def _session(session_id: str = "amagi-test-00"):
    from cure_oracle.amagi_field import default_amagi_session
    return default_amagi_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiFieldModule ──────────────────────────────────────────────────────

class TestAmagiFieldModule:
    """Unit tests for cure_oracle/amagi_field.py."""

    def test_current_rev_is_16(self):
        from cure_oracle.amagi_field import CURRENT_REV
        assert CURRENT_REV == 16

    def test_altitude_bonus_is_0820(self):
        from cure_oracle.amagi_field import ALTITUDE_BONUS, ALTITUDE_M
        assert ALTITUDE_M == 820
        assert abs(ALTITUDE_BONUS - 0.820) < 1e-9

    def test_total_rooms_80(self):
        from cure_oracle.amagi_field import TOTAL_ROOMS
        assert TOTAL_ROOMS == 80

    def test_seed_year_1968(self):
        from cure_oracle.amagi_field import SEED_YEAR
        assert SEED_YEAR == 1968

    def test_max_players_10_spectators_6(self):
        from cure_oracle.amagi_field import MAX_PLAYERS, MAX_SPECTATORS
        assert MAX_PLAYERS == 10
        assert MAX_SPECTATORS == 6

    def test_default_session_has_3_pods(self):
        s = _session()
        assert len(s.pods) == 3

    def test_add_pod_quest_b(self):
        from cure_oracle.amagi_field import Platform
        s = _session()
        initial = len(s.pods)
        pod = s.add_pod("PlayerTest", Platform.PS5, "INVESTIGATOR")
        assert len(s.pods) == initial + 1
        assert pod.player_id == "PlayerTest"
        assert pod.pod_name.startswith("dn-kw-pod-")

    def test_cluster_status_has_expected_keys(self):
        s = _session()
        status = s.get_cluster_status()
        for key in ("total_pods", "active_pods", "compromised_pods",
                    "deployment_stage", "altitude_bonus", "max_capacity", "pods"):
            assert key in status, f"missing key: {key}"
        assert status["altitude_bonus"] == pytest.approx(0.820)
        assert status["max_capacity"] == 80

    def test_blue_green_switch_quest_b(self):
        from cure_oracle.amagi_field import DeploymentStage
        s = _session()
        assert s.deployment_stage == DeploymentStage.BLUE
        stage = s.trigger_blue_green_switch()
        assert stage == DeploymentStage.GREEN
        stage = s.trigger_blue_green_switch()
        assert stage == DeploymentStage.SWITCHED

    def test_zero_trust_escalation_quest_a(self):
        from cure_oracle.amagi_field import PrivilegeLevel
        s = _session()
        # Find X-Kira pod
        xkira_pod = next(p for p in s.pods.values() if p.role == "X_KIRA")
        s.escalate_privilege(xkira_pod.pod_id)
        assert xkira_pod.privilege_level == PrivilegeLevel.KIRA_ESCALATED
        assert xkira_pod.is_compromised is True
        result = s.verify_role_zero_trust(xkira_pod.player_id)
        assert result.verified is False
        assert result.risk == "PRIVILEGE_ESCALATION"
        assert result.mitigation == "REVOKE_AND_REBOOK"

    def test_zero_trust_normal_pass_quest_a(self):
        s = _session()
        # Find non-X-Kira pod
        normal_pod = next(p for p in s.pods.values() if p.role != "X_KIRA")
        result = s.verify_role_zero_trust(normal_pod.player_id)
        assert result.verified is True
        assert result.risk == "NONE"
        assert result.mitigation == "PASS"

    def test_packet_inject_tampered_quest_c(self):
        s = _session()
        entry = s.inject_packet(
            "PlayerN", "PlayerXKira",
            packet_type="POSITION",
            is_tampered=True,
            tamper_signature="POSITION_INJECTION",
        )
        assert entry.is_tampered is True
        assert entry.tamper_signature == "POSITION_INJECTION"
        assert "TAMPERED" in entry.to_log_line()

    def test_packet_analysis_detects_cheater_quest_c(self):
        s = _session()
        s.inject_packet("PlayerN", "PlayerMello", packet_type="POSITION")
        s.inject_packet("PlayerXKira", "PlayerN", "ACTION",
                        is_tampered=True, tamper_signature="REPLAY_ATTACK")
        analysis = s.analyze_packet_log()
        assert analysis["tampered_count"] == 1
        assert analysis["verdict"] == "CHEATER_DETECTED"
        assert "REPLAY_ATTACK" in analysis["tamper_types"]

    def test_packet_analysis_clean_quest_c(self):
        s = _session()
        s.inject_packet("PlayerN", "PlayerMello", "HEARTBEAT")
        s.inject_packet("PlayerMello", "PlayerN", "HEARTBEAT")
        analysis = s.analyze_packet_log()
        assert analysis["tampered_count"] == 0
        assert analysis["verdict"] == "CLEAN"
        assert analysis["clean_rate"] == pytest.approx(1.0)

    def test_visual_effect_params_dollar_bill(self):
        from cure_oracle.amagi_field import VisualEffectMode, get_visual_effect_params
        params = get_visual_effect_params(VisualEffectMode.DOLLAR_BILL_DISTRACTION)
        assert params.u_effect_mode == 1
        assert params.noise_tile_scale > 0
        assert "ドル札" in params.description

    def test_visual_effect_params_surveillance(self):
        from cure_oracle.amagi_field import VisualEffectMode, get_visual_effect_params
        params = get_visual_effect_params(VisualEffectMode.SURVEILLANCE_CAMERA)
        assert params.u_effect_mode == 2
        assert params.scanline_density > 0
        assert "監視" in params.description

    def test_quest_log_populated(self):
        s = _session()
        assert len(s.quest_log) > 0
        assert any("天城越え" in entry for entry in s.quest_log)

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "current_area",
                    "deployment_stage", "visual_effect", "altitude_bonus",
                    "bpm_altitude", "tick", "quest_log",
                    "cluster_status", "packet_analysis"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 16
        assert d["bpm_altitude"] == 820


# ── TestAmagiFieldEndpoint ────────────────────────────────────────────────────

class TestAmagiFieldEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/field."""

    def test_amagi_field_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_amagi_field_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/field")
        assert resp.status_code in (401, 403, 422)

    def test_amagi_field_has_cluster_status(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert "cluster_status" in resp.json()

    def test_amagi_field_has_packet_analysis(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert "packet_analysis" in resp.json()

    def test_amagi_field_has_visual_effect_params(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123", "visual_effect": 1},
        )
        assert resp.status_code == 200
        assert "visual_effect_params" in resp.json()

    def test_amagi_field_has_quest_log(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "quest_log" in data
        assert len(data["quest_log"]) > 0

    def test_amagi_field_simulate_packets(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/field",
            params={"token": "testtoken123", "simulate_packets": 5},
        )
        assert resp.status_code == 200
        data = resp.json()
        analysis = data.get("packet_analysis", {})
        assert analysis.get("total_packets", 0) >= 5

    def test_version_endpoint_has_amagi_field(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_field" in resp.json().get("endpoint_map", {})
