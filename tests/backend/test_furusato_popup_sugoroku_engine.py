"""tests/backend/test_furusato_popup_sugoroku_engine.py — Furusato Popup Sugoroku Engine tests.

cure-S1-r53 — Phase BI — 24 tests in 2 classes:
  TestFurusatoPopupSugorokuModule     (16) — unit tests for furusato_popup_sugoroku_engine.py
  TestFurusatoPopupSugorokuEndpoint    (8) — FastAPI GET /candy/furusato/popup/sugoroku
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

def _session(session_id: str = "furusato-test-00"):
    from cure_oracle.furusato_popup_sugoroku_engine import default_furusato_popup_sugoroku_session
    return default_furusato_popup_sugoroku_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestFurusatoPopupSugorokuModule ───────────────────────────────────────────

class TestFurusatoPopupSugorokuModule:
    """Unit tests for cure_oracle/furusato_popup_sugoroku_engine.py."""

    def test_current_rev_is_53(self):
        from cure_oracle.furusato_popup_sugoroku_engine import CURRENT_REV
        assert CURRENT_REV == 53

    def test_spec_rev_and_s1(self):
        from cure_oracle.furusato_popup_sugoroku_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r53"
        assert S1_MILESTONE == "S1"

    def test_station_constants(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            FURUSATO_STATION_COUNT, BASE_TABS_PER_STATION,
            CITY_TABS_PER_STATION, BANNER_SLOTS_PER_STATION,
            RECOMMEND_PRODUCT_SLOTS, MAGIC_AXIS_BREAK_THRESHOLD,
        )
        assert FURUSATO_STATION_COUNT == 5
        assert BASE_TABS_PER_STATION == 25
        assert CITY_TABS_PER_STATION == 20
        assert BANNER_SLOTS_PER_STATION == 5
        assert RECOMMEND_PRODUCT_SLOTS == 3
        assert MAGIC_AXIS_BREAK_THRESHOLD == 25

    def test_bingo_and_amagi_constants(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            AMAGI_FURUSATO_BONUS, AMAGI_SEED,
            SUGOROKU_BINGO_THRESHOLD, SUGOROKU_BINGO_MULTIPLIER,
            GLOBAL_AD_CONFERENCE_EVENT,
        )
        assert abs(AMAGI_FURUSATO_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert SUGOROKU_BINGO_THRESHOLD == 3
        assert abs(SUGOROKU_BINGO_MULTIPLIER - 1.820) < 1e-9
        assert GLOBAL_AD_CONFERENCE_EVENT == "WORLD_AD_CONFERENCE_FURUSATO_r53"

    def test_station_status_enum(self):
        from cure_oracle.furusato_popup_sugoroku_engine import StationStatus
        statuses = {s.value for s in StationStatus}
        for expected in ("LOCKED", "AT_PARKING", "SCRATCHING", "PARTIAL_SCRATCH",
                         "MAGIC_AXIS_BROKEN", "COMPLETED"):
            assert expected in statuses

    def test_game_phase_enum(self):
        from cure_oracle.furusato_popup_sugoroku_engine import GamePhase
        phases = {p.value for p in GamePhase}
        for expected in ("DEPARTURE", "EN_ROUTE", "AT_PARKING", "SCRATCHING",
                         "AXIS_CHECK", "ADVANCING", "COMPLETED"):
            assert expected in phases

    def test_magic_axis_breaks_at_25_scratched(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            FurusatoStation, StationStatus,
        )
        st = FurusatoStation(
            station_id="test-st", station_name="テスト", region="TEST", sequence=1,
            city_tabs_scratched=20, banner_slots_scratched=5,
            status=StationStatus.SCRATCHING,
        )
        assert st.magic_axis_active is True
        broken = st.check_magic_axis()
        assert broken is True
        assert st.magic_axis_active is False
        assert st.status == StationStatus.MAGIC_AXIS_BROKEN

    def test_magic_axis_does_not_break_below_25(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            FurusatoStation, StationStatus,
        )
        st = FurusatoStation(
            station_id="test-st2", station_name="テスト2", region="TEST", sequence=1,
            city_tabs_scratched=15, banner_slots_scratched=4,  # total=19 < 25
            status=StationStatus.SCRATCHING,
        )
        broken = st.check_magic_axis()
        assert broken is False
        assert st.magic_axis_active is True

    def test_partial_scratch_status_at_15(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            FurusatoStation, StationStatus,
        )
        st = FurusatoStation(
            station_id="test-st3", station_name="テスト3", region="TEST", sequence=1,
            city_tabs_scratched=15, banner_slots_scratched=0,  # total=15
            status=StationStatus.SCRATCHING,
        )
        st.check_magic_axis()
        assert st.status == StationStatus.PARTIAL_SCRATCH

    def test_amagi_station_revenue_bonus(self):
        from cure_oracle.furusato_popup_sugoroku_engine import FurusatoStation, AMAGI_FURUSATO_BONUS
        st = FurusatoStation(
            station_id="amagi-st", station_name="天城", region="AMAGI", sequence=5,
            base_revenue_jpy=250_000, is_amagi_station=True,
        )
        expected_base = round(250_000 * (1.0 + AMAGI_FURUSATO_BONUS))
        assert st.total_revenue_jpy == expected_base  # no recommend products

    def test_recommend_product_revenue_aggregation(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            FurusatoStation, RecommendProduct, RecommendCategory, ScratchState,
        )
        st = FurusatoStation(
            station_id="rec-test", station_name="テスト", region="TEST", sequence=1,
            base_revenue_jpy=100_000,
        )
        for name, rev in [("A", 10_000), ("B", 20_000), ("C", 15_000)]:
            st.recommend_products.append(RecommendProduct(
                product_id=f"p-{name}", station_id="rec-test", name=name,
                category=RecommendCategory.FOOD, scratched=True,
                scratch_state=ScratchState.REVEALED, revenue_jpy=rev,
            ))
        assert st.recommend_revenue_jpy == 45_000
        assert st.total_revenue_jpy == 145_000

    def test_game_loop_bingo_count(self):
        from cure_oracle.furusato_popup_sugoroku_engine import (
            SugorokuGameLoop, FurusatoStation, StationStatus, SUGOROKU_BINGO_THRESHOLD,
        )
        loop = SugorokuGameLoop(loop_id="bingo-loop-test")
        for i in range(1, 6):  # 5 stations
            st = FurusatoStation(
                station_id=f"st-{i}", station_name=f"St{i}", region="TEST", sequence=i,
                city_tabs_scratched=20, banner_slots_scratched=5,
                base_revenue_jpy=100_000,
                status=StationStatus.MAGIC_AXIS_BROKEN,
            )
            loop.add_station(st)
        loop.compute_loop_state()
        # 5 completed ÷ 3 = 1
        assert loop.bingo_count == 5 // SUGOROKU_BINGO_THRESHOLD

    def test_default_session_5_stations(self):
        s = _session()
        assert s.game_loop is not None
        assert len(s.game_loop.stations) == 5

    def test_default_session_all_magic_axes_broken(self):
        from cure_oracle.furusato_popup_sugoroku_engine import StationStatus
        s = _session()
        for st in s.game_loop.stations:
            assert st.magic_axis_active is False, f"{st.station_name} still has active axis"
            assert st.status == StationStatus.COMPLETED

    def test_default_session_total_revenue(self):
        from cure_oracle.furusato_popup_sugoroku_engine import StationStatus
        s = _session()
        # 328,000 + 312,000 + 357,000 + 342,000 + 520,000 = 1,859,000¥
        assert s.game_loop.total_revenue_jpy == 1_859_000

    def test_default_session_game_loop_completed(self):
        from cure_oracle.furusato_popup_sugoroku_engine import GamePhase, StationStatus
        s = _session()
        assert s.game_loop.game_phase == GamePhase.COMPLETED
        assert s.game_loop.ad_conference_activated is True
        assert s.game_loop.stations_completed == 5

    def test_default_session_result_and_to_dict(self):
        from cure_oracle.furusato_popup_sugoroku_engine import SUGOROKU_BINGO_MULTIPLIER
        s = _session()
        result = s.compute_result()
        assert result.spec_rev == "cure-S1-r53"
        assert result.rev == 53
        assert result.s1_milestone == "S1"
        assert result.total_stations == 5
        assert result.stations_completed == 5
        assert result.game_phase == "COMPLETED"
        assert result.ad_conference_activated is True
        assert result.ad_conference_event_id == "WORLD_AD_CONFERENCE_FURUSATO_r53"
        assert result.total_revenue_jpy == 1_859_000
        assert result.bingo_count == 1
        assert result.bingo_revenue_bonus_jpy == round(1_859_000 * (SUGOROKU_BINGO_MULTIPLIER - 1.0))
        assert result.total_recommend_products == 15  # 3 per station × 5
        assert abs(result.amagi_bonus - 0.820) < 1e-9
        assert result.amagi_seed == 1968

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "game_loop", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 53
        assert d["s1_milestone"] == "S1"


# ── TestFurusatoPopupSugorokuEndpoint ─────────────────────────────────────────

class TestFurusatoPopupSugorokuEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/furusato/popup/sugoroku."""

    def test_furusato_popup_sugoroku_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_furusato_popup_sugoroku_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/furusato/popup/sugoroku")
        assert resp.status_code in (401, 403, 422)

    def test_spec_rev_53_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 53
        assert data.get("spec_rev") == "cure-S1-r53"

    def test_5_furusato_stations(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        loop = resp.json().get("game_loop", {})
        assert loop.get("total_stations") == 5
        assert loop.get("stations_completed") == 5

    def test_all_magic_axes_broken(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        stations = resp.json().get("game_loop", {}).get("stations", [])
        assert len(stations) == 5
        for st in stations:
            assert st["magic_axis_active"] is False
            assert st["status"] == "COMPLETED"

    def test_total_revenue_and_world_conference(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        loop = resp.json().get("game_loop", {})
        assert loop.get("total_revenue_jpy") == 1_859_000
        assert loop.get("game_phase") == "COMPLETED"
        assert loop.get("ad_conference_activated") is True
        assert loop.get("ad_conference_event_id") == "WORLD_AD_CONFERENCE_FURUSATO_r53"

    def test_amagi_station_jackpot_recommend(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/furusato/popup/sugoroku",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        stations = resp.json().get("game_loop", {}).get("stations", [])
        amagi = next(s for s in stations if s["region"] == "AMAGI")
        assert amagi["is_amagi_station"] is True
        jackpot_prods = [
            p for p in amagi["recommend_products"]
            if p["scratch_state"] == "JACKPOT"
        ]
        assert len(jackpot_prods) == 1
        assert "天城ホームステッド" in jackpot_prods[0]["name"]

    def test_version_endpoint_has_furusato_popup_sugoroku(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "furusato_popup_sugoroku" in resp.json().get("endpoint_map", {})
