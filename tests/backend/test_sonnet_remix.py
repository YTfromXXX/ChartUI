"""Tests for SonnetRemix and POST /api/v1/qpu/candy/sonnet/remix."""

import json
import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cure_oracle.sonnet_remix import (
    BmiState,
    RemixLayer,
    compute_remix,
    VALID_STYLES,
    _tempo_modifier,
    _accel_zone,
    _spiral_drive,
)
from cure_oracle.sonnet_score import SonnetScore
from cure_oracle.qpu_router import router

_TEST_OP_TOKEN = "remix-test-operator-3c8f"
os.environ["CURE_API_TOKENS"] = json.dumps({_TEST_OP_TOKEN: "operator"})

app = FastAPI()
app.include_router(router)
client = TestClient(app)
_AUTH = {"Authorization": f"Bearer {_TEST_OP_TOKEN}"}


# ── BmiState tests ────────────────────────────────────────────────────────────

class TestBmiState:
    def test_default_is_half(self):
        b = BmiState.default()
        assert b.focus == b.calm == b.energy == 0.5

    def test_valid_construction(self):
        b = BmiState(focus=0.8, calm=0.2, energy=1.0)
        assert b.focus == 0.8

    def test_out_of_range_raises(self):
        with pytest.raises(ValueError):
            BmiState(focus=1.5)

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            BmiState(calm=-0.1)


# ── _tempo_modifier tests ─────────────────────────────────────────────────────

class TestTempoModifier:
    def test_full_calm_is_1(self):
        assert _tempo_modifier(1.0) == 1.0

    def test_zero_calm_is_1_3(self):
        assert abs(_tempo_modifier(0.0) - 1.3) < 0.001

    def test_half_calm_is_mid(self):
        m = _tempo_modifier(0.5)
        assert 1.0 < m < 1.3


# ── _accel_zone tests ─────────────────────────────────────────────────────────

class TestAccelZone:
    def test_mente_achieved_is_hyper(self):
        zone, rate = _accel_zone(100, True)
        assert zone == "hyper"
        assert rate == 3.14

    def test_high_ascent_is_boost(self):
        zone, rate = _accel_zone(80, False)
        assert zone == "boost"
        assert rate == 2.0

    def test_mid_ascent_is_normal_plus(self):
        zone, rate = _accel_zone(50, False)
        assert zone == "normal"
        assert rate == 1.5

    def test_low_ascent_is_normal(self):
        zone, rate = _accel_zone(20, False)
        assert zone == "normal"
        assert rate == 1.0


# ── compute_remix unit tests ──────────────────────────────────────────────────

class TestComputeRemix:
    def _score(self):
        return SonnetScore().compute_offline(["LINE"], mode="local")

    def test_returns_remix_layer(self):
        score = self._score()
        remix = compute_remix(score)
        assert isinstance(remix, RemixLayer)

    def test_default_bmi_instruments(self):
        score = self._score()
        remix = compute_remix(score)
        assert len(remix.instrument_set) >= 1

    def test_all_styles_produce_instruments(self):
        score = self._score()
        for style in VALID_STYLES:
            remix = compute_remix(score, remix_style=style)
            assert len(remix.instrument_set) >= 1, f"empty for {style}"

    def test_invalid_style_raises(self):
        score = self._score()
        with pytest.raises(ValueError, match="remix_style"):
            compute_remix(score, remix_style="jazz")

    def test_layer_intensity_from_energy(self):
        score = self._score()
        bmi = BmiState(focus=0.5, calm=0.5, energy=0.9)
        remix = compute_remix(score, bmi=bmi)
        assert abs(remix.layer_intensity - 0.9) < 0.01

    def test_tempo_modifier_from_calm(self):
        score = self._score()
        bmi = BmiState(focus=0.5, calm=0.0, energy=0.5)
        remix = compute_remix(score, bmi=bmi)
        assert abs(remix.tempo_modifier - 1.3) < 0.001

    def test_accel_zone_present(self):
        score = self._score()
        remix = compute_remix(score)
        assert remix.accel_zone in ("normal", "boost", "hyper")

    def test_accel_rate_positive(self):
        score = self._score()
        remix = compute_remix(score)
        assert remix.accel_rate > 0

    def test_spiral_drive_in_range(self):
        score = self._score()
        remix = compute_remix(score)
        assert 0.0 <= remix.spiral_drive <= 1.0

    def test_loop_signature_valid(self):
        score = self._score()
        remix = compute_remix(score)
        assert "/" in remix.loop_signature

    def test_bmi_influence_text(self):
        score = self._score()
        bmi = BmiState(focus=0.9, calm=0.1, energy=0.9)
        remix = compute_remix(score, bmi=bmi)
        assert len(remix.bmi_influence) > 0

    def test_candy_burst_on_mente_achieved(self):
        # Force mente_achieved by using many cube shapes
        from cure_oracle.sonnet_score import SonnetScoreResult
        score = self._score()
        # Patch mente_achieved
        score.mente_achieved = True
        remix = compute_remix(score)
        assert remix.candy_burst is True

    def test_candy_burst_false_normally(self):
        score = self._score()
        score.mente_achieved = False
        remix = compute_remix(score)
        assert remix.candy_burst is False

    def test_remix_id_is_unique(self):
        score = self._score()
        r1 = compute_remix(score)
        r2 = compute_remix(score)
        assert r1.remix_id != r2.remix_id


