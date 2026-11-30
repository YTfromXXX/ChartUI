"""tests/backend/test_sonnet_score_public_engine.py — Sonnet Score Public Engine tests.

cure-S1-r47 — B地点第五十画面 (Phase BC / S1) — 24 tests in 2 classes:
  TestSonnetScorePublicModule     (16) — unit tests for sonnet_score_public_engine.py
  TestSonnetScorePublicEndpoint    (8) — FastAPI GET /candy/sonnet/score/public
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

def _session(session_id: str = "s1-test-00"):
    from cure_oracle.sonnet_score_public_engine import default_sonnet_score_public_session
    return default_sonnet_score_public_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestSonnetScorePublicModule ───────────────────────────────────────────────

class TestSonnetScorePublicModule:
    """Unit tests for cure_oracle/sonnet_score_public_engine.py."""

    def test_current_rev_is_47(self):
        from cure_oracle.sonnet_score_public_engine import CURRENT_REV
        assert CURRENT_REV == 47

    def test_s1_milestone_and_spec_rev(self):
        from cure_oracle.sonnet_score_public_engine import S1_MILESTONE, SPEC_REV
        assert S1_MILESTONE == "S1"
        assert SPEC_REV == "cure-S1-r47"

    def test_constants(self):
        from cure_oracle.sonnet_score_public_engine import (
            WATSON_ROOM_GRID, WATSON_ROOM_CELLS, MAX_API_SLOTS_PER_PLAYER,
            GEMINI_CANDY_FLASH_VERSION, AMAGI_WATSON_BONUS, AMAGI_SEED,
            SCORE_EXT_CLASSICAL, SCORE_EXT_IMPROVISED, SCORE_EXT_HYBRID,
            BANNER_MAX_POPUPS,
        )
        assert WATSON_ROOM_GRID == 7
        assert WATSON_ROOM_CELLS == 49
        assert MAX_API_SLOTS_PER_PLAYER == 7
        assert GEMINI_CANDY_FLASH_VERSION == "2.0"
        assert abs(AMAGI_WATSON_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert SCORE_EXT_CLASSICAL == ".cure"
        assert SCORE_EXT_IMPROVISED == ".imp"
        assert SCORE_EXT_HYBRID == ".hyb"
        assert BANNER_MAX_POPUPS == 5

    def test_fiku_mas_all_seven(self):
        from cure_oracle.sonnet_score_public_engine import FikuMas
        assert len(list(FikuMas)) == 7
        values = {f.value for f in FikuMas}
        assert {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"} == values

    def test_fiku_cpu_weight_mountain_highest(self):
        from cure_oracle.sonnet_score_public_engine import FikuMas, _FIKU_CPU_WEIGHT
        assert _FIKU_CPU_WEIGHT[FikuMas.MOUNTAIN] == 2.0
        assert _FIKU_CPU_WEIGHT[FikuMas.LINE] == 1.0
        assert _FIKU_CPU_WEIGHT[FikuMas.KNOT] == 1.6

    def test_score_format_extensions(self):
        from cure_oracle.sonnet_score_public_engine import ScoreFormat, _SCORE_FORMAT_EXT
        assert _SCORE_FORMAT_EXT[ScoreFormat.CLASSICAL] == ".cure"
        assert _SCORE_FORMAT_EXT[ScoreFormat.IMPROVISED] == ".imp"
        assert _SCORE_FORMAT_EXT[ScoreFormat.HYBRID] == ".hyb"

    def test_add_watson_slot(self):
        from cure_oracle.sonnet_score_public_engine import (
            SonnetScorePublicSession, FikuMas, ApiSlotType,
        )
        s = SonnetScorePublicSession("slot-test")
        slot = s.add_watson_slot(FikuMas.MOUNTAIN, ApiSlotType.SONNET_SCORE,
                                 "P1", {"role": "CEO"})
        assert slot.fiku_mas == FikuMas.MOUNTAIN
        assert slot.cpu_weight == 2.0
        assert slot.player_id == "P1"
        assert len(s.watson_slots) == 1

    def test_add_watson_slot_max_limit(self):
        from cure_oracle.sonnet_score_public_engine import (
            SonnetScorePublicSession, FikuMas, ApiSlotType, MAX_API_SLOTS_PER_PLAYER,
        )
        s = SonnetScorePublicSession("max-test")
        fiku_shapes = list(FikuMas)
        for i in range(MAX_API_SLOTS_PER_PLAYER):
            s.add_watson_slot(fiku_shapes[i % len(fiku_shapes)],
                              ApiSlotType.SONNET_SCORE, "P1")
        with pytest.raises(ValueError):
            s.add_watson_slot(FikuMas.LINE, ApiSlotType.SONNET_SCORE, "P1")

    def test_add_gemini_flash_key_with_event(self):
        from cure_oracle.sonnet_score_public_engine import SonnetScorePublicSession
        s = SonnetScorePublicSession("gemini-test")
        key = s.add_gemini_flash_key("P1", benchmark_score=0.95,
                                     event_type="BENCHMARK_COMPLETE")
        assert key.player_id == "P1"
        assert key.benchmark_score == 0.95
        assert key.event_triggered is True
        assert key.event_type == "BENCHMARK_COMPLETE"

    def test_add_gemini_flash_key_no_event(self):
        from cure_oracle.sonnet_score_public_engine import SonnetScorePublicSession
        s = SonnetScorePublicSession("gemini-noevent")
        key = s.add_gemini_flash_key("P2", benchmark_score=0.82, event_type=None)
        assert key.event_triggered is False
        assert key.event_type is None

    def test_trigger_banner_popup(self):
        from cure_oracle.sonnet_score_public_engine import (
            SonnetScorePublicSession, BannerPopupTrigger,
        )
        s = SonnetScorePublicSession("popup-test")
        popup = s.trigger_banner_popup(BannerPopupTrigger.GAME_START,
                                       "Test banner", "OPENING", priority=5)
        assert popup.trigger == BannerPopupTrigger.GAME_START
        assert popup.priority == 5
        assert popup.game_phase == "OPENING"

    def test_record_score_hash_and_extension(self):
        from cure_oracle.sonnet_score_public_engine import (
            SonnetScorePublicSession, ScoreFormat, SmartContractState,
        )
        s = SonnetScorePublicSession("score-test")
        rec = s.record_score("P1", ScoreFormat.CLASSICAL, "Title",
                             "content", SmartContractState.VERIFIED)
        assert rec.extension == ".cure"
        assert rec.contract_state == SmartContractState.VERIFIED
        assert len(rec.content_hash) == 16
        assert rec.block_height > 1968

    def test_default_session_seven_watson_slots(self):
        s = _session()
        assert len(s.watson_slots) == 7
        fiku_shapes = {sl.fiku_mas.value for sl in s.watson_slots}
        assert {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"} == fiku_shapes

    def test_default_session_gemini_and_banners(self):
        s = _session()
        assert len(s.gemini_flash_keys) == 3
        assert len(s.banner_popups) == 3
        # Gemini: 2 events triggered, 1 not
        events = [k for k in s.gemini_flash_keys if k.event_triggered]
        assert len(events) == 2

    def test_default_session_scores_and_result(self):
        s = _session()
        assert len(s.score_records) == 3
        exts = {r.extension for r in s.score_records}
        assert exts == {".cure", ".imp", ".hyb"}
        verified = [r for r in s.score_records
                    if r.contract_state.value == "VERIFIED"]
        assert len(verified) == 1

        result = s.results[0]
        assert result.s1_milestone == "S1"
        assert result.total_watson_slots == 7
        assert abs(result.total_cpu_weight - 10.0) < 1e-6
        assert abs(result.amagi_bonus - 0.820) < 1e-9

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "watson_slots", "gemini_flash_keys",
                    "banner_popups", "score_records", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 47
        assert d["s1_milestone"] == "S1"


# ── TestSonnetScorePublicEndpoint ─────────────────────────────────────────────

class TestSonnetScorePublicEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/sonnet/score/public."""

    def test_sonnet_score_public_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_sonnet_score_public_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/score/public")
        assert resp.status_code in (401, 403, 422)

    def test_s1_milestone_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 47
        assert data.get("spec_rev") == "cure-S1-r47"

    def test_seven_watson_slots_all_fiku(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        slots = resp.json().get("watson_slots", [])
        assert len(slots) == 7
        fiku_shapes = {s["fiku_mas"] for s in slots}
        assert {"LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"} == fiku_shapes

    def test_gemini_flash_keys_with_benchmark(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        keys = resp.json().get("gemini_flash_keys", [])
        assert len(keys) == 3
        for k in keys:
            assert k["api_version"] == "2.0"
            assert 0.0 <= k["benchmark_score"] <= 1.0
        event_keys = [k for k in keys if k["event_triggered"]]
        assert len(event_keys) == 2

    def test_score_records_three_extensions(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        scores = resp.json().get("score_records", [])
        assert len(scores) == 3
        exts = {r["extension"] for r in scores}
        assert exts == {".cure", ".imp", ".hyb"}
        states = {r["contract_state"] for r in scores}
        assert "VERIFIED" in states
        assert "SIGNED" in states
        assert "DRAFT" in states

    def test_result_s1_cpu_weight_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/public",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        r = results[0]
        assert r["s1_milestone"] == "S1"
        assert r["total_watson_slots"] == 7
        assert abs(r["total_cpu_weight"] - 10.0) < 1e-3
        assert abs(r["amagi_bonus"] - 0.820) < 1e-3
        assert r["verified_scores"] == 1

    def test_version_endpoint_has_sonnet_score_public(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "sonnet_score_public" in resp.json().get("endpoint_map", {})
