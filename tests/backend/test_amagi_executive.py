"""tests/backend/test_amagi_executive.py — Amagi Executive Mode tests.

cure-{era}-r17 — B地点第二十画面 (Phase Y) — 24 tests in 2 classes:
  TestAmagiExecutiveModule     (16) — unit tests for amagi_executive.py
  TestAmagiExecutiveEndpoint    (8) — FastAPI GET /candy/amagi/executive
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
    from cure_oracle.amagi_executive import default_executive_session
    return default_executive_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiExecutiveModule ──────────────────────────────────────────────────

class TestAmagiExecutiveModule:
    """Unit tests for cure_oracle/amagi_executive.py."""

    def test_current_rev_is_17(self):
        from cure_oracle.amagi_executive import CURRENT_REV
        assert CURRENT_REV == 17

    def test_fiku_mountain_shape_exists(self):
        from cure_oracle.amagi_executive import FikuShape
        assert FikuShape.MOUNTAIN.value == "MOUNTAIN"
        assert FikuShape.LINE in FikuShape
        assert FikuShape.KNOT in FikuShape

    def test_mountain_total_pieces_is_5(self):
        from cure_oracle.amagi_executive import MOUNTAIN_TOTAL, MOUNTAIN_PEAK, MOUNTAIN_BASE
        assert MOUNTAIN_PEAK == 1
        assert MOUNTAIN_BASE == 4
        assert MOUNTAIN_TOTAL == 5

    def test_amagi_quantum_node(self):
        from cure_oracle.amagi_executive import AMAGI_QUANTUM_NODE
        assert AMAGI_QUANTUM_NODE == "AMA-820"

    def test_hdna_bpm_820(self):
        from cure_oracle.amagi_executive import HDNA_AMAGI_BPM
        assert HDNA_AMAGI_BPM == 820

    def test_executive_players_10_spectators_6(self):
        from cure_oracle.amagi_executive import EXECUTIVE_PLAYERS, EXECUTIVE_SPECTATORS
        assert EXECUTIVE_PLAYERS == 10
        assert EXECUTIVE_SPECTATORS == 6

    def test_ciso_maps_to_x_kira(self):
        from cure_oracle.amagi_executive import ExecRole, ppc_to_exec
        assert ppc_to_exec("X_KIRA") == ExecRole.CISO

    def test_cmo_maps_to_kiral(self):
        from cure_oracle.amagi_executive import ExecRole, ppc_to_exec
        assert ppc_to_exec("KIRAL") == ExecRole.CMO

    def test_ceo_maps_to_l(self):
        from cure_oracle.amagi_executive import ExecRole, ppc_to_exec
        assert ppc_to_exec("L") == ExecRole.CEO

    def test_mountain_formation_peak_at_s4(self):
        from cure_oracle.amagi_executive import build_mountain_formation
        f = build_mountain_formation()
        peak = f.peak_piece
        assert peak is not None
        assert peak.is_peak is True
        assert peak.mente_slot == "S4"
        assert peak.altitude_q == pytest.approx(0.820)

    def test_mountain_base_pieces_at_s3(self):
        from cure_oracle.amagi_executive import build_mountain_formation
        f = build_mountain_formation()
        base = f.base_pieces
        assert len(base) == 4
        for b in base:
            assert b.mente_slot == "S3"
            assert b.altitude_q == pytest.approx(0.350)

    def test_tenchi_full_row_when_kiral_at_peak(self):
        from cure_oracle.amagi_executive import build_mountain_formation, TenchiRange
        f = build_mountain_formation(peak_role="KIRAL")
        assert f.tenchi_range == TenchiRange.FULL_ROW

    def test_activate_tenchi_returns_full_row(self):
        from cure_oracle.amagi_executive import TenchiRange
        s = _session()
        result = s.activate_tenchi("KIRAL")
        assert result["tenchi_range"] == TenchiRange.FULL_ROW.value
        assert "FULL_ROW" in result["effect"]

    def test_hdna_params_bpm_820(self):
        s = _session()
        hdna = s.get_hdna_params()
        assert hdna["bpm"] == 820
        assert hdna["quantum_node"] == "AMA-820"
        assert hdna["altitude_m"] == 820
        assert hdna["investigation_bonus"] == pytest.approx(0.820)

    def test_quantum_node_info_has_expected_keys(self):
        s = _session()
        info = s.get_quantum_node_info()
        for key in ("node_id", "altitude_m", "q_value", "mente_slot", "founded_year"):
            assert key in info, f"missing key: {key}"
        assert info["node_id"] == "AMA-820"
        assert info["altitude_m"] == 820

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "quantum_node",
                    "formation", "hdna_params", "quantum_node_info",
                    "roster", "executive_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 17
        assert d["quantum_node"] == "AMA-820"


# ── TestAmagiExecutiveEndpoint ────────────────────────────────────────────────

class TestAmagiExecutiveEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/executive."""

    def test_executive_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_executive_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/executive")
        assert resp.status_code in (401, 403, 422)

    def test_executive_has_formation(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "formation" in data
        assert data["formation"]["shape"] == "MOUNTAIN"

    def test_executive_has_quantum_node(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("quantum_node") == "AMA-820"

    def test_executive_has_hdna_params(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        hdna = resp.json().get("hdna_params", {})
        assert hdna.get("bpm") == 820

    def test_executive_has_roster(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        roster = resp.json().get("roster", {})
        assert "players" in roster
        assert "spectators" in roster
        assert roster["max_players"] == 10
        assert roster["max_spectators"] == 6

    def test_executive_tenchi_command(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/executive",
            params={"token": "testtoken123", "activate_tenchi": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        tenchi = data.get("tenchi_result", {})
        assert tenchi.get("tenchi_range") == "FULL_ROW"

    def test_version_endpoint_has_amagi_executive(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_executive" in resp.json().get("endpoint_map", {})
