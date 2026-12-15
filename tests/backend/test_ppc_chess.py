"""tests/backend/test_ppc_chess.py — Physical Prompt Chess × Famidance Kit tests.

cure-{era}-r14 — B地点第十七画面 (Phase V) — 24 tests in 2 classes:
  TestPpcChessModule    (16) — unit tests for ppc_chess.py
  TestPpcChessEndpoint   (8) — FastAPI GET /candy/ppc/chess/board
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

def _canonical():
    from cure_oracle.ppc_chess import canonical_board
    return canonical_board()


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestPpcChessModule ────────────────────────────────────────────────────────

class TestPpcChessModule:
    """Unit tests for cure_oracle/ppc_chess.py."""

    def test_current_rev_is_14(self):
        from cure_oracle.ppc_chess import CURRENT_REV
        assert CURRENT_REV == 14

    def test_simulate_returns_ppc_sim_result(self):
        from cure_oracle.ppc_chess import PpcSimResult, simulate_board
        assert isinstance(simulate_board(_canonical()), PpcSimResult)

    def test_canonical_board_has_10_pieces(self):
        assert len(_canonical()) == 10

    def test_canonical_board_factions(self):
        from cure_oracle.ppc_chess import Faction
        board = _canonical()
        factions = {p.faction for p in board}
        assert Faction.BABYFACE     in factions
        assert Faction.NIGHT_SAFARI in factions
        assert Faction.THIRD_FOURTH in factions

    def test_phase_opening_at_turn_0(self):
        from cure_oracle.ppc_chess import BoardPhase, get_board_phase
        assert get_board_phase(0)  == BoardPhase.OPENING
        assert get_board_phase(10) == BoardPhase.OPENING

    def test_phase_midgame_at_turn_15(self):
        from cure_oracle.ppc_chess import BoardPhase, get_board_phase
        assert get_board_phase(15) == BoardPhase.MIDGAME

    def test_phase_endgame_at_turn_40(self):
        from cure_oracle.ppc_chess import BoardPhase, get_board_phase
        assert get_board_phase(40) == BoardPhase.ENDGAME

    def test_bpm_increases_with_phase(self):
        from cure_oracle.ppc_chess import simulate_board
        bpm_open = simulate_board(_canonical(), turn_count=0).bpm
        bpm_end  = simulate_board(_canonical(), turn_count=40).bpm
        assert bpm_end > bpm_open

    def test_fiku_line_for_one_file(self):
        from cure_oracle.ppc_chess import FikuShape, PpcPiece, RoleId, predict_fiku_shape
        # All pieces on file d (file_idx=3)
        pieces = [
            PpcPiece(RoleId.CAMERAMAN_JR, 3, 0),
            PpcPiece(RoleId.NEAR,         3, 2),
            PpcPiece(RoleId.KIRALL,       3, 5),
        ]
        assert predict_fiku_shape(pieces) == FikuShape.LINE

    def test_fiku_triangle_for_three_pieces(self):
        from cure_oracle.ppc_chess import FikuShape, PpcPiece, RoleId, predict_fiku_shape
        pieces = [
            PpcPiece(RoleId.CAMERAMAN_JR, 0, 0),
            PpcPiece(RoleId.NEAR,         7, 0),
            PpcPiece(RoleId.KIRALL,       3, 7),
        ]
        assert predict_fiku_shape(pieces) == FikuShape.TRIANGLE

    def test_fiku_cross_for_four_quadrant_spread(self):
        from cure_oracle.ppc_chess import FikuShape, PpcPiece, RoleId, predict_fiku_shape
        pieces = [
            PpcPiece(RoleId.CAMERAMAN_JR,     0, 0),
            PpcPiece(RoleId.NEAR,             7, 0),
            PpcPiece(RoleId.KIRALL,           0, 7),
            PpcPiece(RoleId.DUPLICATE_KIRALL, 7, 7),
            PpcPiece(RoleId.MELLO_LOVE,       3, 3),
        ]
        assert predict_fiku_shape(pieces) == FikuShape.CROSS

    def test_dance_moves_count_matches_active_pieces(self):
        from cure_oracle.ppc_chess import simulate_board
        result = simulate_board(_canonical())
        active = sum(1 for p in _canonical() if not p.is_captured)
        assert len(result.dance_moves) == active

    def test_kirall_dance_style_is_power(self):
        from cure_oracle.ppc_chess import PpcPiece, RoleId, get_role_dance_move
        dm = get_role_dance_move(RoleId.KIRALL, 120)
        assert dm["style"] == "power"

    def test_mello_love_dance_style_is_breakdance(self):
        from cure_oracle.ppc_chess import RoleId, get_role_dance_move
        dm = get_role_dance_move(RoleId.MELLO_LOVE, 130)
        assert dm["style"] == "breakdance"

    def test_night_safari_mirror_hint_true(self):
        from cure_oracle.ppc_chess import RoleId, get_role_dance_move
        dm = get_role_dance_move(RoleId.SUPER_NINJA, 115)
        assert dm["mirror_hint"] is True

    def test_babyface_mirror_hint_false(self):
        from cure_oracle.ppc_chess import RoleId, get_role_dance_move
        dm = get_role_dance_move(RoleId.HONEY_BUNNY, 90)
        assert dm["mirror_hint"] is False

    def test_tug_of_war_sums_to_100(self):
        from cure_oracle.ppc_chess import simulate_board
        tug = simulate_board(_canonical()).tug_of_war_pct
        total = tug["babyface"] + tug["night_safari"]
        assert abs(total - 100.0) < 0.01

    def test_to_dict_has_expected_keys(self):
        from cure_oracle.ppc_chess import simulate_board
        d = simulate_board(_canonical()).to_dict()
        for key in ("spec_rev", "rev", "phase", "scene", "bpm",
                    "fiku_shape", "fiku_description", "pieces",
                    "faction_scores", "tug_of_war_pct",
                    "dance_moves", "compact_hud", "hdna_params"):
            assert key in d, f"missing key: {key}"

    def test_compact_hud_contains_faction_names(self):
        from cure_oracle.ppc_chess import simulate_board
        hud = simulate_board(_canonical()).compact_hud
        assert "BABYFACE"     in hud
        assert "NIGHT_SAFARI" in hud


# ── TestPpcChessEndpoint ──────────────────────────────────────────────────────

class TestPpcChessEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/ppc/chess/board."""

    def test_board_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_board_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/ppc/chess/board")
        assert resp.status_code in (401, 403, 422)

    def test_board_has_fiku_shape(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert "fiku_shape" in resp.json()

    def test_board_has_dance_moves(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert len(resp.json()["dance_moves"]) > 0

    def test_board_has_tug_of_war(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tug = resp.json()["tug_of_war_pct"]
        assert abs(tug["babyface"] + tug["night_safari"] - 100.0) < 0.01

    def test_board_turn_param_affects_phase(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        r_open = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123", "turn": 0},
        )
        r_end = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={"token": "testtoken123", "turn": 40},
        )
        assert r_open.json()["phase"] == "opening"
        assert r_end.json()["phase"]  == "endgame"

    def test_board_custom_roles(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/chess/board",
            params={
                "token":            "testtoken123",
                "babyface_roles":   "cameraman_jr,near",
                "night_safari_roles": "kirall",
            },
        )
        assert resp.status_code == 200
        pieces = resp.json()["pieces"]
        role_ids = {p["role_id"] for p in pieces}
        assert "cameraman_jr" in role_ids
        assert "kirall"       in role_ids

    def test_version_endpoint_has_ppc_chess(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "ppc_chess" in resp.json().get("endpoint_map", {})
