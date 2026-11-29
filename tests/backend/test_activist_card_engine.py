"""tests/backend/test_activist_card_engine.py — Activist Card Engine tests.

cure-{era}-r41 — B地点第四十四画面 (Phase AW) — 24 tests in 2 classes:
  TestActivistCardModule     (16) — unit tests for activist_card_engine.py
  TestActivistCardEndpoint    (8) — FastAPI GET /candy/activist/card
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

def _session(session_id: str = "activist-test-00"):
    from cure_oracle.activist_card_engine import default_activist_card_session
    return default_activist_card_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestActivistCardModule ────────────────────────────────────────────────────

class TestActivistCardModule:
    """Unit tests for cure_oracle/activist_card_engine.py."""

    def test_current_rev_is_41(self):
        from cure_oracle.activist_card_engine import CURRENT_REV
        assert CURRENT_REV == 41

    def test_constants(self):
        from cure_oracle.activist_card_engine import (
            ACTIVIST_CARD_COUNT, TRIANGLE_COMMS_RANGE,
            IDENTITY_SHARED_AT_START, AMAGI_TRIANGLE_BONUS,
            TRANSCEIVER_TRIANGLE_NODES, TRIANGLE_INVESTIGATION_BOOST,
        )
        assert ACTIVIST_CARD_COUNT == 8
        assert TRIANGLE_COMMS_RANGE == 5
        assert IDENTITY_SHARED_AT_START is True
        assert abs(AMAGI_TRIANGLE_BONUS - 0.820) < 1e-9
        assert TRANSCEIVER_TRIANGLE_NODES == 3
        assert abs(TRIANGLE_INVESTIGATION_BOOST - 0.3) < 1e-9

    def test_activist_card_type_all_eight(self):
        from cure_oracle.activist_card_engine import ActivistCardType
        values = {c.value for c in ActivistCardType}
        assert len(values) == 8
        for name in ("INVESTIGATION", "DECOY", "SIGNAL", "PURSUIT",
                     "EVIDENCE", "RALLY", "INTERCEPT", "COORDINATE"):
            assert name in values

    def test_triangle_node_values(self):
        from cure_oracle.activist_card_engine import TriangleNode
        values = {n.value for n in TriangleNode}
        assert "N" in values
        assert "ACTIVIST" in values
        assert "CAMERAMAN_JR" in values

    def test_comm_status_values(self):
        from cure_oracle.activist_card_engine import CommStatus
        values = {s.value for s in CommStatus}
        assert "ACTIVE" in values
        assert "SILENT" in values
        assert "INTERCEPTED" in values
        assert "RELAYING" in values

    def test_draw_card(self):
        from cure_oracle.activist_card_engine import (
            ActivistCardSession, ActivistCardType,
        )
        s = ActivistCardSession("draw-test")
        card = s.draw_card(ActivistCardType.INVESTIGATION)
        assert card.card_type == ActivistCardType.INVESTIGATION
        assert card.used is False
        assert len(s.cards) == 1

    def test_use_card(self):
        from cure_oracle.activist_card_engine import (
            ActivistCardSession, ActivistCardType,
        )
        s = ActivistCardSession("use-test")
        card = s.draw_card(ActivistCardType.PURSUIT)
        s.use_card(card.card_id, "Player_Activist", "Player_Kiral")
        assert card.used is True
        assert card.used_by == "Player_Activist"
        assert card.used_target == "Player_Kiral"

    def test_share_identity_at_start(self):
        from cure_oracle.activist_card_engine import (
            ActivistCardSession, IdentityStatus,
        )
        s = ActivistCardSession("identity-test")
        rec = s.share_identity(
            "Player_CameramanJr", "CAMERAMAN_JR",
            "Player_Activist", "ACTIVIST",
            at_start=True,
        )
        assert rec.identity_status == IdentityStatus.KNOWN
        assert rec.at_start is True
        assert len(s.identity_shares) == 1

    def test_triangle_comm_active(self):
        from cure_oracle.activist_card_engine import (
            ActivistCardSession, TriangleNode, CommStatus,
        )
        s = ActivistCardSession("comm-test")
        rec = s.triangle_comm(TriangleNode.N, TriangleNode.ACTIVIST, "ALERT")
        assert rec.from_node == TriangleNode.N
        assert rec.to_node == TriangleNode.ACTIVIST
        assert rec.message_code == "ALERT"
        assert rec.status == CommStatus.ACTIVE
        assert len(s.triangle_comms) == 1

    def test_activate_triangle_formation(self):
        from cure_oracle.activist_card_engine import ActivistCardSession
        s = ActivistCardSession("formation-test")
        result = s.activate_triangle_formation()
        assert result is True
        assert s._triangle_active is True

    def test_compute_result_with_triangle(self):
        from cure_oracle.activist_card_engine import (
            ActivistCardSession, TriangleNode,
            TRIANGLE_INVESTIGATION_BOOST, AMAGI_TRIANGLE_BONUS,
        )
        s = ActivistCardSession("result-test")
        s.triangle_comm(TriangleNode.N, TriangleNode.ACTIVIST, "ALERT")
        s.triangle_comm(TriangleNode.ACTIVIST, TriangleNode.CAMERAMAN_JR, "CONFIRM")
        s.activate_triangle_formation()
        result = s.compute_activist_result()
        expected = round(2 * TRIANGLE_INVESTIGATION_BOOST + AMAGI_TRIANGLE_BONUS, 4)
        assert abs(result.investigation_boost - expected) < 1e-4
        assert result.triangle_active is True

    def test_default_session_draws_all_eight_types(self):
        s = _session()
        drawn_types = {c.card_type.value for c in s.cards}
        for name in ("INVESTIGATION", "DECOY", "SIGNAL", "PURSUIT",
                     "EVIDENCE", "RALLY", "INTERCEPT", "COORDINATE"):
            assert name in drawn_types

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["cards_drawn"] == 8
        assert summary["cards_used"] == 3
        assert summary["triangle_comms_sent"] == 3
        assert summary["identities_shared"] == 1
        assert summary["triangle_active"] is True
        assert summary["transceiver_triangle_nodes"] == 3
        assert abs(summary["amagi_triangle_bonus"] - 0.820) < 1e-9

    def test_identity_shared_at_start_cameraman_activist(self):
        s = _session()
        shares = s.identity_shares
        assert len(shares) == 1
        assert shares[0].at_start is True
        roles = {shares[0].from_role, shares[0].to_role}
        assert "CAMERAMAN_JR" in roles
        assert "ACTIVIST" in roles

    def test_triangle_all_three_directions(self):
        s = _session()
        comms = s.triangle_comms
        assert len(comms) == 3
        messages = {r.message_code for r in comms}
        assert "ALERT" in messages
        assert "CONFIRM" in messages
        assert "COORDINATE" in messages

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "cards", "triangle_comms",
                    "identity_shares", "results", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 41


# ── TestActivistCardEndpoint ──────────────────────────────────────────────────

class TestActivistCardEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/activist/card."""

    def test_activist_card_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_activist_card_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/activist/card")
        assert resp.status_code in (401, 403, 422)

    def test_activist_card_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["cards_drawn"] == 8
        assert summary["cards_used"] == 3
        assert summary["triangle_comms_sent"] == 3
        assert summary["identities_shared"] == 1
        assert summary["triangle_active"] is True

    def test_eight_cards_drawn(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        cards = resp.json().get("cards", [])
        assert len(cards) == 8
        types = {c["card_type"] for c in cards}
        assert len(types) == 8

    def test_identity_share_cameraman_activist(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        shares = resp.json().get("identity_shares", [])
        assert len(shares) == 1
        assert shares[0]["at_start"] is True
        roles = {shares[0]["from_role"], shares[0]["to_role"]}
        assert "CAMERAMAN_JR" in roles
        assert "ACTIVIST" in roles

    def test_triangle_comms_three_directions(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        comms = resp.json().get("triangle_comms", [])
        assert len(comms) == 3
        messages = {r["message_code"] for r in comms}
        assert {"ALERT", "CONFIRM", "COORDINATE"} == messages

    def test_investigation_boost_result(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/activist/card",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        results = resp.json().get("results", [])
        assert len(results) == 1
        # 3 comms × 0.3 + 0.820 = 1.720
        assert abs(results[0]["investigation_boost"] - 1.720) < 1e-3
        assert results[0]["triangle_active"] is True

    def test_version_endpoint_has_activist_card(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "activist_card" in resp.json().get("endpoint_map", {})
