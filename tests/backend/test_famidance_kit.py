"""tests/backend/test_famidance_kit.py — Famidance Kit tests.

cure-{era}-r18 — B地点第二十一画面 (Phase Z) — 24 tests in 2 classes:
  TestFamidanceKitModule     (16) — unit tests for famidance_kit.py
  TestFamidanceKitEndpoint    (8) — FastAPI GET /candy/famidance/kit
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

def _session(session_id: str = "fami-test-00"):
    from cure_oracle.famidance_kit import default_famidance_session
    return default_famidance_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestFamidanceKitModule ────────────────────────────────────────────────────

class TestFamidanceKitModule:
    """Unit tests for cure_oracle/famidance_kit.py."""

    def test_current_rev_is_18(self):
        from cure_oracle.famidance_kit import CURRENT_REV
        assert CURRENT_REV == 18

    def test_bpm_sequence_opening_90(self):
        from cure_oracle.famidance_kit import BPM_OPENING
        assert BPM_OPENING == 90

    def test_bpm_sequence_midgame_115(self):
        from cure_oracle.famidance_kit import BPM_MIDGAME
        assert BPM_MIDGAME == 115

    def test_bpm_sequence_finale_140(self):
        from cure_oracle.famidance_kit import BPM_FINALE
        assert BPM_FINALE == 140

    def test_all_6_dance_styles_exist(self):
        from cure_oracle.famidance_kit import DanceStyle
        for style in ("tutting", "isolation", "flow", "power", "freezing", "breakdance"):
            assert DanceStyle(style) is not None

    def test_role_to_style_kiral_is_power(self):
        from cure_oracle.famidance_kit import DanceStyle, role_to_style
        assert role_to_style("KIRAL") == DanceStyle.POWER

    def test_role_to_style_l_is_tutting(self):
        from cure_oracle.famidance_kit import DanceStyle, role_to_style
        assert role_to_style("L") == DanceStyle.TUTTING

    def test_role_to_style_mello_is_breakdance(self):
        from cure_oracle.famidance_kit import DanceStyle, role_to_style
        assert role_to_style("MELLO") == DanceStyle.BREAKDANCE

    def test_build_anim_hint_scene_trading_bpm_90(self):
        from cure_oracle.famidance_kit import AnimScene, BPM_OPENING, build_anim_hint
        hint = build_anim_hint("L", AnimScene.TRADING)
        assert hint.bpm == BPM_OPENING
        assert hint.scene == AnimScene.TRADING

    def test_build_anim_hint_power_has_mountain_shape(self):
        from cure_oracle.famidance_kit import AnimScene, FikuShape, build_anim_hint
        hint = build_anim_hint("KIRAL", AnimScene.SOCCER)
        assert hint.fiku_shape == FikuShape.MOUNTAIN

    def test_build_dance_move_freezing_is_special(self):
        from cure_oracle.famidance_kit import AnimScene, DanceStyle, build_dance_move
        move = build_dance_move(DanceStyle.FREEZING, AnimScene.SOCCER, 4, is_special=True)
        assert move.is_special is True
        assert move.duration_beats == 4

    def test_hud_5v5_gauge_has_expected_keys(self):
        s = _session()
        gauge = s.hud.get_gauge()
        for key in ("babyface_pct", "nightsafari_pct", "leader",
                    "babyface_count", "nightsafari_count"):
            assert key in gauge, f"missing key: {key}"

    def test_hud_babyface_count_is_5(self):
        s = _session()
        gauge = s.hud.get_gauge()
        assert gauge["babyface_count"] == 5

    def test_hud_advance_phase_opening_to_midgame(self):
        from cure_oracle.famidance_kit import BPM_MIDGAME, HudPhase
        s = _session()
        assert s.hud.phase == HudPhase.OPENING
        new_phase = s.hud.advance_phase()
        assert new_phase == HudPhase.MIDGAME
        assert s.hud.bpm == BPM_MIDGAME

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "hud",
                    "anim_hints", "dance_moves", "bpm_sequence", "kit_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 18
        assert len(d["bpm_sequence"]) == 3

    def test_all_6_styles_in_default_session(self):
        s = _session()
        styles = s.get_all_styles()
        for style in ("tutting", "isolation", "flow", "power", "freezing", "breakdance"):
            assert style in styles, f"missing style: {style}"


# ── TestFamidanceKitEndpoint ──────────────────────────────────────────────────

class TestFamidanceKitEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/famidance/kit."""

    def test_famidance_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_famidance_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/famidance/kit")
        assert resp.status_code in (401, 403, 422)

    def test_famidance_has_hud(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        assert "hud" in resp.json()

    def test_famidance_has_anim_hints(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "anim_hints" in data
        assert len(data["anim_hints"]) > 0

    def test_famidance_bpm_sequence_has_3_phases(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        bpm_seq = resp.json().get("bpm_sequence", [])
        assert len(bpm_seq) == 3
        bpms = [entry["bpm"] for entry in bpm_seq]
        assert 90 in bpms
        assert 115 in bpms
        assert 140 in bpms

    def test_famidance_advance_phase_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123", "advance_phase": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        hud = data.get("hud", {})
        assert hud.get("phase") == "MIDGAME"
        assert hud.get("bpm") == 115

    def test_famidance_dance_moves_has_all_styles(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/famidance/kit",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        moves = resp.json().get("dance_moves", [])
        styles = {m["style"] for m in moves}
        for style in ("tutting", "isolation", "flow", "power", "freezing", "breakdance"):
            assert style in styles, f"missing style: {style}"

    def test_version_endpoint_has_famidance_kit(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "famidance_kit" in resp.json().get("endpoint_map", {})
