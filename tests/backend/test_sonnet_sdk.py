"""Tests for SonnetScoreClient SDK and to_midi_events()."""

import json
import os
from dataclasses import dataclass, field
from typing import Optional
from unittest.mock import MagicMock, patch

import pytest

from cure_oracle.sonnet_sdk import (
    SonnetScoreClient,
    MidiEvent,
    to_midi_events,
    PPQN,
    _REGISTER_CHANNEL,
    _KEY_ROOT,
    _MOTIF_PATTERN,
)

# ── minimal SonnetScoreResult stub ────────────────────────────────────────────

@dataclass
class _StubEvent:
    beat:         float
    duration:     float
    register:     str
    motif:        str
    intensity:    float
    embellishment: Optional[str] = None


@dataclass
class _StubScore:
    bpm:    int   = 120
    key:    str   = "D"
    events: list  = field(default_factory=list)


# ── to_midi_events tests ──────────────────────────────────────────────────────

class TestToMidiEvents:
    def _score_with_event(self, register="甲音", motif="scale_run",
                          beat=1.0, intensity=0.7, embellishment=None):
        score = _StubScore()
        score.events = [_StubEvent(
            beat=beat, duration=1.0, register=register,
            motif=motif, intensity=intensity,
            embellishment=embellishment,
        )]
        return score

    def test_returns_list(self):
        result = to_midi_events(_StubScore())
        assert isinstance(result, list)

    def test_empty_events_gives_no_midi(self):
        result = to_midi_events(_StubScore(events=[]))
        assert result == []

    def test_channel_from_register(self):
        for reg, ch in _REGISTER_CHANNEL.items():
            evs = to_midi_events(self._score_with_event(register=reg, motif="block_chord"))
            assert all(e.channel == ch for e in evs), f"{reg} should map to ch {ch}"

    def test_note_in_valid_range(self):
        evs = to_midi_events(self._score_with_event())
        assert all(0 <= e.note <= 127 for e in evs)

    def test_velocity_positive(self):
        evs = to_midi_events(self._score_with_event(intensity=0.8))
        assert all(e.velocity > 0 for e in evs)

    def test_duration_ticks_positive(self):
        evs = to_midi_events(self._score_with_event())
        assert all(e.duration_ticks > 0 for e in evs)

    def test_sorted_by_tick(self):
        evs = to_midi_events(self._score_with_event())
        ticks = [e.tick for e in evs]
        assert ticks == sorted(ticks)

    def test_scale_run_produces_8_notes(self):
        evs = to_midi_events(self._score_with_event(motif="scale_run"))
        assert len(evs) == 8

    def test_arpeggio_produces_4_notes(self):
        evs = to_midi_events(self._score_with_event(motif="arpeggio"))
        assert len(evs) == 4

    def test_block_chord_produces_3_notes(self):
        evs = to_midi_events(self._score_with_event(motif="block_chord"))
        assert len(evs) == 3

    def test_tremolo_produces_8_notes(self):
        evs = to_midi_events(self._score_with_event(motif="tremolo"))
        assert len(evs) == 8

    def test_staccato_burst_produces_5_notes(self):
        evs = to_midi_events(self._score_with_event(motif="staccato_burst"))
        assert len(evs) == 5

    def test_key_d_root_is_62(self):
        score = _StubScore(key="D", events=[
            _StubEvent(beat=1.0, duration=1.0, register="甲音",
                       motif="block_chord", intensity=0.5)
        ])
        evs = to_midi_events(score)
        # First note of block_chord is root (interval 0)
        assert evs[0].note == 62

    def test_key_c_root_is_60(self):
        score = _StubScore(key="C", events=[
            _StubEvent(beat=1.0, duration=1.0, register="甲音",
                       motif="block_chord", intensity=0.5)
        ])
        evs = to_midi_events(score)
        assert evs[0].note == 60

    def test_chord_split_embellishment_boosts_velocity(self):
        ev_plain = to_midi_events(self._score_with_event(motif="block_chord"))
        ev_emb   = to_midi_events(self._score_with_event(motif="block_chord",
                                                          embellishment="chord_split"))
        assert ev_emb[0].velocity > ev_plain[0].velocity

    def test_grace_notes_reduces_velocity(self):
        ev_plain = to_midi_events(self._score_with_event(motif="block_chord"))
        ev_emb   = to_midi_events(self._score_with_event(motif="block_chord",
                                                          embellishment="grace_notes"))
        assert ev_emb[0].velocity < ev_plain[0].velocity

    def test_multiple_events(self):
        score = _StubScore(events=[
            _StubEvent(1.0, 1.0, "甲音",    "block_chord",    0.7),
            _StubEvent(2.0, 1.0, "呂音",    "arpeggio",       0.5),
            _StubEvent(3.0, 1.0, "大甲音",  "scale_run",      0.9),
        ])
        evs = to_midi_events(score)
        assert len(evs) == 3 + 4 + 8   # block_chord + arpeggio + scale_run


# ── SonnetScoreClient tests ───────────────────────────────────────────────────

class TestSonnetScoreClient:
    def _client(self):
        return SonnetScoreClient(base_url="http://test", token="test-tok")

    def test_constructs(self):
        c = self._client()
        assert c._base == "http://test"

    def test_headers_include_auth(self):
        c = self._client()
        h = c._headers()
        assert "Authorization" in h
        assert h["Authorization"] == "Bearer test-tok"

    def test_headers_no_token(self):
        c = SonnetScoreClient(base_url="http://test")
        h = c._headers()
        assert "Authorization" not in h

    def _mock_post(self, return_data):
        import httpx
        mock_resp = MagicMock()
        mock_resp.json.return_value = return_data
        mock_resp.raise_for_status = MagicMock()
        return patch("httpx.post", return_value=mock_resp)

    def test_compute_calls_correct_path(self):
        c = self._client()
        payload = {"score_id": "abc", "bpm": 120, "era": "baroque"}
        with self._mock_post(payload) as m:
            result = c.compute(["LINE"])
        m.assert_called_once()
        args, kwargs = m.call_args
        assert "/api/v1/qpu/candy/sonnet" in args[0]
        assert result["score_id"] == "abc"

    def test_remix_includes_bmi_state(self):
        c = self._client()
        bmi = {"focus": 0.8, "calm": 0.3, "energy": 0.9}
        payload = {"score_id": "xyz", "remix": {"accel_zone": "boost"}}
        with self._mock_post(payload) as m:
            c.remix(["CUBE"], bmi_state=bmi)
        _, kwargs = m.call_args
        assert kwargs["json"]["bmi_state"] == bmi

    def test_compute_passes_shapes(self):
        c = self._client()
        with self._mock_post({"bpm": 90}) as m:
            c.compute(["CUBE", "LINE"], round_num=3)
        _, kwargs = m.call_args
        assert kwargs["json"]["shapes"] == ["CUBE", "LINE"]
        assert kwargs["json"]["round_num"] == 3

    def test_remix_default_style_is_orchestral(self):
        c = self._client()
        with self._mock_post({"remix": {}}) as m:
            c.remix(["LINE"])
        _, kwargs = m.call_args
        assert kwargs["json"]["remix_style"] == "orchestral"

    def test_compute_no_shots_by_default(self):
        c = self._client()
        with self._mock_post({}) as m:
            c.compute(["LINE"])
        _, kwargs = m.call_args
        assert "shots" not in kwargs["json"]
