"""tests/backend/test_fiku_mountain_engine.py — FIKU Mountain Formation Engine tests.

cure-{era}-r36 — B地点第三十九画面 (Phase AR) — 24 tests in 2 classes:
  TestFikuMountainModule     (16) — unit tests for fiku_mountain_engine.py
  TestFikuMountainEndpoint    (8) — FastAPI GET /candy/fiku/mountain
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

def _session(session_id: str = "fiku-test-00"):
    from cure_oracle.fiku_mountain_engine import default_fiku_mountain_session
    return default_fiku_mountain_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestFikuMountainModule ────────────────────────────────────────────────────

class TestFikuMountainModule:
    """Unit tests for cure_oracle/fiku_mountain_engine.py."""

    def test_current_rev_is_36(self):
        from cure_oracle.fiku_mountain_engine import CURRENT_REV
        assert CURRENT_REV == 36

    def test_constants(self):
        from cure_oracle.fiku_mountain_engine import (
            MOUNTAIN_APEX_COUNT, MOUNTAIN_BASE_COUNT, MOUNTAIN_TOTAL,
            AMAGI_ALTITUDE, AMAGI_FIELD_BONUS, S4_Q_MIN, GRID_SIZE,
        )
        assert MOUNTAIN_APEX_COUNT == 1
        assert MOUNTAIN_BASE_COUNT == 4
        assert MOUNTAIN_TOTAL == 5
        assert AMAGI_ALTITUDE == 820
        assert abs(AMAGI_FIELD_BONUS - 0.820) < 1e-9
        assert abs(S4_Q_MIN - 0.75) < 1e-9
        assert GRID_SIZE == 21

    def test_fiku_shape_has_mountain(self):
        from cure_oracle.fiku_mountain_engine import FikuShape
        values = {s.value for s in FikuShape}
        assert "MOUNTAIN" in values
        assert "LINE" in values
        assert "CIRCLE" in values
        assert "TRIANGLE" in values
        assert "SPIRAL" in values
        assert "KNOT" in values

    def test_executive_role_values(self):
        from cure_oracle.fiku_mountain_engine import ExecutiveRole
        values = {r.value for r in ExecutiveRole}
        assert "CEO" in values
        assert "CTO" in values
        assert "CMO" in values
        assert "CFO" in values
        assert "COO" in values

    def test_mountain_zone_values(self):
        from cure_oracle.fiku_mountain_engine import MountainZone
        values = {z.value for z in MountainZone}
        assert "APEX" in values
        assert "UPPER_SLOPE" in values
        assert "BASE" in values
        assert "FIELD" in values

    def test_place_piece_apex(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, PpcRole, MountainZone,
        )
        s = FikuMountainSession(session_id="apex-test")
        piece = s.place_piece(
            "p1", PpcRole.KIRAL, MountainZone.APEX, 10, 20, q_value=0.82,
        )
        assert piece.is_apex is True
        assert piece.is_s4 is True
        assert piece.zone == MountainZone.APEX
        assert len(s.pieces) == 1

    def test_place_piece_base_not_apex(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, PpcRole, MountainZone,
        )
        s = FikuMountainSession(session_id="base-test")
        piece = s.place_piece("p2", PpcRole.N, MountainZone.BASE, 7, 15, q_value=0.60)
        assert piece.is_apex is False
        assert piece.is_s4 is False

    def test_map_executive_role(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, PpcRole, ExecutiveRole,
        )
        s = FikuMountainSession(session_id="exec-test")
        rec = s.map_executive_role(PpcRole.CAMERAMAN_JR, ExecutiveRole.CEO, "p1")
        assert rec.ppc_role == PpcRole.CAMERAMAN_JR
        assert rec.executive_role == ExecutiveRole.CEO
        assert len(s.executive_mappings) == 1

    def test_mountain_formation_effect(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, FikuShape, FormationEffect,
        )
        s = FikuMountainSession(session_id="form-test")
        rec = s.activate_formation(FikuShape.MOUNTAIN)
        assert rec.effect == FormationEffect.TENCHI_ALL_ROWS
        assert abs(rec.amagi_bonus - 0.820) < 1e-9
        assert rec.active is True

    def test_non_mountain_formation_no_amagi_bonus(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, FikuShape,
        )
        s = FikuMountainSession(session_id="circle-test")
        rec = s.activate_formation(FikuShape.CIRCLE)
        assert rec.amagi_bonus == 0.0

    def test_tenchi_range_extended_with_mountain(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, FikuShape, GRID_SIZE,
        )
        s = FikuMountainSession(session_id="tenchi-test")
        s.activate_formation(FikuShape.MOUNTAIN)
        cmd = s.issue_tenchi_command("p_kiral", "KIRAL", target_row=10)
        assert cmd.range_extended is True
        assert cmd.effective_range == GRID_SIZE  # 21列全体

    def test_tenchi_range_not_extended_without_mountain(self):
        from cure_oracle.fiku_mountain_engine import (
            FikuMountainSession, TENCHI_BASE_RANGE,
        )
        s = FikuMountainSession(session_id="tenchi-no-mountain")
        cmd = s.issue_tenchi_command("p_kiral", "KIRAL", target_row=5)
        assert cmd.range_extended is False
        assert cmd.effective_range == TENCHI_BASE_RANGE

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_pieces"] == 5
        assert summary["apex_pieces"] == 1
        assert summary["base_pieces"] == 4
        assert summary["s4_zone_pieces"] == 1       # Kiral q=0.82
        assert summary["executive_mappings"] == 5
        assert summary["mountain_formations"] == 1
        assert summary["tenchi_commands"] == 1
        assert summary["range_extended_commands"] == 1
        assert summary["amagi_altitude"] == 820
        assert abs(summary["amagi_field_bonus"] - 0.820) < 1e-9
        assert summary["grid_size"] == 21

    def test_default_session_kiral_at_apex(self):
        s = _session()
        apex = [p for p in s.pieces if p.is_apex]
        assert len(apex) == 1
        assert apex[0].role.value == "KIRAL"
        assert apex[0].q_value == 0.82

    def test_executive_mappings_ceo_cto_cmo(self):
        s = _session()
        execs = {m.ppc_role.value: m.executive_role.value for m in s.executive_mappings}
        assert execs["CAMERAMAN_JR"] == "CEO"
        assert execs["N"] == "CTO"
        assert execs["KIRAL"] == "CMO"
        assert execs["SUPER_METAL"] == "CFO"
        assert execs["HONEY_BUNNY"] == "COO"

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick", "active_formation",
                    "session_summary", "pieces", "executive_mappings",
                    "formations", "tenchi_commands", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 36


# ── TestFikuMountainEndpoint ──────────────────────────────────────────────────

class TestFikuMountainEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/fiku/mountain."""

    def test_fiku_mountain_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_fiku_mountain_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/fiku/mountain")
        assert resp.status_code in (401, 403, 422)

    def test_fiku_mountain_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_pieces"] == 5
        assert summary["apex_pieces"] == 1
        assert summary["base_pieces"] == 4
        assert summary["s4_zone_pieces"] == 1
        assert summary["executive_mappings"] == 5
        assert summary["mountain_formations"] == 1
        assert summary["range_extended_commands"] == 1
        assert summary["amagi_altitude"] == 820

    def test_kiral_apex_s4_zone(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        pieces = resp.json().get("pieces", [])
        apex = [p for p in pieces if p["is_apex"]]
        assert len(apex) == 1
        assert apex[0]["role"] == "KIRAL"
        assert apex[0]["is_s4"] is True
        assert apex[0]["q_value"] == 0.82

    def test_executive_mappings_ceo_cto_cmo(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        mappings = {m["ppc_role"]: m["executive_role"]
                    for m in resp.json().get("executive_mappings", [])}
        assert mappings.get("CAMERAMAN_JR") == "CEO"
        assert mappings.get("N") == "CTO"
        assert mappings.get("KIRAL") == "CMO"

    def test_mountain_formation_tenchi_all_rows(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        formations = resp.json().get("formations", [])
        assert len(formations) == 1
        assert formations[0]["shape"] == "MOUNTAIN"
        assert formations[0]["effect"] == "TENCHI_ALL_ROWS"
        assert abs(formations[0]["amagi_bonus"] - 0.820) < 1e-4

    def test_tenchi_command_range_extended(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/fiku/mountain",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        commands = resp.json().get("tenchi_commands", [])
        assert len(commands) == 1
        assert commands[0]["range_extended"] is True
        assert commands[0]["effective_range"] == 21   # GRID_SIZE

    def test_version_endpoint_has_fiku_mountain(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "fiku_mountain" in resp.json().get("endpoint_map", {})
