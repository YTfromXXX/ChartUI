"""tests/backend/test_amagi_bpm_scene.py — Amagi BPM Scene Engine tests.

cure-{era}-r25 — B地点第二十八画面 (Phase AG) — 24 tests in 2 classes:
  TestAmagiBpmSceneModule     (16) — unit tests for amagi_bpm_scene.py
  TestAmagiBpmSceneEndpoint    (8) — FastAPI GET /candy/amagi/bpm-scene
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

def _session(session_id: str = "bpm-test-00"):
    from cure_oracle.amagi_bpm_scene import default_bpm_scene_session
    return default_bpm_scene_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiBpmSceneModule ───────────────────────────────────────────────────

class TestAmagiBpmSceneModule:
    """Unit tests for cure_oracle/amagi_bpm_scene.py."""

    def test_current_rev_is_25(self):
        from cure_oracle.amagi_bpm_scene import CURRENT_REV
        assert CURRENT_REV == 25

    def test_bpm_amagi_is_820(self):
        from cure_oracle.amagi_bpm_scene import BPM_AMAGI
        assert BPM_AMAGI == 820

    def test_bpm_scale(self):
        from cure_oracle.amagi_bpm_scene import BPM_OPENING, BPM_MIDGAME, BPM_ENDGAME
        assert BPM_OPENING == 90
        assert BPM_MIDGAME == 115
        assert BPM_ENDGAME == 140

    def test_subgrid_dimensions(self):
        from cure_oracle.amagi_bpm_scene import SUBGRID_COLS, SUBGRID_ROWS
        assert SUBGRID_COLS == 20
        assert SUBGRID_ROWS == 32

    def test_amagi_bonus(self):
        from cure_oracle.amagi_bpm_scene import AMAGI_BONUS
        assert abs(AMAGI_BONUS - 0.820) < 1e-9

    def test_board_phase_values(self):
        from cure_oracle.amagi_bpm_scene import BoardPhase
        values = {p.value for p in BoardPhase}
        assert values == {"OPENING", "MIDGAME", "ENDGAME", "AMAGI"}

    def test_anim_scene_values(self):
        from cure_oracle.amagi_bpm_scene import AnimScene
        assert AnimScene.TRADING.value == "trading"
        assert AnimScene.SOCCER.value == "soccer"
        assert AnimScene.LIVE.value == "live"

    def test_dance_style_all_six(self):
        from cure_oracle.amagi_bpm_scene import DanceStyle
        values = {s.value for s in DanceStyle}
        assert values == {"tutting", "isolation", "flow", "power", "freezing", "breakdance"}

    def test_phase_bpm_mapping(self):
        from cure_oracle.amagi_bpm_scene import _PHASE_BPM, BoardPhase
        assert _PHASE_BPM[BoardPhase.OPENING] == 90
        assert _PHASE_BPM[BoardPhase.MIDGAME] == 115
        assert _PHASE_BPM[BoardPhase.ENDGAME] == 140
        assert _PHASE_BPM[BoardPhase.AMAGI]   == 820

    def test_phase_scene_mapping(self):
        from cure_oracle.amagi_bpm_scene import _PHASE_SCENE, BoardPhase, AnimScene
        assert _PHASE_SCENE[BoardPhase.OPENING] == AnimScene.TRADING
        assert _PHASE_SCENE[BoardPhase.MIDGAME] == AnimScene.SOCCER
        assert _PHASE_SCENE[BoardPhase.ENDGAME] == AnimScene.LIVE
        assert _PHASE_SCENE[BoardPhase.AMAGI]   == AnimScene.LIVE

    def test_set_phase_updates_bpm(self):
        from cure_oracle.amagi_bpm_scene import AmagiBpmSceneSession, BoardPhase
        s = AmagiBpmSceneSession(session_id="phase-test")
        s.set_phase(BoardPhase.AMAGI)
        assert s.bpm == 820
        assert s.board_phase == BoardPhase.AMAGI

    def test_subgrid_cell_out_of_range_raises(self):
        from cure_oracle.amagi_bpm_scene import SubgridCell, BoardPhase
        with pytest.raises(ValueError):
            SubgridCell(col=20, row=0, board_phase=BoardPhase.OPENING)
        with pytest.raises(ValueError):
            SubgridCell(col=0, row=32, board_phase=BoardPhase.MIDGAME)

    def test_default_session_subgrid_size(self):
        s = _session()
        assert len(s.subgrid) == 20 * 32

    def test_default_session_amagi_bpm_moves(self):
        from cure_oracle.amagi_bpm_scene import BPM_AMAGI
        s = _session()
        amagi_moves = [m for m in s.dance_moves if m.bpm == BPM_AMAGI]
        assert len(amagi_moves) >= 2

    def test_default_session_all_dance_styles_present(self):
        from cure_oracle.amagi_bpm_scene import DanceStyle
        s = _session()
        styles = {m.style for m in s.dance_moves}
        assert DanceStyle.TUTTING    in styles
        assert DanceStyle.ISOLATION  in styles
        assert DanceStyle.FLOW       in styles
        assert DanceStyle.POWER      in styles
        assert DanceStyle.FREEZING   in styles
        assert DanceStyle.BREAKDANCE in styles

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "phase_records",
                    "dance_moves", "subgrid_sample", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 25


# ── TestAmagiBpmSceneEndpoint ─────────────────────────────────────────────────

class TestAmagiBpmSceneEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/bpm-scene."""

    def test_bpm_scene_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_bpm_scene_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/bpm-scene")
        assert resp.status_code in (401, 403, 422)

    def test_bpm_scene_summary_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary.get("subgrid_cols") == 20
        assert summary.get("subgrid_rows") == 32
        assert summary.get("subgrid_cells") == 640
        assert summary.get("current_bpm") == 820
        assert summary.get("amagi_bonus") == 0.820

    def test_bpm_scale_in_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        bpm_scale = resp.json()["session_summary"]["bpm_scale"]
        assert bpm_scale["opening"] == 90
        assert bpm_scale["midgame"] == 115
        assert bpm_scale["endgame"] == 140
        assert bpm_scale["amagi"]   == 820

    def test_dance_moves_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        moves = resp.json().get("dance_moves", [])
        assert len(moves) >= 10
        styles = {m["style"] for m in moves}
        assert "breakdance" in styles
        assert "tutting" in styles

    def test_phase_filter_amagi(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123", "phase_filter": "AMAGI"},
        )
        assert resp.status_code == 200
        moves = resp.json().get("dance_moves", [])
        for m in moves:
            assert m["phase"] == "AMAGI"
            assert m["bpm"] == 820

    def test_phase_records(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/bpm-scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("phase_records", [])
        phases = [r["phase"] for r in records]
        assert "OPENING" in phases
        assert "MIDGAME" in phases
        assert "ENDGAME" in phases
        assert "AMAGI"   in phases

    def test_version_endpoint_has_amagi_bpm_scene(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_bpm_scene" in resp.json().get("endpoint_map", {})
