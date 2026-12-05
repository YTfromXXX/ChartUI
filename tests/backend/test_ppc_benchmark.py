"""tests/backend/test_ppc_benchmark.py — PPC Virtual Benchmark tests.

cure-{era}-r15 — B地点第十八画面 (Phase W) — 24 tests in 2 classes:
  TestPpcBenchmarkModule    (16) — unit tests for ppc_benchmark.py
  TestPpcBenchmarkEndpoint   (8) — FastAPI GET /candy/ppc/benchmark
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

def _run(rounds: int = 5, seed: int = 42):
    from cure_oracle.ppc_benchmark import run_benchmark
    return run_benchmark(rounds=rounds, seed=seed)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestPpcBenchmarkModule ────────────────────────────────────────────────────

class TestPpcBenchmarkModule:
    """Unit tests for cure_oracle/ppc_benchmark.py."""

    def test_current_rev_is_15(self):
        from cure_oracle.ppc_benchmark import CURRENT_REV
        assert CURRENT_REV == 15

    def test_benchmark_returns_benchmark_result(self):
        from cure_oracle.ppc_benchmark import BenchmarkResult
        result = _run()
        assert isinstance(result, BenchmarkResult)

    def test_gemini_profile_has_high_creativity(self):
        from cure_oracle.ppc_benchmark import GEMINI_CANDY_FLASH
        assert GEMINI_CANDY_FLASH.creativity >= 0.85

    def test_sonnet_profile_has_high_accuracy(self):
        from cure_oracle.ppc_benchmark import SONNET_SCORE_API
        assert SONNET_SCORE_API.accuracy >= 0.85

    def test_gemini_speed_gt_sonnet_speed(self):
        from cure_oracle.ppc_benchmark import GEMINI_CANDY_FLASH, SONNET_SCORE_API
        assert GEMINI_CANDY_FLASH.decision_speed > SONNET_SCORE_API.decision_speed

    def test_sonnet_depth_gt_gemini_depth(self):
        from cure_oracle.ppc_benchmark import GEMINI_CANDY_FLASH, SONNET_SCORE_API
        assert SONNET_SCORE_API.strategic_depth > GEMINI_CANDY_FLASH.strategic_depth

    def test_benchmark_rounds_count_matches(self):
        result = _run(rounds=8)
        assert result.total_rounds == 8

    def test_win_counts_sum_to_total_rounds(self):
        result = _run(rounds=10)
        assert result.gemini_wins + result.sonnet_wins + result.draws == result.total_rounds

    def test_round_results_count_matches(self):
        result = _run(rounds=6)
        assert len(result.rounds) == 6

    def test_all_rounds_have_winner(self):
        result = _run(rounds=5)
        for r in result.rounds:
            assert r["winner"] in ("gemini", "sonnet", "draw")

    def test_scores_non_negative(self):
        result = _run(rounds=5)
        assert result.gemini_avg_score >= 0.0
        assert result.sonnet_avg_score >= 0.0
        for r in result.rounds:
            assert r["gemini_score"] >= 0.0
            assert r["sonnet_score"] >= 0.0

    def test_hud_contains_gemini(self):
        result = _run()
        assert "GEMINI" in result.compact_hud

    def test_hud_contains_sonnet(self):
        result = _run()
        assert "SONNET" in result.compact_hud

    def test_verdict_is_string(self):
        result = _run()
        assert isinstance(result.verdict, str)
        assert len(result.verdict) > 0

    def test_to_dict_has_expected_keys(self):
        result = _run()
        d = result.to_dict()
        for key in ("spec_rev", "rev", "total_rounds", "gemini_wins", "sonnet_wins",
                    "draws", "gemini_win_rate", "sonnet_win_rate",
                    "gemini_avg_score", "sonnet_avg_score",
                    "gemini_profile", "sonnet_profile",
                    "rounds", "verdict", "compact_hud"):
            assert key in d, f"missing key: {key}"

    def test_benchmark_is_deterministic(self):
        r1 = _run(rounds=5, seed=99)
        r2 = _run(rounds=5, seed=99)
        assert r1.gemini_wins == r2.gemini_wins
        assert r1.sonnet_wins == r2.sonnet_wins
        assert r1.gemini_avg_score == r2.gemini_avg_score


# ── TestPpcBenchmarkEndpoint ──────────────────────────────────────────────────

class TestPpcBenchmarkEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/ppc/benchmark."""

    def test_benchmark_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 3, "seed": 1},
        )
        assert resp.status_code == 200

    def test_benchmark_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"rounds": 3},
        )
        assert resp.status_code in (401, 403, 422)

    def test_benchmark_has_verdict(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 3, "seed": 7},
        )
        assert resp.status_code == 200
        assert "verdict" in resp.json()

    def test_benchmark_has_rounds(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 4, "seed": 2},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["rounds"]) == 4

    def test_benchmark_rounds_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 6, "seed": 3},
        )
        assert resp.status_code == 200
        assert resp.json()["total_rounds"] == 6

    def test_benchmark_has_hud(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 3, "seed": 4},
        )
        assert resp.status_code == 200
        hud = resp.json().get("compact_hud", "")
        assert "GEMINI" in hud
        assert "SONNET" in hud

    def test_benchmark_has_profiles(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/ppc/benchmark",
            params={"token": "testtoken123", "rounds": 3, "seed": 5},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "gemini_profile" in data
        assert "sonnet_profile" in data
        assert data["gemini_profile"]["name"] == "Gemini-Candy-Flash"
        assert data["sonnet_profile"]["name"] == "Sonnet-Score-API"

    def test_version_endpoint_has_ppc_benchmark(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "ppc_benchmark" in resp.json().get("endpoint_map", {})
