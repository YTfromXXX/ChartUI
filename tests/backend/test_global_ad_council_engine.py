"""tests/backend/test_global_ad_council_engine.py — Global Ad Council Engine tests.

cure-{era}-r44 — B地点第四十七画面 (Phase AZ) — 24 tests in 2 classes:
  TestGlobalAdCouncilModule     (16) — unit tests for global_ad_council_engine.py
  TestGlobalAdCouncilEndpoint    (8) — FastAPI GET /candy/global/ad/council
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

def _session(session_id: str = "ad-council-test-00"):
    from cure_oracle.global_ad_council_engine import default_global_ad_council_session
    return default_global_ad_council_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestGlobalAdCouncilModule ─────────────────────────────────────────────────

class TestGlobalAdCouncilModule:
    """Unit tests for cure_oracle/global_ad_council_engine.py."""

    def test_current_rev_is_44(self):
        from cure_oracle.global_ad_council_engine import CURRENT_REV
        assert CURRENT_REV == 44

    def test_constants(self):
        from cure_oracle.global_ad_council_engine import (
            COUNCIL_TAB_COUNT, BINGO_REWARD_THRESHOLD, BANNER_SETS_PER_DAY,
            AMAGI_COUNCIL_BONUS, AMAGI_SEED, CIO_SCHEDULE_SLOTS,
            COUNCIL_OPEN_HOUR, COUNCIL_START_HOUR,
        )
        assert COUNCIL_TAB_COUNT == 25
        assert BINGO_REWARD_THRESHOLD == 5
        assert BANNER_SETS_PER_DAY == 3
        assert abs(AMAGI_COUNCIL_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert CIO_SCHEDULE_SLOTS == 24
        assert COUNCIL_OPEN_HOUR == 9
        assert COUNCIL_START_HOUR == 10

    def test_council_faction_all_ten(self):
        from cure_oracle.global_ad_council_engine import CouncilFaction
        assert len(list(CouncilFaction)) == 10
        values = {f.value for f in CouncilFaction}
        assert "IBM_YOUTH" in values
        assert "HITORIWORLD_AD" in values
        assert "SCIENTOLOGY_ANIM" in values

    def test_council_role_values(self):
        from cure_oracle.global_ad_council_engine import CouncilRole
        values = {r.value for r in CouncilRole}
        for name in ("PACEMAKER", "N_LEADER", "ACTIVIST", "SUPER_METAL",
                     "HONEY_BUNNY", "KIRAL", "CLONE_KIRAL", "SUPER_NINJA",
                     "PHANTOM_SPY", "TOM_JOHN"):
            assert name in values

    def test_n_special_ability_values(self):
        from cure_oracle.global_ad_council_engine import NSpecialAbility
        values = {a.value for a in NSpecialAbility}
        assert "BANNER_CREATION" in values
        assert "SNS_ROUTE_PRED" in values

    def test_faction_role_map_completeness(self):
        from cure_oracle.global_ad_council_engine import (
            CouncilFaction, CouncilRole, _FACTION_ROLE_MAP,
        )
        assert _FACTION_ROLE_MAP[CouncilFaction.HITORIWORLD_AD] == CouncilRole.N_LEADER
        assert _FACTION_ROLE_MAP[CouncilFaction.SCIENTOLOGY_ANIM] == CouncilRole.TOM_JOHN
        assert _FACTION_ROLE_MAP[CouncilFaction.IBM_YOUTH] == CouncilRole.PACEMAKER
        assert len(_FACTION_ROLE_MAP) == 10

    def test_open_tab_bingo_on_multiple_of_five(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, TabStatus,
        )
        s = GlobalAdCouncilSession("tab-test")
        t5 = s.open_tab(5)
        t6 = s.open_tab(6)
        assert t5.status == TabStatus.BINGO
        assert t5.reward_obtained is True
        assert t6.status == TabStatus.OPEN
        assert t6.reward_obtained is False

    def test_open_tab_out_of_range_raises(self):
        from cure_oracle.global_ad_council_engine import GlobalAdCouncilSession
        s = GlobalAdCouncilSession("oob-test")
        with pytest.raises(ValueError):
            s.open_tab(0)
        with pytest.raises(ValueError):
            s.open_tab(26)

    def test_create_banner(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, CouncilRole,
        )
        s = GlobalAdCouncilSession("banner-test")
        b = s.create_banner(CouncilRole.N_LEADER, url_count=3, bingo_eligible=True)
        assert b.url_count == 3
        assert b.bingo_eligible is True
        assert b.created_by == "N_LEADER"
        assert len(s.banners) == 1

    def test_n_ability_one_use_limit(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, NSpecialAbility,
        )
        s = GlobalAdCouncilSession("n-limit-test")
        s.use_n_ability(NSpecialAbility.BANNER_CREATION, "target", "result")
        with pytest.raises(ValueError):
            s.use_n_ability(NSpecialAbility.BANNER_CREATION, "target2", "result2")

    def test_cio_schedule_slot(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, CioPhase,
        )
        s = GlobalAdCouncilSession("cio-test")
        slot = s.schedule_cio_slot(10, CioPhase.COUNCIL, "全世界広告会議 開会")
        assert slot.hour == 10
        assert slot.cio_phase == CioPhase.COUNCIL
        assert "開会" in slot.task_description

    def test_cio_slot_invalid_hour_raises(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, CioPhase,
        )
        s = GlobalAdCouncilSession("cio-oob")
        with pytest.raises(ValueError):
            s.schedule_cio_slot(24, CioPhase.WORK, "invalid")

    def test_compute_council_result(self):
        from cure_oracle.global_ad_council_engine import (
            GlobalAdCouncilSession, CouncilRole, AMAGI_COUNCIL_BONUS,
        )
        s = GlobalAdCouncilSession("compute-test")
        for i in range(1, 6):
            s.open_tab(i)
        s.create_banner(CouncilRole.N_LEADER)
        result = s.compute_council_result()
        assert result.tabs_opened == 5
        assert result.bingo_count == 1   # tab 5 → BINGO
        assert result.banners_created == 1
        assert abs(result.amagi_bonus - AMAGI_COUNCIL_BONUS) < 1e-9

    def test_default_session_25_tabs(self):
        s = _session()
        assert len(s.tabs) == 25

    def test_default_session_bingo_tabs(self):
        s = _session()
        bingo_tabs = [t for t in s.tabs if t.reward_obtained]
        # tabs 5, 10, 15, 20, 25 → 5 BINGO
        assert len(bingo_tabs) == 5
        bingo_numbers = {t.tab_number for t in bingo_tabs}
        assert bingo_numbers == {5, 10, 15, 20, 25}

    def test_default_session_summary_and_to_dict(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["tabs_opened"] == 25
        assert summary["bingo_count"] == 5
        assert summary["banners_created"] == 3
        assert summary["n_abilities_used"] == 2
        assert summary["cio_slots_scheduled"] == 6
        assert abs(summary["amagi_council_bonus"] - 0.820) < 1e-9
        assert summary["amagi_seed"] == 1968
        assert summary["council_tab_count"] == 25

        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "tabs", "banners",
                    "n_abilities", "cio_schedule", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 44


# ── TestGlobalAdCouncilEndpoint ───────────────────────────────────────────────

class TestGlobalAdCouncilEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/global/ad/council."""

    def test_global_ad_council_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_global_ad_council_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/global/ad/council")
        assert resp.status_code in (401, 403, 422)

    def test_global_ad_council_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["tabs_opened"] == 25
        assert summary["bingo_count"] == 5
        assert summary["banners_created"] == 3
        assert summary["n_abilities_used"] == 2
        assert summary["cio_slots_scheduled"] == 6
        assert abs(summary["amagi_council_bonus"] - 0.820) < 1e-9

    def test_25_tabs_opened(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tabs = resp.json().get("tabs", [])
        assert len(tabs) == 25

    def test_bingo_tabs_at_multiples_of_five(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        tabs = resp.json().get("tabs", [])
        bingo_nums = {t["tab_number"] for t in tabs if t["reward_obtained"]}
        assert bingo_nums == {5, 10, 15, 20, 25}

    def test_n_abilities_banner_creation_and_sns(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        abilities = resp.json().get("n_abilities", [])
        assert len(abilities) == 2
        ability_types = {a["ability"] for a in abilities}
        assert ability_types == {"BANNER_CREATION", "SNS_ROUTE_PRED"}

    def test_cio_schedule_council_phase(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/global/ad/council",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        schedule = resp.json().get("cio_schedule", [])
        assert len(schedule) == 6
        council_slots = [s for s in schedule if s["cio_phase"] == "COUNCIL"]
        council_hours = {s["hour"] for s in council_slots}
        assert 9 in council_hours
        assert 10 in council_hours

    def test_version_endpoint_has_global_ad_council(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "global_ad_council" in resp.json().get("endpoint_map", {})
