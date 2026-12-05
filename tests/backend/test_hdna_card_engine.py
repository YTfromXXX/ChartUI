"""tests/backend/test_hdna_card_engine.py — .hdna Card Engine tests.

cure-{era}-r32 — B地点第三十五画面 (Phase AN) — 24 tests in 2 classes:
  TestHdnaCardEngineModule     (16) — unit tests for hdna_card_engine.py
  TestHdnaCardEngineEndpoint    (8) — FastAPI GET /candy/hdna/cards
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

def _session(session_id: str = "hdna-test-00"):
    from cure_oracle.hdna_card_engine import default_hdna_session
    return default_hdna_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestHdnaCardEngineModule ──────────────────────────────────────────────────

class TestHdnaCardEngineModule:
    """Unit tests for cure_oracle/hdna_card_engine.py."""

    def test_current_rev_is_32(self):
        from cure_oracle.hdna_card_engine import CURRENT_REV
        assert CURRENT_REV == 32

    def test_constants(self):
        from cure_oracle.hdna_card_engine import (
            BPM_OPENING, BPM_MIDGAME, BPM_FINALE, BPM_AMAGI,
        )
        assert BPM_OPENING == 90
        assert BPM_MIDGAME == 115
        assert BPM_FINALE == 140
        assert BPM_AMAGI == 820

    def test_board_phase_values(self):
        from cure_oracle.hdna_card_engine import BoardPhase
        values = {p.value for p in BoardPhase}
        assert "OPENING" in values
        assert "MIDGAME" in values
        assert "FINALE" in values

    def test_anim_scene_values(self):
        from cure_oracle.hdna_card_engine import AnimScene
        assert AnimScene.TRADING.value == "trading"
        assert AnimScene.SOCCER.value == "soccer"
        assert AnimScene.LIVE.value == "live"

    def test_dance_style_values(self):
        from cure_oracle.hdna_card_engine import DanceStyle
        values = {d.value for d in DanceStyle}
        assert "tutting" in values
        assert "isolation" in values
        assert "flow" in values
        assert "power" in values
        assert "freezing" in values
        assert "breakdance" in values

    def test_get_bpm_for_phase(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, BoardPhase, BPM_OPENING, BPM_MIDGAME, BPM_FINALE,
        )
        s = HdnaCardSession(session_id="bpm-test")
        assert s.get_bpm_for_phase(BoardPhase.OPENING) == BPM_OPENING
        assert s.get_bpm_for_phase(BoardPhase.MIDGAME) == BPM_MIDGAME
        assert s.get_bpm_for_phase(BoardPhase.FINALE) == BPM_FINALE

    def test_get_scene_for_phase(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, BoardPhase, AnimScene,
        )
        s = HdnaCardSession(session_id="scene-test")
        assert s.get_scene_for_phase(BoardPhase.OPENING) == AnimScene.TRADING
        assert s.get_scene_for_phase(BoardPhase.MIDGAME) == AnimScene.SOCCER
        assert s.get_scene_for_phase(BoardPhase.FINALE) == AnimScene.LIVE

    def test_issue_card_uses_current_phase_bpm(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, DanceStyle, BoardPhase, BPM_OPENING,
        )
        s = HdnaCardSession(session_id="issue-test")
        assert s.current_phase == BoardPhase.OPENING
        card = s.issue_card("P_CJ", "CAMERAMAN_JR", DanceStyle.TUTTING)
        assert card.bpm == BPM_OPENING
        assert card.anim_scene.value == "trading"

    def test_transition_phase_updates_bpm(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, BoardPhase, BPM_OPENING, BPM_MIDGAME,
        )
        s = HdnaCardSession(session_id="transition-test")
        tr = s.transition_phase(BoardPhase.MIDGAME)
        assert tr.bpm_before == BPM_OPENING
        assert tr.bpm_after == BPM_MIDGAME
        assert s.current_phase == BoardPhase.MIDGAME

    def test_amagi_special_card_bpm_override(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, DanceStyle, HdnaCardType, BPM_AMAGI,
        )
        s = HdnaCardSession(session_id="amagi-card-test")
        card = s.issue_card(
            "Player_N", "N", DanceStyle.TUTTING,
            card_type=HdnaCardType.AMAGI_SPECIAL,
            bpm_override=BPM_AMAGI,
        )
        assert card.bpm == BPM_AMAGI
        assert card.is_amagi() is True
        assert card.card_type == HdnaCardType.AMAGI_SPECIAL

    def test_standard_card_is_not_amagi(self):
        from cure_oracle.hdna_card_engine import (
            HdnaCardSession, DanceStyle,
        )
        s = HdnaCardSession(session_id="std-test")
        card = s.issue_card("P_HB", "HONEY_BUNNY", DanceStyle.FLOW)
        assert card.is_amagi() is False

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_cards"] == 4
        assert summary["phases_transitioned"] == 2
        assert summary["amagi_special_cards"] == 1
        assert summary["executive_cards"] == 0
        assert summary["current_phase"] == "FINALE"
        assert summary["current_bpm"] == 140
        assert summary["bpm_amagi"] == 820

    def test_bpm_scale_ascending(self):
        s = _session()
        cards = s.cards
        # First 2 cards at BPM_OPENING=90, 3rd at BPM_MIDGAME=115, 4th at BPM_AMAGI=820
        assert cards[0].bpm == 90
        assert cards[1].bpm == 90
        assert cards[2].bpm == 115
        assert cards[3].bpm == 820

    def test_dance_styles_match_roles(self):
        s = _session()
        cards = s.cards
        styles = [c.dance_style.value for c in cards]
        assert "tutting" in styles    # CameramanJr / N (BABYFACE leader)
        assert "power" in styles      # Kiral (NIGHTSAFARI)
        assert "flow" in styles       # HoneyBunny (BABYFACE basic)

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "current_phase", "current_bpm",
                    "session_summary", "cards", "transitions", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 32


# ── TestHdnaCardEngineEndpoint ────────────────────────────────────────────────

class TestHdnaCardEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/hdna/cards."""

    def test_hdna_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_hdna_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/hdna/cards")
        assert resp.status_code in (401, 403, 422)

    def test_hdna_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_cards"] == 4
        assert summary["phases_transitioned"] == 2
        assert summary["amagi_special_cards"] == 1
        assert summary["current_phase"] == "FINALE"
        assert summary["current_bpm"] == 140
        assert summary["bpm_amagi"] == 820

    def test_bpm_progression(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        cards = resp.json().get("cards", [])
        bpms = [c["bpm"] for c in cards]
        assert 90 in bpms
        assert 115 in bpms
        assert 820 in bpms

    def test_anim_scenes_all_three(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        cards = resp.json().get("cards", [])
        scenes = {c["anim_scene"] for c in cards}
        assert "trading" in scenes
        assert "soccer" in scenes
        assert "live" in scenes

    def test_dance_styles_present(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        cards = resp.json().get("cards", [])
        styles = {c["dance_style"] for c in cards}
        assert "tutting" in styles
        assert "power" in styles
        assert "flow" in styles

    def test_phase_transitions(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/hdna/cards",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        transitions = resp.json().get("transitions", [])
        assert len(transitions) == 2
        assert transitions[0]["from_phase"] == "OPENING"
        assert transitions[0]["to_phase"] == "MIDGAME"
        assert transitions[0]["bpm_before"] == 90
        assert transitions[0]["bpm_after"] == 115
        assert transitions[1]["from_phase"] == "MIDGAME"
        assert transitions[1]["to_phase"] == "FINALE"

    def test_version_endpoint_has_hdna(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "hdna" in resp.json().get("endpoint_map", {})
