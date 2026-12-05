"""tests/backend/test_transceiver_engine.py — Transceiver Network Engine tests.

cure-{era}-r29 — B地点第三十二画面 (Phase AK) — 24 tests in 2 classes:
  TestTransceiverEngineModule     (16) — unit tests for transceiver_engine.py
  TestTransceiverEngineEndpoint    (8) — FastAPI GET /candy/transceiver/network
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

def _session(session_id: str = "tx-test-00"):
    from cure_oracle.transceiver_engine import default_transceiver_session
    return default_transceiver_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestTransceiverEngineModule ───────────────────────────────────────────────

class TestTransceiverEngineModule:
    """Unit tests for cure_oracle/transceiver_engine.py."""

    def test_current_rev_is_29(self):
        from cure_oracle.transceiver_engine import CURRENT_REV
        assert CURRENT_REV == 29

    def test_constants(self):
        from cure_oracle.transceiver_engine import (
            INTERCEPTION_RISK_BASE, TRANSCEIVER_RANGE,
            SPK_INTERCEPT_RANGE, MAX_CHANNEL_MESSAGES,
        )
        assert abs(INTERCEPTION_RISK_BASE - 0.15) < 1e-9
        assert TRANSCEIVER_RANGE == 5
        assert SPK_INTERCEPT_RANGE == 3
        assert MAX_CHANNEL_MESSAGES == 10

    def test_channel_type_values(self):
        from cure_oracle.transceiver_engine import ChannelType
        values = {c.value for c in ChannelType}
        assert "SECURE" in values
        assert "OPEN" in values
        assert "ENCRYPTED" in values

    def test_message_status_values(self):
        from cure_oracle.transceiver_engine import MessageStatus
        values = {s.value for s in MessageStatus}
        assert "DELIVERED" in values
        assert "INTERCEPTED" in values
        assert "BLOCKED" in values
        assert "PENDING" in values

    def test_alliance_pair_values(self):
        from cure_oracle.transceiver_engine import AlliancePair
        values = {p.value for p in AlliancePair}
        assert "CAMERAMAN_ACTIVIST" in values
        assert "SUPER_NINJA_KIRAL" in values
        assert "N_ACTIVIST" in values

    def test_disruption_type_values(self):
        from cure_oracle.transceiver_engine import DisruptionType
        values = {d.value for d in DisruptionType}
        assert "NOISE_INJECT" in values
        assert "SIGNAL_BLOCK" in values
        assert "DECOY_SIGNAL" in values

    def test_open_channel(self):
        from cure_oracle.transceiver_engine import (
            TransceiverSession, AlliancePair, ChannelType,
        )
        s = TransceiverSession(session_id="ch-test")
        ch = s.open_channel(
            AlliancePair.CAMERAMAN_ACTIVIST,
            "P_CJ", "CAMERAMAN_JR", "P_AV", ChannelType.SECURE,
        )
        assert ch.pair == AlliancePair.CAMERAMAN_ACTIVIST
        assert ch.channel_type == ChannelType.SECURE
        assert ch.is_discovered is False

    def test_send_message_delivered(self):
        from cure_oracle.transceiver_engine import (
            TransceiverSession, AlliancePair, ChannelType, MessageStatus,
        )
        s = TransceiverSession(session_id="msg-test")
        ch = s.open_channel(AlliancePair.CAMERAMAN_ACTIVIST,
                            "P_CJ", "CAMERAMAN_JR", "P_AV", ChannelType.SECURE)
        msg = s.send_message(ch.channel_id, "P_CJ", "CAMERAMAN_JR",
                             "test content", MessageStatus.DELIVERED)
        assert msg.status == MessageStatus.DELIVERED
        assert msg.is_safe() is True
        assert ch.message_count == 1

    def test_intercept_message_within_range(self):
        from cure_oracle.transceiver_engine import (
            TransceiverSession, AlliancePair, ChannelType, MessageStatus,
        )
        s = TransceiverSession(session_id="intercept-test")
        ch = s.open_channel(AlliancePair.SUPER_NINJA_KIRAL,
                            "P_SN", "SUPER_NINJA", "P_K", ChannelType.ENCRYPTED)
        msg = s.send_message(ch.channel_id, "P_SN", "SUPER_NINJA",
                             "secret", MessageStatus.DELIVERED)
        rec = s.intercept_message("P_N", "N", msg.msg_id, spk_range_used=2)
        assert rec is not None
        assert msg.status == MessageStatus.INTERCEPTED
        assert ch.is_discovered is True
        assert ch.discovered_by == "P_N"

    def test_intercept_message_out_of_range_fails(self):
        from cure_oracle.transceiver_engine import (
            TransceiverSession, AlliancePair, ChannelType, MessageStatus,
        )
        s = TransceiverSession(session_id="intercept-fail-test")
        ch = s.open_channel(AlliancePair.SUPER_NINJA_KIRAL,
                            "P_SN", "SUPER_NINJA", "P_K", ChannelType.ENCRYPTED)
        msg = s.send_message(ch.channel_id, "P_SN", "SUPER_NINJA",
                             "secret", MessageStatus.DELIVERED)
        rec = s.intercept_message("P_N", "N", msg.msg_id, spk_range_used=4)
        assert rec is None
        assert msg.status == MessageStatus.DELIVERED  # unchanged

    def test_disrupt_channel_blocks_pending(self):
        from cure_oracle.transceiver_engine import (
            TransceiverSession, AlliancePair, ChannelType,
            MessageStatus, DisruptionType,
        )
        s = TransceiverSession(session_id="disrupt-test")
        ch = s.open_channel(AlliancePair.CAMERAMAN_ACTIVIST,
                            "P_CJ", "CAMERAMAN_JR", "P_AV", ChannelType.SECURE)
        s.send_message(ch.channel_id, "P_CJ", "CAMERAMAN_JR",
                       "pending msg", MessageStatus.PENDING)
        rec = s.disrupt_channel("P_PS", "PHANTOM_SPY", ch.channel_id,
                                DisruptionType.NOISE_INJECT)
        assert rec.messages_blocked == 1
        blocked_msgs = [m for m in s.messages if m.status == MessageStatus.BLOCKED]
        assert len(blocked_msgs) == 1

    def test_message_is_safe_false_when_intercepted(self):
        from cure_oracle.transceiver_engine import TransceiverMessage, MessageStatus
        msg = TransceiverMessage(
            msg_id="x", channel_id="c", sender_id="p",
            sender_role="SUPER_NINJA", content_hash="abc",
            status=MessageStatus.INTERCEPTED, tick=0,
        )
        assert msg.is_safe() is False

    def test_default_session_summary(self):
        s = _session()
        summary = s.get_session_summary()
        assert summary["total_channels"] == 2
        assert summary["discovered_channels"] == 1    # ch2 discovered by N
        assert summary["total_messages"] == 4         # msg1 + msg2 + msg3 + msg4
        assert summary["intercepted_messages"] == 1   # msg3 intercepted by N
        assert summary["blocked_messages"] == 1       # msg4 blocked by PhantomSpy
        assert summary["total_interceptions"] == 1
        assert summary["total_disruptions"] == 1

    def test_to_dict_has_all_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "session_summary", "channels", "messages",
                    "interceptions", "disruptions", "session_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 29


# ── TestTransceiverEngineEndpoint ─────────────────────────────────────────────

class TestTransceiverEngineEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/transceiver/network."""

    def test_transceiver_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_transceiver_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/transceiver/network")
        assert resp.status_code in (401, 403, 422)

    def test_transceiver_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        summary = resp.json().get("session_summary", {})
        assert summary["total_channels"] == 2
        assert summary["discovered_channels"] == 1
        assert summary["total_messages"] == 4
        assert summary["intercepted_messages"] == 1
        assert summary["blocked_messages"] == 1
        assert summary["total_interceptions"] == 1
        assert summary["total_disruptions"] == 1

    def test_channels_pair_types(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        channels = resp.json().get("channels", [])
        pairs = {c["pair"] for c in channels}
        assert "CAMERAMAN_ACTIVIST" in pairs
        assert "SUPER_NINJA_KIRAL" in pairs
        types = {c["channel_type"] for c in channels}
        assert "SECURE" in types
        assert "ENCRYPTED" in types

    def test_interception_record(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        recs = resp.json().get("interceptions", [])
        assert len(recs) == 1
        assert recs[0]["interceptor_role"] == "N"
        assert recs[0]["spk_range_used"] <= 3

    def test_disruption_record(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        recs = resp.json().get("disruptions", [])
        assert len(recs) == 1
        assert recs[0]["disruption_type"] == "NOISE_INJECT"
        assert recs[0]["messages_blocked"] >= 1

    def test_message_statuses(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/transceiver/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        msgs = resp.json().get("messages", [])
        statuses = [m["status"] for m in msgs]
        assert "DELIVERED" in statuses
        assert "INTERCEPTED" in statuses
        assert "BLOCKED" in statuses

    def test_version_endpoint_has_transceiver(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "transceiver" in resp.json().get("endpoint_map", {})
