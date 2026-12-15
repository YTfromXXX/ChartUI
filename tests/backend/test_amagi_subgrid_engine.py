"""tests/backend/test_amagi_subgrid_engine.py — Amagi Sub-Grid Engine tests.

cure-{era}-r42 — B地点第四十五画面 (Phase AX) — 24 tests in 2 classes:
  TestAmagiSubgridModule     (16) — unit tests for amagi_subgrid_engine.py
  TestAmagiSubgridEndpoint    (8) — FastAPI GET /candy/amagi/subgrid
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
    from cure_oracle.amagi_subgrid_engine import default_amagi_subgrid_session
    return default_amagi_subgrid_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiSubgridModule ────────────────────────────────────────────────────

class TestAmagiSubgridModule:
    """Unit tests for cure_oracle/amagi_subgrid_engine.py."""

    def test_current_rev_is_42(self):
        from cure_oracle.amagi_subgrid_engine import CURRENT_REV
        assert CURRENT_REV == 42

    def test_constants(self):
        from cure_oracle.amagi_subgrid_engine import (
            SUBGRID_ROWS, SUBGRID_COLS, SUBGRID_CELLS,
            MAIN_GRID_SIZE, MAX_PLAYERS_AMAGI, AMAGI_SEED,
            SUBGRID_AMAGI_BONUS, SEMINAR_COUNT,
        )
        assert SUBGRID_ROWS == 20
        assert SUBGRID_COLS == 32
        assert SUBGRID_CELLS == 640
        assert MAIN_GRID_SIZE == 21
        assert MAX_PLAYERS_AMAGI == 80
        assert AMAGI_SEED == 1968
        assert abs(SUBGRID_AMAGI_BONUS - 0.820) < 1e-9
        assert SEMINAR_COUNT == 3

    def test_seminar_type_values(self):
        from cure_oracle.amagi_subgrid_engine import SeminarType
        values = {s.value for s in SeminarType}
        assert "CORPORATE_REFORM" in values
        assert "INDUSTRY_SPECIFIC" in values
        assert "INDIVIDUAL" in values

    def test_subgrid_phase_values(self):
        from cure_oracle.amagi_subgrid_engine import SubgridPhase
        values = {p.value for p in SubgridPhase}
        assert "ACTION_PHASE" in values
        assert "MEETING_PHASE" in values
        assert "UPDATE_CLIENT_ROLE_STATE" in values

    def test_seminar_phase_map(self):
        from cure_oracle.amagi_subgrid_engine import (
            SeminarType, SubgridPhase, _SEMINAR_PHASE_MAP,
        )
        assert _SEMINAR_PHASE_MAP[SeminarType.CORPORATE_REFORM] == SubgridPhase.ACTION_PHASE
        assert _SEMINAR_PHASE_MAP[SeminarType.INDUSTRY_SPECIFIC] == SubgridPhase.MEETING_PHASE
        assert _SEMINAR_PHASE_MAP[SeminarType.INDIVIDUAL] == SubgridPhase.UPDATE_CLIENT_ROLE_STATE

    def test_place_player_valid(self):
        from cure_oracle.amagi_subgrid_engine import AmagiSubgridSession
        s = AmagiSubgridSession("place-test")
        cell = s.place_player("Player_001", 0, 0)
        assert cell.row == 0
        assert cell.col == 0
        assert cell.player_id == "Player_001"
        assert len(s.cells) == 1

    def test_place_player_out_of_bounds(self):
        from cure_oracle.amagi_subgrid_engine import AmagiSubgridSession
        s = AmagiSubgridSession("oob-test")
        with pytest.raises(ValueError):
            s.place_player("P", 20, 0)

    def test_start_seminar_phase_map(self):
        from cure_oracle.amagi_subgrid_engine import (
            AmagiSubgridSession, SeminarType, SeminarRoom, SubgridPhase,
        )
        s = AmagiSubgridSession("sem-test")
        rec = s.start_seminar(SeminarType.CORPORATE_REFORM, SeminarRoom.HALL_A, ["P1", "P2"])
        assert rec.seminar_type == SeminarType.CORPORATE_REFORM
        assert rec.subgrid_phase == SubgridPhase.ACTION_PHASE
        assert rec.room == SeminarRoom.HALL_A
        assert len(rec.participant_ids) == 2
        assert len(s.seminars) == 1

    def test_update_role_reassign(self):
        from cure_oracle.amagi_subgrid_engine import AmagiSubgridSession, RoleUpdateType
        s = AmagiSubgridSession("role-test")
        rec = s.update_role("Player_CameramanJr", "CAMERAMAN_JR", "CEO", RoleUpdateType.REASSIGN)
        assert rec.old_role == "CAMERAMAN_JR"
        assert rec.new_role == "CEO"
        assert rec.update_type == RoleUpdateType.REASSIGN
        assert len(s.role_updates) == 1

    def test_compute_subgrid_result(self):
        from cure_oracle.amagi_subgrid_engine import (
            AmagiSubgridSession, SeminarType, SeminarRoom,
            RoleUpdateType, SUBGRID_AMAGI_BONUS,
        )
        s = AmagiSubgridSession("compute-test")
        s.place_player("P1", 0, 0)
        s.place_player("P2", 1, 0)
        s.start_seminar(SeminarType.INDUSTRY_SPECIFIC, SeminarRoom.HALL_B, ["P1"])
        s.update_role("P2", "OLD", "NEW", RoleUpdateType.ASSIGN)
        result = s.compute_subgrid_result()
        assert result.seminars_held == 1
        assert result.roles_updated == 1
        assert result.active_cells == 2
        assert abs(result.amagi_bonus - SUBGRID_AMAGI_BONUS) < 1e-9
        assert result.subgrid_rows == 20
        assert result.subgrid_cols == 32
        assert result.total_cells == 640
        assert result.max_players == 80

    def test_default_session_80_players(self):
        s = _session()
        assert len(s.cells) == 80
        assert all(c.player_id is not None for c in s.cells)

    def test_default_session_three_seminars(self):
        s = _session()
        assert len(s.seminars) == 3
        phases = {r.subgrid_phase.value for r in s.seminars}
        assert "ACTION_PHASE" in phases
        assert "MEETING_PHASE" in phases
        assert "UPDATE_CLIENT_ROLE_STATE" in phases

    def test_default_session_role_updates_executive(self):
        s = _session()
        assert len(s.role_updates) == 3
        new_roles = {r.new_role for r in s.role_updates}
        assert "CEO" in new_roles
        assert "CTO" in new_roles
        assert "CMO" in new_roles

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["players_placed"] == 80
        assert summary["active_cells"] == 80
        assert summary["seminars_held"] == 3
        assert summary["roles_updated"] == 3
        assert summary["subgrid_rows"] == 20
        assert summary["subgrid_cols"] == 32
        assert summary["subgrid_cells"] == 640
        assert summary["main_grid_size"] == 21
        assert summary["max_players"] == 80
        assert abs(summary["amagi_bonus"] - 0.820) < 1e-9
        assert summary["amagi_seed"] == 1968

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "seminars", "role_updates",
                    "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 42


# ── TestAmagiSubgridEndpoint ──────────────────────────────────────────────────

class TestAmagiSubgridEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/subgrid."""

    def test_amagi_subgrid_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_amagi_subgrid_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/subgrid")
        assert resp.status_code in (401, 403, 422)

    def test_amagi_subgrid_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["players_placed"] == 80
        assert summary["seminars_held"] == 3
        assert summary["roles_updated"] == 3
        assert summary["subgrid_cells"] == 640
        assert abs(summary["amagi_bonus"] - 0.820) < 1e-9

    def test_eighty_players_placed(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["active_cells"] == 80
        assert summary["max_players"] == 80

    def test_three_seminars_all_phases(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        seminars = resp.json().get("seminars", [])
        assert len(seminars) == 3
        phases = {s["subgrid_phase"] for s in seminars}
        assert {"ACTION_PHASE", "MEETING_PHASE", "UPDATE_CLIENT_ROLE_STATE"} == phases

    def test_role_updates_executive_mapping(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        updates = resp.json().get("role_updates", [])
        assert len(updates) == 3
        new_roles = {u["new_role"] for u in updates}
        assert "CEO" in new_roles
        assert "CTO" in new_roles
        assert "CMO" in new_roles

    def test_subgrid_result_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/subgrid",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        assert abs(results[0]["amagi_bonus"] - 0.820) < 1e-3
        assert results[0]["subgrid_rows"] == 20
        assert results[0]["subgrid_cols"] == 32
        assert results[0]["total_cells"] == 640

    def test_version_endpoint_has_amagi_subgrid(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_subgrid" in resp.json().get("endpoint_map", {})
