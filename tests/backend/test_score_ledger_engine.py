"""tests/backend/test_score_ledger_engine.py — Score Ledger Engine tests.

cure-S1-r48 — B地点第五十一画面 (Phase BD) — 24 tests in 2 classes:
  TestScoreLedgerModule     (16) — unit tests for score_ledger_engine.py
  TestScoreLedgerEndpoint    (8) — FastAPI GET /candy/sonnet/score/ledger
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

def _session(session_id: str = "ledger-test-00"):
    from cure_oracle.score_ledger_engine import default_score_ledger_session
    return default_score_ledger_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestScoreLedgerModule ─────────────────────────────────────────────────────

class TestScoreLedgerModule:
    """Unit tests for cure_oracle/score_ledger_engine.py."""

    def test_current_rev_is_48(self):
        from cure_oracle.score_ledger_engine import CURRENT_REV
        assert CURRENT_REV == 48

    def test_spec_rev_and_s1(self):
        from cure_oracle.score_ledger_engine import SPEC_REV, S1_MILESTONE
        assert SPEC_REV == "cure-S1-r48"
        assert S1_MILESTONE == "S1"

    def test_constants(self):
        from cure_oracle.score_ledger_engine import (
            MAX_REGISTERED_PLAYERS, LEDGER_GENESIS_HEIGHT,
            AMAGI_LEDGER_BONUS, SCORE_EXT_CLASSICAL,
            SCORE_EXT_IMPROVISED, SCORE_EXT_HYBRID,
        )
        assert MAX_REGISTERED_PLAYERS == 16
        assert LEDGER_GENESIS_HEIGHT == 1968
        assert abs(AMAGI_LEDGER_BONUS - 0.820) < 1e-9
        assert SCORE_EXT_CLASSICAL == ".cure"
        assert SCORE_EXT_IMPROVISED == ".imp"
        assert SCORE_EXT_HYBRID == ".hyb"

    def test_fiku_affinity_all_seven(self):
        from cure_oracle.score_ledger_engine import FikuAffinity
        assert len(list(FikuAffinity)) == 7
        assert FikuAffinity.MOUNTAIN.value == "MOUNTAIN"

    def test_fiku_cpu_weight_mountain(self):
        from cure_oracle.score_ledger_engine import FikuAffinity, _FIKU_AFFINITY_CPU_WEIGHT
        assert _FIKU_AFFINITY_CPU_WEIGHT[FikuAffinity.MOUNTAIN] == 2.0
        assert _FIKU_AFFINITY_CPU_WEIGHT[FikuAffinity.LINE] == 1.0

    def test_register_player(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity,
        )
        s = ScoreLedgerSession("reg-test")
        p = s.register_player("P1", PlayerRole.CEO, FikuAffinity.MOUNTAIN)
        assert p.player_id == "P1"
        assert p.role == PlayerRole.CEO
        assert p.fiku_affinity == FikuAffinity.MOUNTAIN
        assert p.cpu_weight == 2.0
        assert len(s.players) == 1

    def test_register_player_max_limit(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity, MAX_REGISTERED_PLAYERS,
        )
        s = ScoreLedgerSession("max-test")
        roles = list(PlayerRole)
        affinities = list(FikuAffinity)
        for i in range(MAX_REGISTERED_PLAYERS):
            s.register_player(f"P{i}", roles[i % len(roles)], affinities[i % len(affinities)])
        with pytest.raises(ValueError):
            s.register_player("OVERFLOW", PlayerRole.CEO, FikuAffinity.LINE)

    def test_add_ledger_entry_unregistered_raises(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, ScoreFormat, LedgerEntryState,
        )
        s = ScoreLedgerSession("unreg-test")
        with pytest.raises(ValueError):
            s.add_ledger_entry("GHOST", ScoreFormat.CLASSICAL, "Title",
                               "content", mente_score=1.5)

    def test_add_ledger_entry_bad_mente_raises(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity,
            ScoreFormat, LedgerEntryState,
        )
        s = ScoreLedgerSession("mente-oob")
        s.register_player("P1", PlayerRole.CEO, FikuAffinity.MOUNTAIN)
        with pytest.raises(ValueError):
            s.add_ledger_entry("P1", ScoreFormat.CLASSICAL, "T", "c", mente_score=9.9)

    def test_add_ledger_entry_block_height_increments(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity,
            ScoreFormat, LedgerEntryState, LEDGER_GENESIS_HEIGHT,
        )
        s = ScoreLedgerSession("block-test")
        s.register_player("P1", PlayerRole.CTO, FikuAffinity.TRIANGLE)
        e1 = s.add_ledger_entry("P1", ScoreFormat.CLASSICAL, "T1", "c1", mente_score=1.5)
        e2 = s.add_ledger_entry("P1", ScoreFormat.IMPROVISED, "T2", "c2", mente_score=1.6)
        assert e1.block_height == LEDGER_GENESIS_HEIGHT + 1
        assert e2.block_height == LEDGER_GENESIS_HEIGHT + 2
        assert e1.extension == ".cure"
        assert e2.extension == ".imp"

    def test_verified_entry_increments_verified_scores(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity,
            ScoreFormat, LedgerEntryState,
        )
        s = ScoreLedgerSession("verified-test")
        s.register_player("P1", PlayerRole.CEO, FikuAffinity.MOUNTAIN)
        s.add_ledger_entry("P1", ScoreFormat.HYBRID, "T", "c", mente_score=2.0,
                           ledger_state=LedgerEntryState.VERIFIED)
        assert s.players["P1"].verified_scores == 1
        assert s.players["P1"].total_scores == 1

    def test_compute_leaderboard_cpu_contribution(self):
        from cure_oracle.score_ledger_engine import (
            ScoreLedgerSession, PlayerRole, FikuAffinity,
            ScoreFormat, LedgerEntryState, LeaderboardMetric,
        )
        s = ScoreLedgerSession("lb-test")
        s.register_player("CEO", PlayerRole.CEO, FikuAffinity.MOUNTAIN)   # cpu=2.0
        s.register_player("CTO", PlayerRole.CTO, FikuAffinity.TRIANGLE)   # cpu=1.3
        s.add_ledger_entry("CEO", ScoreFormat.CLASSICAL, "T", "c", mente_score=2.0)
        s.add_ledger_entry("CEO", ScoreFormat.IMPROVISED, "T2", "c2", mente_score=1.8)
        s.add_ledger_entry("CTO", ScoreFormat.HYBRID, "T3", "c3", mente_score=1.95)
        lb = s.compute_leaderboard(LeaderboardMetric.CPU_CONTRIBUTION)
        assert lb[0].player_id == "CEO"
        assert lb[0].rank == 1
        assert abs(lb[0].cpu_contribution - 4.0) < 1e-6  # 2.0 × 2 entries

    def test_default_session_five_players(self):
        s = _session()
        assert len(s.players) == 5
        roles = {p.role.value for p in s.players.values()}
        assert "CEO" in roles
        assert "CTO" in roles
        assert "HONEY_BUNNY" in roles

    def test_default_session_eight_entries_three_verified(self):
        s = _session()
        assert len(s.ledger_entries) == 8
        verified = [e for e in s.ledger_entries if e.ledger_state.value == "VERIFIED"]
        assert len(verified) == 3
        flagged = [e for e in s.ledger_entries if e.ledger_state.value == "FLAGGED"]
        assert len(flagged) == 1

    def test_default_session_result_and_to_dict(self):
        s = _session()
        result = s.results[0]
        assert result.s1_milestone == "S1"
        assert result.total_players == 5
        assert result.total_entries == 8
        assert result.verified_entries == 3
        assert result.top_fiku_affinity == "MOUNTAIN"
        assert abs(result.top_cpu_contribution - 4.0) < 1e-6
        assert result.genesis_height == 1968
        assert result.latest_block_height == 1968 + 8

        d = s.to_dict()
        for key in ("spec_rev", "rev", "s1_milestone", "session_id", "tick",
                    "session_summary", "players", "ledger_entries",
                    "leaderboard", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 48
        assert d["s1_milestone"] == "S1"


# ── TestScoreLedgerEndpoint ───────────────────────────────────────────────────

class TestScoreLedgerEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/sonnet/score/ledger."""

    def test_score_ledger_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_score_ledger_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/score/ledger")
        assert resp.status_code in (401, 403, 422)

    def test_s1_milestone_and_rev_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("s1_milestone") == "S1"
        assert data.get("rev") == 48
        assert data.get("spec_rev") == "cure-S1-r48"

    def test_five_players_all_roles(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        players = resp.json().get("players", [])
        assert len(players) == 5
        roles = {p["role"] for p in players}
        assert "CEO" in roles
        assert "CTO" in roles
        assert "HONEY_BUNNY" in roles

    def test_eight_ledger_entries_three_verified(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        entries = resp.json().get("ledger_entries", [])
        assert len(entries) == 8
        verified = [e for e in entries if e["ledger_state"] == "VERIFIED"]
        assert len(verified) == 3
        exts = {e["extension"] for e in entries}
        assert ".cure" in exts
        assert ".imp" in exts
        assert ".hyb" in exts

    def test_leaderboard_rank1_ceo_mountain(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        lb = resp.json().get("leaderboard", [])
        assert len(lb) == 5
        rank1 = next(r for r in lb if r["rank"] == 1)
        assert rank1["player_id"] == "CEO"
        assert rank1["fiku_affinity"] == "MOUNTAIN"
        assert abs(rank1["cpu_contribution"] - 4.0) < 1e-3

    def test_result_top_fiku_and_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/sonnet/score/ledger",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        r = results[0]
        assert r["s1_milestone"] == "S1"
        assert r["top_fiku_affinity"] == "MOUNTAIN"
        assert abs(r["amagi_bonus"] - 0.820) < 1e-3
        assert r["genesis_height"] == 1968
        assert r["latest_block_height"] == 1968 + 8
        assert r["verified_entries"] == 3

    def test_version_endpoint_has_score_ledger(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "score_ledger" in resp.json().get("endpoint_map", {})
