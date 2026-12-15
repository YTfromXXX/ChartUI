"""tests/backend/test_ppc_formation.py — PPC Board Formation Engine tests.

cure-{era}-r23 — B地点第二十六画面 (Phase AE) — 24 tests in 2 classes:
  TestPPCFormationModule     (16) — unit tests for ppc_formation.py
  TestPPCFormationEndpoint    (8) — FastAPI GET /candy/ppc/formation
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

def _session(session_id: str = "formation-test-00"):
    from cure_oracle.ppc_formation import default_formation_session
    return default_formation_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestPPCFormationModule ────────────────────────────────────────────────────

class TestPPCFormationModule:
    """Unit tests for cure_oracle/ppc_formation.py."""

    def test_current_rev_is_23(self):
        from cure_oracle.ppc_formation import CURRENT_REV
        assert CURRENT_REV == 23

    def test_grid_side_is_21(self):
        from cure_oracle.ppc_formation import GRID_SIDE
        assert GRID_SIDE == 21

    def test_max_players_is_80(self):
        from cure_oracle.ppc_formation import MAX_PLAYERS
        assert MAX_PLAYERS == 80

    def test_amagi_seed_is_1968(self):
        from cure_oracle.ppc_formation import AMAGI_SEED
        assert AMAGI_SEED == 1968

    def test_all_seven_fiku_shapes_defined(self):
        from cure_oracle.ppc_formation import FikuShape
        shapes = {s.value for s in FikuShape}
        assert shapes == {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"}

    def test_grid_coord_range_valid(self):
        from cure_oracle.ppc_formation import GridCoord
        c = GridCoord(col=10, row=10)
        assert c.col == 10 and c.row == 10

    def test_grid_coord_out_of_range_raises(self):
        from cure_oracle.ppc_formation import GridCoord
        with pytest.raises(ValueError):
            GridCoord(col=21, row=0)

    def test_mountain_effect_is_summit(self):
        from cure_oracle.ppc_formation import FikuShape, FormationEffect, _SHAPE_EFFECT
        assert _SHAPE_EFFECT[FikuShape.MOUNTAIN] == FormationEffect.SUMMIT

    def test_triangle_effect_is_triangle_link(self):
        from cure_oracle.ppc_formation import FikuShape, FormationEffect, _SHAPE_EFFECT
        assert _SHAPE_EFFECT[FikuShape.TRIANGLE] == FormationEffect.TRIANGLE_LINK

    def test_formation_complete_when_enough_slots(self):
        from cure_oracle.ppc_formation import (
            FikuShape, FikuFormation, FormationSlot, GridCoord, TeamSide,
        )
        f = FikuFormation(formation_id="t1", shape=FikuShape.TRIANGLE)
        for i in range(3):
            f.slots.append(FormationSlot(
                player_id=f"P_{i}", ppc_role="N", team=TeamSide.BABYFACE,
                coord=GridCoord(col=i, row=0),
            ))
        assert f.is_complete() is True

    def test_mountain_needs_5_slots(self):
        from cure_oracle.ppc_formation import FikuShape, _SHAPE_MIN_SLOTS
        assert _SHAPE_MIN_SLOTS["MOUNTAIN"] == 5

    def test_tension_gauge_update_babyface(self):
        from cure_oracle.ppc_formation import TensionGauge, TeamSide
        g = TensionGauge()
        g.update(TeamSide.BABYFACE, 25.0)
        assert g.babyface_score == 25.0
        assert g.is_leading(TeamSide.BABYFACE) is True

    def test_tension_gauge_progress(self):
        from cure_oracle.ppc_formation import TensionGauge, TeamSide
        g = TensionGauge()
        g.update(TeamSide.BABYFACE, 30.0)
        g.update(TeamSide.NIGHT_SAFARI, 70.0)
        assert abs(g.progress(TeamSide.NIGHT_SAFARI) - 0.7) < 1e-6

    def test_default_session_four_formations(self):
        s = _session()
        assert len(s.formations) == 4

    def test_default_session_mountain_present(self):
        from cure_oracle.ppc_formation import FikuShape
        s = _session()
        shapes = {f.shape for f in s.formations}
        assert FikuShape.MOUNTAIN in shapes

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "formation_summary", "formations", "formation_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 23


# ── TestPPCFormationEndpoint ──────────────────────────────────────────────────

class TestPPCFormationEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/ppc/formation."""

    def test_formation_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_formation_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/ppc/formation")
        assert resp.status_code in (401, 403, 422)

    def test_formation_summary_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("formation_summary", {})
        assert summary.get("total_formations") == 4
        assert summary.get("grid_side") == 21
        assert summary.get("amagi_seed") == 1968
        assert summary.get("mountain_present") is True

    def test_formation_tension_gauge(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tension = resp.json()["formation_summary"]["tension"]
        assert tension["total"] > 0.0
        # Both sides contribute
        assert tension["babyface_score"] > 0.0
        assert tension["night_safari_score"] > 0.0

    def test_formation_mountain_effect(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        formations = resp.json().get("formations", [])
        mountain = next((f for f in formations if f["shape"] == "MOUNTAIN"), None)
        assert mountain is not None
        assert mountain["effect"] == "SUMMIT"
        assert mountain["is_complete"] is True

    def test_formation_triangle_link_effect(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        formations = resp.json().get("formations", [])
        triangle = next((f for f in formations if f["shape"] == "TRIANGLE"), None)
        assert triangle is not None
        assert triangle["effect"] == "TRIANGLE_LINK"

    def test_formation_shape_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/formation",
            params={"token": "testtoken123", "shape_filter": "MOUNTAIN"},
        )
        assert resp.status_code == 200
        formations = resp.json().get("formations", [])
        # shape_filter returns only the requested shape
        for f in formations:
            assert f["shape"] == "MOUNTAIN"

    def test_version_endpoint_has_ppc_formation(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "ppc_formation" in resp.json().get("endpoint_map", {})