# ── POST /api/v1/qpu/candy/sonnet/remix endpoint tests ───────────────────────

class TestSonnetRemixEndpoint:
    @pytest.fixture(autouse=True)
    def _set_tokens(self, monkeypatch):
        monkeypatch.setenv("CURE_API_TOKENS", json.dumps({_TEST_OP_TOKEN: "operator"}))

    def _post(self, shapes, bmi_state=None, remix_style="orchestral",
              mode="local", round_num=1, bars=4):
        body = {
            "shapes": shapes, "mode": mode,
            "round_num": round_num, "bars": bars,
            "remix_style": remix_style,
        }
        if bmi_state:
            body["bmi_state"] = bmi_state
        return client.post("/api/v1/qpu/candy/sonnet/remix", json=body, headers=_AUTH)

    def test_returns_200(self):
        assert self._post(["LINE"]).status_code == 200

    def test_has_remix_field(self):
        data = self._post(["LINE"]).json()
        assert "remix" in data

    def test_remix_has_accel_zone(self):
        data = self._post(["LINE"]).json()
        assert data["remix"]["accel_zone"] in ("normal", "boost", "hyper")

    def test_remix_has_instrument_set(self):
        data = self._post(["LINE"]).json()
        assert isinstance(data["remix"]["instrument_set"], list)
        assert len(data["remix"]["instrument_set"]) >= 1

    def test_bmi_state_affects_tempo_modifier(self):
        d_excited = self._post(["LINE"], bmi_state={"focus":0.5,"calm":0.0,"energy":0.5}).json()
        d_calm    = self._post(["LINE"], bmi_state={"focus":0.5,"calm":1.0,"energy":0.5}).json()
        assert d_excited["remix"]["tempo_modifier"] > d_calm["remix"]["tempo_modifier"]

    def test_bmi_energy_affects_layer_intensity(self):
        d_high = self._post(["LINE"], bmi_state={"focus":0.5,"calm":0.5,"energy":0.9}).json()
        d_low  = self._post(["LINE"], bmi_state={"focus":0.5,"calm":0.5,"energy":0.1}).json()
        assert d_high["remix"]["layer_intensity"] > d_low["remix"]["layer_intensity"]

    def test_all_styles_200(self):
        for style in ("orchestral", "electronic", "ambient"):
            r = self._post(["CUBE"], remix_style=style)
            assert r.status_code == 200, f"{style} returned {r.status_code}"

    def test_invalid_style_422(self):
        r = self._post(["LINE"], remix_style="jazz")
        assert r.status_code == 422

    def test_has_score_fields(self):
        data = self._post(["CUBE"]).json()
        for field in ("score_id","bpm","era","key","ascent_rate","observe_receipt"):
            assert field in data, f"missing {field}"

    def test_has_board_1(self):
        data = self._post(["LINE"]).json()
        assert data["board_1"]["cols"] == 4
        assert data["board_1"]["rows"] == 4

    def test_has_board_2(self):
        data = self._post(["LINE"]).json()
        assert data["board_2"]["cols"] == 8
        assert data["board_2"]["rows"] == 4

    def test_candy_burst_bool(self):
        data = self._post(["LINE"]).json()
        assert isinstance(data["remix"]["candy_burst"], bool)

    def test_spiral_drive_in_range(self):
        data = self._post(["LINE"]).json()
        assert 0.0 <= data["remix"]["spiral_drive"] <= 1.0

    def test_no_auth_403(self):
        r = client.post("/api/v1/qpu/candy/sonnet/remix",
                        json={"shapes":["LINE"],"mode":"local"})
        assert r.status_code == 403

    def test_invalid_shape_422(self):
        r = self._post(["PYRAMID"])
        assert r.status_code == 422

    def test_ibm_mode_rejected(self):
        r = self._post(["LINE"], mode="ibm")
        assert r.status_code == 422
