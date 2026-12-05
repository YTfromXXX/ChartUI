"""tests/backend/test_zkp_network.py — ZKP Role Concealment + Transceiver Network tests.

cure-{era}-r19 — B地点第二十二画面 (Phase AA) — 24 tests in 2 classes:
  TestZkpNetworkModule     (16) — unit tests for zkp_network.py
  TestZkpNetworkEndpoint    (8) — FastAPI GET /candy/zkp/network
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

def _session(session_id: str = "zkp-test-00"):
    from cure_oracle.zkp_network import default_zkp_session
    return default_zkp_session(session_id)


def _app():
    from fastapi import FastAPI
    from cure_oracle.qpu_router import router
    app = FastAPI()
    app.include_router(router)
    return app


# ── TestZkpNetworkModule ──────────────────────────────────────────────────────

class TestZkpNetworkModule:
    """Unit tests for cure_oracle/zkp_network.py."""

    def test_current_rev_is_19(self):
        from cure_oracle.zkp_network import CURRENT_REV
        assert CURRENT_REV == 19

    def test_zkp_hash_rounds_is_8(self):
        from cure_oracle.zkp_network import ZKP_HASH_ROUNDS
        assert ZKP_HASH_ROUNDS == 8

    def test_max_channels_is_3(self):
        from cure_oracle.zkp_network import MAX_CHANNELS
        assert MAX_CHANNELS == 3

    def test_amagi_principle_contains_nihongo(self):
        from cure_oracle.zkp_network import AMAGI_PRINCIPLE
        assert "日常" in AMAGI_PRINCIPLE
        assert "視点" in AMAGI_PRINCIPLE

    def test_build_commitment_verify_pass(self):
        from cure_oracle.zkp_network import build_commitment
        c = build_commitment("PlayerA", "KIRAL", "nonce123")
        assert c.verify("KIRAL", "nonce123") is True

    def test_build_commitment_verify_fail_wrong_role(self):
        from cure_oracle.zkp_network import build_commitment
        c = build_commitment("PlayerA", "KIRAL", "nonce123")
        assert c.verify("L", "nonce123") is False

    def test_build_commitment_status_hidden(self):
        from cure_oracle.zkp_network import ZkpStatus, build_commitment
        c = build_commitment("PlayerB", "N", "abc")
        assert c.status == ZkpStatus.HIDDEN

    def test_commit_and_reveal(self):
        from cure_oracle.zkp_network import ZkpStatus
        s = _session()
        # Player_L has nonce = "L"[::-1] = "L"
        c = s.commitments["Player_L"]
        revealed = c.reveal("L")
        assert revealed == "L"
        assert c.status == ZkpStatus.REVEALED

    def test_default_session_has_10_commitments(self):
        s = _session()
        assert len(s.commitments) == 10

    def test_default_session_has_3_channels(self):
        s = _session()
        assert len(s.channels) == 3

    def test_channel_send_and_message_count(self):
        s = _session()
        ch = list(s.channels.values())[0]
        player = ch.player_a
        s.channels[ch.channel_id].send(player, "secret message", tick=1)
        assert len(ch.messages) == 1

    def test_jam_channel_state(self):
        from cure_oracle.zkp_network import ChannelState
        s = _session()
        ch = list(s.channels.values())[0]
        s.jam_channel(ch.channel_id, "Player_Mello")
        assert ch.state == ChannelState.JAMMED
        assert ch.jamming_source == "Player_Mello"

    def test_identity_card_theft_compromises_commitment(self):
        from cure_oracle.zkp_network import IdentityCardState, ZkpStatus
        s = _session()
        # card-004 (Activist) already stolen by SuperNinja in default session
        card = s.identity_cards["card-004"]
        assert card.state == IdentityCardState.STOLEN
        assert card.holder_id == "Player_SuperNinja"
        assert s.commitments["Player_Activist"].status == ZkpStatus.COMPROMISED

    def test_n_special_abilities_both_activated(self):
        from cure_oracle.zkp_network import SurveillanceMode
        s = _session()
        types = {a.ability_type for a in s.n_abilities}
        assert SurveillanceMode.SPK_TAILING in types
        assert SurveillanceMode.DOLLAR_BILL_DISTRACTION in types
        for a in s.n_abilities:
            assert a.activated is True

    def test_zkp_summary_has_expected_keys(self):
        s = _session()
        summary = s.get_zkp_summary()
        for key in ("total", "hidden", "revealed", "compromised",
                    "amagi_principle", "hash_rounds"):
            assert key in summary, f"missing key: {key}"
        assert summary["total"] == 10
        assert summary["hash_rounds"] == 8

    def test_to_dict_has_all_top_level_keys(self):
        s = _session()
        d = s.to_dict()
        for key in ("spec_rev", "rev", "session_id", "tick",
                    "zkp_summary", "commitments", "channels",
                    "identity_cards", "n_abilities", "stolen_cards", "zkp_log"):
            assert key in d, f"missing key: {key}"
        assert d["rev"] == 19


# ── TestZkpNetworkEndpoint ────────────────────────────────────────────────────

class TestZkpNetworkEndpoint:
    """FastAPI integration tests for GET /api/v1/qpu/candy/zkp/network."""

    def test_zkp_200_ok(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200

    def test_zkp_requires_token(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/zkp/network")
        assert resp.status_code in (401, 403, 422)

    def test_zkp_has_zkp_summary(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "zkp_summary" in data
        assert data["zkp_summary"]["total"] == 10

    def test_zkp_has_channels(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        channels = resp.json().get("channels", {})
        assert len(channels) == 3

    def test_zkp_has_stolen_cards(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        stolen = resp.json().get("stolen_cards", [])
        assert len(stolen) >= 1
        assert stolen[0]["state"] == "STOLEN"

    def test_zkp_jam_channel_param(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123", "jam_channel": True},
        )
        assert resp.status_code == 200
        channels = resp.json().get("channels", {})
        states = [ch["state"] for ch in channels.values()]
        assert "JAMMED" in states

    def test_zkp_n_abilities_in_response(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get(
            "/api/v1/qpu/candy/zkp/network",
            params={"token": "testtoken123"},
        )
        assert resp.status_code == 200
        abilities = resp.json().get("n_abilities", [])
        assert len(abilities) == 2
        types = {a["ability_type"] for a in abilities}
        assert "SPK_TAILING" in types
        assert "DOLLAR_BILL_DISTRACTION" in types

    def test_version_endpoint_has_zkp_network(self):
        client = TestClient(_app(), raise_server_exceptions=False)
        resp = client.get("/api/v1/qpu/candy/sonnet/version", params={"mente_total": 0.0})
        assert resp.status_code == 200
        assert "zkp_network" in resp.json().get("endpoint_map", {})
