"""tests/backend/test_mente_dual_ppt_engine.py — MENTE Dual Powerpoint Engine tests.

cure-{era}-r45 — B地点第四十八画面 (Phase BA) — 24 tests in 2 classes:
  TestMenteDualPptModule     (16) — unit tests for mente_dual_ppt_engine.py
  TestMenteDualPptEndpoint    (8) — FastAPI GET /candy/mente/dual/ppt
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

def _session(session_id: str = "dual-ppt-test-00"):
    from cure_oracle.mente_dual_ppt_engine import default_mente_dual_ppt_session
    return default_mente_dual_ppt_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestMenteDualPptModule ────────────────────────────────────────────────────

class TestMenteDualPptModule:
    """Unit tests for cure_oracle/mente_dual_ppt_engine.py."""

    def test_current_rev_is_45(self):
        from cure_oracle.mente_dual_ppt_engine import CURRENT_REV
        assert CURRENT_REV == 45

    def test_constants(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MENTE_PPT_TRACKS, PINKPOP_OS_VERSION, SIG_CIPHER_ROUNDS,
            AMAGI_DUAL_BONUS, AMAGI_SEED, PPT_SLIDES_PER_TRACK, SIG_CIPHER_COUNT,
        )
        assert MENTE_PPT_TRACKS == 2
        assert PINKPOP_OS_VERSION == "1.0"
        assert SIG_CIPHER_ROUNDS == 45
        assert abs(AMAGI_DUAL_BONUS - 0.820) < 1e-9
        assert AMAGI_SEED == 1968
        assert PPT_SLIDES_PER_TRACK == 3
        assert SIG_CIPHER_COUNT == 3

    def test_powerpoint_track_values(self):
        from cure_oracle.mente_dual_ppt_engine import PowerpointTrack
        assert PowerpointTrack.TRACK_A.value == "TRACK_A"
        assert PowerpointTrack.TRACK_B.value == "TRACK_B"

    def test_track_phase_values(self):
        from cure_oracle.mente_dual_ppt_engine import TrackPhase
        values = {p.value for p in TrackPhase}
        assert {"STRATEGY", "IMPLEMENTATION", "REVIEW"} == values

    def test_pinkpop_device_values(self):
        from cure_oracle.mente_dual_ppt_engine import PinkPopDevice
        values = {d.value for d in PinkPopDevice}
        assert "PINKPOP_OS" in values
        assert "STANDARD" in values
        assert "QUANTUM" in values

    def test_pinkpop_gui_style_school_uniform(self):
        from cure_oracle.mente_dual_ppt_engine import PinkPopGuiStyle
        assert PinkPopGuiStyle.SCHOOL_UNIFORM.value == "SCHOOL_UNIFORM"

    def test_sig_cipher_level_round_map(self):
        from cure_oracle.mente_dual_ppt_engine import (
            SigCipherLevel, _SIG_CIPHER_ROUND_MAP,
        )
        assert _SIG_CIPHER_ROUND_MAP[SigCipherLevel.BASIC] == 20
        assert _SIG_CIPHER_ROUND_MAP[SigCipherLevel.ADVANCED] == 40
        assert _SIG_CIPHER_ROUND_MAP[SigCipherLevel.QUANTUM] == 45

    def test_add_slide(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MenteDualPptSession, PowerpointTrack, TrackPhase,
        )
        s = MenteDualPptSession("slide-test")
        slide = s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.STRATEGY,
                            "Test Slide", mente_score=1.5)
        assert slide.track == PowerpointTrack.TRACK_A
        assert slide.phase == TrackPhase.STRATEGY
        assert slide.mente_score == 1.5
        assert len(s.slides) == 1

    def test_set_pinkpop_device(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MenteDualPptSession, PinkPopDevice, PinkPopGuiStyle,
        )
        s = MenteDualPptSession("pinkpop-test")
        cfg = s.set_pinkpop_device(PinkPopDevice.PINKPOP_OS,
                                   PinkPopGuiStyle.SCHOOL_UNIFORM, True)
        assert cfg.device_type == PinkPopDevice.PINKPOP_OS
        assert cfg.gui_style == PinkPopGuiStyle.SCHOOL_UNIFORM
        assert cfg.student_gen_priority is True
        assert len(s.pinkpop_configs) == 1

    def test_add_sig_cipher_quantum(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MenteDualPptSession, SigCipherLevel, SIG_CIPHER_ROUNDS,
        )
        s = MenteDualPptSession("cipher-test")
        rec = s.add_sig_cipher(SigCipherLevel.QUANTUM, "FACTION_MANIFEST")
        assert rec.level == SigCipherLevel.QUANTUM
        assert rec.rounds == SIG_CIPHER_ROUNDS
        assert rec.is_quantum is True
        assert rec.encrypted_target == "FACTION_MANIFEST"

    def test_compute_dual_result_balance(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MenteDualPptSession, PowerpointTrack, TrackPhase, MenteBalance,
        )
        s = MenteDualPptSession("balance-test")
        s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.STRATEGY, "A", mente_score=2.0)
        s.add_slide(PowerpointTrack.TRACK_B, TrackPhase.STRATEGY, "B", mente_score=1.0)
        result = s.compute_dual_result()
        assert result.balance == MenteBalance.A_DOMINANT
        assert result.a_score == 2.0
        assert result.b_score == 1.0

    def test_compute_dual_result_balanced(self):
        from cure_oracle.mente_dual_ppt_engine import (
            MenteDualPptSession, PowerpointTrack, TrackPhase, MenteBalance,
        )
        s = MenteDualPptSession("bal-eq-test")
        s.add_slide(PowerpointTrack.TRACK_A, TrackPhase.STRATEGY, "A", mente_score=1.0)
        s.add_slide(PowerpointTrack.TRACK_B, TrackPhase.STRATEGY, "B", mente_score=1.0)
        result = s.compute_dual_result()
        assert result.balance == MenteBalance.BALANCED

    def test_default_session_six_slides(self):
        s = _session()
        assert len(s.slides) == 6
        a = [sl for sl in s.slides if sl.track.value == "TRACK_A"]
        b = [sl for sl in s.slides if sl.track.value == "TRACK_B"]
        assert len(a) == 3
        assert len(b) == 3

    def test_default_session_pinkpop_configured(self):
        s = _session()
        assert len(s.pinkpop_configs) == 1
        cfg = s.pinkpop_configs[0]
        assert cfg.device_type.value == "PINKPOP_OS"
        assert cfg.gui_style.value == "SCHOOL_UNIFORM"
        assert cfg.student_gen_priority is True

    def test_default_session_sig_ciphers(self):
        s = _session()
        assert len(s.sig_ciphers) == 3
        levels = {c.level.value for c in s.sig_ciphers}
        assert levels == {"BASIC", "ADVANCED", "QUANTUM"}
        quantum = [c for c in s.sig_ciphers if c.is_quantum]
        assert len(quantum) == 1

    def test_default_session_b_dominant_and_to_dict(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_slides"] == 6
        assert summary["a_slides"] == 3
        assert summary["b_slides"] == 3
        assert summary["pinkpop_configs"] == 1
        assert summary["sig_ciphers"] == 3
        assert summary["quantum_ciphers"] == 1
        assert abs(summary["amagi_dual_bonus"] - 0.820) < 1e-9
        assert summary["amagi_seed"] == 1968

        result = s.results[0]
        assert result.balance.value == "B_DOMINANT"  # B score 3.500 > A score 3.250

        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "slides", "pinkpop_configs",
                    "sig_ciphers", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 45


# ── TestMenteDualPptEndpoint ──────────────────────────────────────────────────

class TestMenteDualPptEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/mente/dual/ppt."""

    def test_mente_dual_ppt_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_mente_dual_ppt_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/mente/dual/ppt")
        assert resp.status_code in (401, 403, 422)

    def test_mente_dual_ppt_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_slides"] == 6
        assert summary["a_slides"] == 3
        assert summary["b_slides"] == 3
        assert summary["pinkpop_configs"] == 1
        assert summary["sig_ciphers"] == 3
        assert summary["quantum_ciphers"] == 1
        assert abs(summary["amagi_dual_bonus"] - 0.820) < 1e-9

    def test_six_slides_three_per_track(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        slides = resp.json().get("slides", [])
        assert len(slides) == 6
        a_slides = [s for s in slides if s["track"] == "TRACK_A"]
        b_slides = [s for s in slides if s["track"] == "TRACK_B"]
        assert len(a_slides) == 3
        assert len(b_slides) == 3

    def test_pinkpop_school_uniform_configured(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        pinkpop = resp.json().get("pinkpop_configs", [])
        assert len(pinkpop) == 1
        assert pinkpop[0]["device_type"] == "PINKPOP_OS"
        assert pinkpop[0]["gui_style"] == "SCHOOL_UNIFORM"
        assert pinkpop[0]["student_gen_priority"] is True

    def test_sig_ciphers_all_three_levels(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        ciphers = resp.json().get("sig_ciphers", [])
        assert len(ciphers) == 3
        levels = {c["level"] for c in ciphers}
        assert levels == {"BASIC", "ADVANCED", "QUANTUM"}
        quantum = [c for c in ciphers if c["is_quantum"]]
        assert len(quantum) == 1
        assert quantum[0]["rounds"] == 45

    def test_result_b_dominant_amagi_bonus(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/mente/dual/ppt",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        r = results[0]
        assert r["balance"] == "B_DOMINANT"
        assert r["a_slides"] == 3
        assert r["b_slides"] == 3
        assert abs(r["amagi_bonus"] - 0.820) < 1e-3
        assert r["pinkpop_configured"] is True

    def test_version_endpoint_has_mente_dual_ppt(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "mente_dual_ppt" in resp.json().get("endpoint_map", {})
