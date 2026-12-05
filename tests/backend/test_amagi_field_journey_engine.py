"""tests/backend/test_amagi_field_journey_engine.py — Amagi Field Journey Engine tests.

cure-{era}-r33 — B地点第三十六画面 (Phase AO) — 24 tests in 2 classes:
  TestAmagiFieldJourneyModule     (16) — unit tests for amagi_field_journey_engine.py
  TestAmagiFieldJourneyEndpoint    (8) — FastAPI GET /candy/amagi/journey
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

def _session(session_id: str = "journey-test-00"):
    from cure_oracle.amagi_field_journey_engine import default_amagi_field_journey_session
    return default_amagi_field_journey_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestAmagiFieldJourneyModule ───────────────────────────────────────────────

class TestAmagiFieldJourneyModule:
    """Unit tests for cure_oracle/amagi_field_journey_engine.py."""

    def test_current_rev_is_33(self):
        from cure_oracle.amagi_field_journey_engine import CURRENT_REV
        assert CURRENT_REV == 33

    def test_constants(self):
        from cure_oracle.amagi_field_journey_engine import (
            AMAGI_ALTITUDE, AMAGI_GRID_SIZE, AMAGI_SEED,
            MAX_PLAYERS, S4_Q_MIN, DRAW_SYMPHONY_THRESHOLD,
        )
        assert AMAGI_ALTITUDE == 820
        assert AMAGI_GRID_SIZE == 21
        assert AMAGI_SEED == 1968
        assert MAX_PLAYERS == 80
        assert abs(S4_Q_MIN - 0.75) < 1e-9
        assert abs(DRAW_SYMPHONY_THRESHOLD - 0.35) < 1e-9

    def test_device_type_values(self):
        from cure_oracle.amagi_field_journey_engine import DeviceType
        values = {d.value for d in DeviceType}
        assert "WHITEPAPER_A" in values
        assert "WHITEPAPER_B" in values
        assert "POWERPOINT_A" in values
        assert "POWERPOINT_B" in values

    def test_journey_stage_values(self):
        from cure_oracle.amagi_field_journey_engine import JourneyStage
        values = {j.value for j in JourneyStage}
        assert "IBM_QUANTUM_CAMPAIGN" in values
        assert "AMAGI_APPROACH" in values
        assert "AMAGI_CAMP" in values
        assert "SHITEN_PATH" in values
        assert "FOUR_KINGS_GATE" in values

    def test_dialog_flag_amagi_tease_text(self):
        from cure_oracle.amagi_field_journey_engine import DIALOG_TEXT, DialogFlag
        text = DIALOG_TEXT[DialogFlag.AMAGI_TEASE]
        assert "天城越え" in text
        assert "数学者" in text

    def test_dialog_flag_paradise_beyond_text(self):
        from cure_oracle.amagi_field_journey_engine import DIALOG_TEXT, DialogFlag
        text = DIALOG_TEXT[DialogFlag.PARADISE_BEYOND]
        assert "S4" in text
        assert "桃源郷" in text

    def test_select_device(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, DeviceType, DeviceIssuer,
        )
        s = AmagiFieldJourneySession(session_id="device-test")
        card = s.select_device(DeviceType.WHITEPAPER_A, DeviceIssuer.DOCTOR)
        assert card.device_type == DeviceType.WHITEPAPER_A
        assert card.issued_by == DeviceIssuer.DOCTOR
        assert len(s.devices) == 1

    def test_advance_stage(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, JourneyStage, DialogFlag,
        )
        s = AmagiFieldJourneySession(session_id="stage-test")
        rec = s.advance_stage(
            JourneyStage.AMAGI_APPROACH,
            [DialogFlag.AMAGI_TEASE],
            field_bonus=0.0,
        )
        assert rec.stage == JourneyStage.AMAGI_APPROACH
        assert DialogFlag.AMAGI_TEASE in rec.dialog_flags
        assert s.current_stage == JourneyStage.AMAGI_APPROACH
        assert "天城越え" in rec.dialog_texts[0]

    def test_approach_four_kings_s4_decisive(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, MenteSlot,
        )
        s = AmagiFieldJourneySession(session_id="s4-test")
        rec = s.approach_four_kings(MenteSlot.S4, q_value=0.82)
        assert rec.slot == MenteSlot.S4
        assert rec.is_decisive is True

    def test_approach_four_kings_s1_not_decisive(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, MenteSlot,
        )
        s = AmagiFieldJourneySession(session_id="s1-test")
        rec = s.approach_four_kings(MenteSlot.S1, q_value=0.20)
        assert rec.is_decisive is False

    def test_soccer_draw_symphony_auto_trigger(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, SoccerMode,
        )
        s = AmagiFieldJourneySession(session_id="soccer-test")
        rec = s.activate_soccer_mode(
            SoccerMode.DRAW_SYMPHONY,
            home_prob=0.35, away_prob=0.25, draw_prob=0.40, bpm=115,
        )
        assert rec.is_draw_symphony is True
        assert abs(rec.draw_prob - 0.40) < 1e-9
        assert abs(rec.home_prob - 0.35) < 1e-9

    def test_soccer_home_attack_no_draw_symphony(self):
        from cure_oracle.amagi_field_journey_engine import (
            AmagiFieldJourneySession, SoccerMode,
        )
        s = AmagiFieldJourneySession(session_id="home-test")
        rec = s.activate_soccer_mode(
            SoccerMode.HOME_ATTACK,
            home_prob=0.65, away_prob=0.20, draw_prob=0.15, bpm=90,
        )
        assert rec.is_draw_symphony is False

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_devices"] == 1
        assert summary["stages_advanced"] == 3
        assert summary["four_kings_total"] == 4
        assert summary["four_kings_decisive"] == 1   # S4 q=0.82
        assert summary["soccer_modes"] == 1
        assert summary["draw_symphony_activations"] == 1
        assert summary["current_stage"] == "SHITEN_PATH"
        assert summary["amagi_altitude"] == 820
        assert summary["amagi_seed"] == 1968

    def test_four_kings_s1_to_s4_all_present(self):
        s = _session()
        slots = [k.slot.value for k in s.four_kings]
        assert "S1" in slots
        assert "S2" in slots
        assert "S3" in slots
        assert "S4" in slots

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick", "current_stage",
                    "session_summary", "devices", "journey_records",
                    "four_kings", "soccer_records", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 33


# ── TestAmagiFieldJourneyEndpoint ─────────────────────────────────────────────

class TestAmagiFieldJourneyEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/amagi/journey."""

    def test_journey_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_journey_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/amagi/journey")
        assert resp.status_code in (401, 403, 422)

    def test_journey_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_devices"] == 1
        assert summary["stages_advanced"] == 3
        assert summary["four_kings_total"] == 4
        assert summary["four_kings_decisive"] == 1
        assert summary["draw_symphony_activations"] == 1
        assert summary["amagi_altitude"] == 820
        assert summary["amagi_seed"] == 1968

    def test_amagi_tease_dialog_in_journey(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        records = resp.json().get("journey_records", [])
        all_flags = [f for r in records for f in r["dialog_flags"]]
        assert "AMAGI_TEASE" in all_flags
        # 煽りテキストが含まれているか確認
        all_texts = [t for r in records for t in r["dialog_texts"]]
        assert any("天城越え" in t for t in all_texts)

    def test_four_kings_s4_decisive(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        kings = resp.json().get("four_kings", [])
        s4 = [k for k in kings if k["slot"] == "S4"]
        assert len(s4) == 1
        assert s4[0]["is_decisive"] is True
        assert s4[0]["q_value"] >= 0.75

    def test_draw_symphony_soccer_record(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        soccer = resp.json().get("soccer_records", [])
        assert len(soccer) == 1
        assert soccer[0]["mode"] == "DRAW_SYMPHONY"
        assert soccer[0]["is_draw_symphony"] is True
        assert abs(soccer[0]["home_prob"] - 0.35) < 1e-4
        assert abs(soccer[0]["draw_prob"] - 0.40) < 1e-4

    def test_whitepaper_a_device_issued(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/amagi/journey",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        devices = resp.json().get("devices", [])
        assert len(devices) == 1
        assert devices[0]["device_type"] == "WHITEPAPER_A"
        assert devices[0]["issued_by"] == "DOCTOR"

    def test_version_endpoint_has_amagi_journey(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "amagi_journey" in resp.json().get("endpoint_map", {})
