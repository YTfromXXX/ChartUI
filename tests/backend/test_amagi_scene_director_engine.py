"""tests/backend/test_amagi_scene_director_engine.py — Amagi Scene Director Engine tests.

cure-{era}-r43 — B地点第四十六画面 (Phase AY) — 24 tests in 2 classes:
  TestAmagiSceneDirectorModule     (16) — unit tests for amagi_scene_director_engine.py
  TestAmagiSceneDirectorEndpoint    (8) — FastAPI GET /candy/amagi/scene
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

def _session(session_id: str = "scene-test-00"):
    from cure_oracle.amagi_scene_director_engine import default_amagi_scene_director_session
    return default_amagi_scene_director_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiSceneDirectorModule ──────────────────────────────────────────────

class TestAmagiSceneDirectorModule:
    """Unit tests for cure_oracle/amagi_scene_director_engine.py."""

    def test_current_rev_is_43(self):
        from cure_oracle.amagi_scene_director_engine import CURRENT_REV
        assert CURRENT_REV == 43

    def test_constants(self):
        from cure_oracle.amagi_scene_director_engine import (
            SCENE_BPM_TRADING, SCENE_BPM_SOCCER, SCENE_BPM_LIVE,
            AMAGI_SCENE_BONUS, AMAGI_SEED, GRID_SIZE, HUD_TEAM_SIZE,
        )
        assert SCENE_BPM_TRADING == 90
        assert SCENE_BPM_SOCCER == 115
        assert SCENE_BPM_LIVE == 140
        assert abs(AMAGI_SCENE_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert GRID_SIZE == 21
        assert HUD_TEAM_SIZE == 5

    def test_anim_scene_values(self):
        from cure_oracle.amagi_scene_director_engine import AnimScene
        values = {s.value for s in AnimScene}
        assert "trading" in values
        assert "soccer" in values
        assert "live" in values

    def test_dance_style_all_six(self):
        from cure_oracle.amagi_scene_director_engine import DanceStyle
        values = {s.value for s in DanceStyle}
        assert len(values) == 6
        for name in ("TUTTING", "ISOLATION", "FLOW", "POWER", "FREEZING", "BREAKDANCE"):
            assert name in values

    def test_scene_phase_map(self):
        from cure_oracle.amagi_scene_director_engine import (
            AnimScene, ScenePhase, _SCENE_PHASE_MAP,
        )
        assert _SCENE_PHASE_MAP[AnimScene.TRADING] == ScenePhase.OPENING
        assert _SCENE_PHASE_MAP[AnimScene.SOCCER]  == ScenePhase.MIDGAME
        assert _SCENE_PHASE_MAP[AnimScene.LIVE]    == ScenePhase.ENDGAME

    def test_scene_bpm_map(self):
        from cure_oracle.amagi_scene_director_engine import (
            AnimScene, _SCENE_BPM_MAP,
            SCENE_BPM_TRADING, SCENE_BPM_SOCCER, SCENE_BPM_LIVE,
        )
        assert _SCENE_BPM_MAP[AnimScene.TRADING] == SCENE_BPM_TRADING
        assert _SCENE_BPM_MAP[AnimScene.SOCCER]  == SCENE_BPM_SOCCER
        assert _SCENE_BPM_MAP[AnimScene.LIVE]    == SCENE_BPM_LIVE

    def test_direct_scene_entry(self):
        from cure_oracle.amagi_scene_director_engine import (
            AmagiSceneDirectorSession, AnimScene, DanceStyle, TeamSide, ScenePhase,
        )
        s = AmagiSceneDirectorSession("dir-test")
        entry = s.direct_scene(AnimScene.TRADING, DanceStyle.TUTTING, TeamSide.BABYFACE)
        assert entry.scene == AnimScene.TRADING
        assert entry.dance_style == DanceStyle.TUTTING
        assert entry.team_side == TeamSide.BABYFACE
        assert entry.board_phase == ScenePhase.OPENING
        assert entry.bpm == 90
        assert len(s.entries) == 1

    def test_issue_hdna_bpm(self):
        from cure_oracle.amagi_scene_director_engine import (
            AmagiSceneDirectorSession, AnimScene, ScenePhase,
        )
        s = AmagiSceneDirectorSession("hdna-test")
        rec = s.issue_hdna(AnimScene.SOCCER)
        assert rec.bpm == 115
        assert rec.scene == AnimScene.SOCCER
        assert rec.board_phase == ScenePhase.MIDGAME
        assert len(s.hdna_records) == 1

    def test_update_hud_tension(self):
        from cure_oracle.amagi_scene_director_engine import (
            AmagiSceneDirectorSession, ScenePhase,
        )
        s = AmagiSceneDirectorSession("hud-test")
        snap = s.update_hud(3, 2, ScenePhase.OPENING)
        # tension = 3/(3+2) = 0.6
        assert abs(snap.tension - 0.6) < 1e-4
        assert snap.babyface_score == 3
        assert snap.nightsafari_score == 2
        assert len(s.hud_snapshots) == 1

    def test_compute_scene_result(self):
        from cure_oracle.amagi_scene_director_engine import (
            AmagiSceneDirectorSession, AnimScene, DanceStyle, TeamSide,
            AMAGI_SCENE_BONUS,
        )
        s = AmagiSceneDirectorSession("result-test")
        s.direct_scene(AnimScene.TRADING, DanceStyle.FLOW, TeamSide.BABYFACE)
        s.direct_scene(AnimScene.LIVE, DanceStyle.POWER, TeamSide.NIGHTSAFARI)
        s.issue_hdna(AnimScene.SOCCER)
        result = s.compute_scene_result()
        assert result.total_entries == 2
        assert result.hdna_issued == 1
        assert result.bpm_range == (90, 140)
        assert abs(result.amagi_bonus - AMAGI_SCENE_BONUS) < 1e-9

    def test_default_session_six_entries(self):
        s = _session()
        assert len(s.entries) == 6

    def test_default_session_all_three_scenes(self):
        s = _session()
        scenes = {e.scene.value for e in s.entries}
        assert {"trading", "soccer", "live"} == scenes

    def test_default_session_hdna_three_records(self):
        s = _session()
        assert len(s.hdna_records) == 3
        bpms = {r.bpm for r in s.hdna_records}
        assert bpms == {90, 115, 140}

    def test_default_session_hud_snapshots(self):
        s = _session()
        assert len(s.hud_snapshots) == 3
        phases = {h.board_phase.value for h in s.hud_snapshots}
        assert {"OPENING", "MIDGAME", "ENDGAME"} == phases

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_entries"] == 6
        assert summary["hdna_issued"] == 3
        assert summary["hud_snapshots"] == 3
        assert abs(summary["amagi_scene_bonus"] - 0.820) < 1e-9
        assert summary["amagi_seed"] == 1968
        assert summary["grid_size"] == 21
        assert summary["hud_team_size"] == 5
        assert summary["scene_bpm_trading"] == 90
        assert summary["scene_bpm_soccer"] == 115
        assert summary["scene_bpm_live"] == 140

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "entries", "hdna_records",
                    "hud_snapshots", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 43


# ── TestAmagiSceneDirectorEndpoint ────────────────────────────────────────────

class TestAmagiSceneDirectorEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/scene."""

    def test_amagi_scene_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_amagi_scene_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/scene")
        assert resp.status_code in (401, 403, 422)

    def test_amagi_scene_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_entries"] == 6
        assert summary["hdna_issued"] == 3
        assert summary["hud_snapshots"] == 3
        assert abs(summary["amagi_scene_bonus"] - 0.820) < 1e-9

    def test_six_entries_all_scenes(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        entries = resp.json().get("entries", [])
        assert len(entries) == 6
        scenes = {e["scene"] for e in entries}
        assert {"trading", "soccer", "live"} == scenes

    def test_hdna_three_bpm_values(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        hdna = resp.json().get("hdna_records", [])
        assert len(hdna) == 3
        bpms = {r["bpm"] for r in hdna}
        assert bpms == {90, 115, 140}

    def test_hud_three_phases(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        huds = resp.json().get("hud_snapshots", [])
        assert len(huds) == 3
        phases = {h["board_phase"] for h in huds}
        assert {"OPENING", "MIDGAME", "ENDGAME"} == phases

    def test_result_bpm_range(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/scene",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        assert results[0]["bpm_min"] == 90
        assert results[0]["bpm_max"] == 140
        assert abs(results[0]["amagi_bonus"] - 0.820) < 1e-3

    def test_version_endpoint_has_amagi_scene(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_scene" in resp.json().get("endpoint_map", {})
