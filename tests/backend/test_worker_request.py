import hashlib
import hmac
import json
import pathlib
import pytest

from python_vm_api import cure_bridge as cb, nonce_store as ns

ROOT = pathlib.Path(__file__).resolve().parents[2]
V = json.loads((ROOT / "schema/JSON/handshake_hmac_vector.json").read_text())
KEY = b"0123456789abcdef-worker-key-for-tests"
NOW = 1798261200.0


def signed(payload, key=KEY):
    body = json.dumps(payload, separators=(",", ":")).encode()
    return body, hmac.new(key, body, hashlib.sha256).hexdigest()


def payload(nonce="worker-nonce-0000000001"):
    return cb.build_handshake(b"mail", "cert_20261226_001", nonce, now=NOW)


def test_the_shared_vector_verifies_here_and_is_labelled_test_only():
    assert "TEST VECTOR ONLY" in V["note"]
    assert cb.verify_worker_signature(V["body_utf8"].encode(), V["signature_hex"], V["key_utf8"].encode())
    assert V["signature_hex"] == hmac.new(V["key_utf8"].encode(), V["body_utf8"].encode(), hashlib.sha256).hexdigest()


@pytest.mark.parametrize("sig", ["", "xyz", "A" * 64, "0" * 63, "0" * 65, None, 5])
def test_malformed_signatures_fail(sig):
    assert cb.verify_worker_signature(b"{}", sig, KEY) is False


def test_short_or_wrong_keys_and_changed_bodies_fail():
    body, sig = signed(payload())
    assert cb.verify_worker_signature(body, sig, KEY)
    assert not cb.verify_worker_signature(body + b" ", sig, KEY)
    assert not cb.verify_worker_signature(body, sig, b"another-key-another-key-0000")
    assert not cb.verify_worker_signature(body, sig, b"short")
    assert not cb.verify_worker_signature("text", sig, KEY)


def test_a_good_request_is_accepted_once_and_a_replay_is_refused(tmp_path):
    s = ns.SqliteNonceStore(tmp_path / "n.sqlite3", 400)
    body, sig = signed(payload())
    r = cb.handle_worker_request(body, sig, KEY, s, now=NOW)
    assert r["accepted"] is True and r["isProvisional"] is True
    assert cb.handle_worker_request(body, sig, KEY, s, now=NOW)["reasons"] == ["nonce_replay"]


def test_unauthenticated_requests_never_reach_parsing_or_the_nonce_store():
    class Boom:
        ttl = 400

        def check_and_record(self, *a, **k):
            raise AssertionError("the nonce store was touched")
    body, sig = signed(payload())
    assert cb.handle_worker_request(body, "0" * 64, KEY, Boom(), now=NOW)["reasons"] == ["bad_signature"]
    assert cb.handle_worker_request(body, sig, b"wrong-key-wrong-key-wrong", Boom(), now=NOW)["reasons"] == ["bad_signature"]
    big = b"x" * (cb.MAX_REQUEST_BYTES + 1)
    assert cb.handle_worker_request(big, hmac.new(KEY, big, hashlib.sha256).hexdigest(), KEY, Boom(), now=NOW)["reasons"] == ["request_too_large"]
    assert cb.handle_worker_request("text", sig, KEY, Boom(), now=NOW)["reasons"] == ["request_too_large"]


def test_a_correctly_signed_but_bad_payload_is_still_refused_by_the_contract(tmp_path):
    s = ns.InMemoryNonceStore(400)
    p = payload()
    p["guardrails"]["allow_raw_secrets"] = True
    body, sig = signed(p)
    assert cb.handle_worker_request(body, sig, KEY, s, now=NOW)["accepted"] is False
    raw = b"not json"
    assert cb.handle_worker_request(raw, hmac.new(KEY, raw, hashlib.sha256).hexdigest(), KEY, s, now=NOW)["reasons"] == ["not_json"]
    raw = b"\xff\xfe"
    assert cb.handle_worker_request(raw, hmac.new(KEY, raw, hashlib.sha256).hexdigest(), KEY, s, now=NOW)["reasons"] == ["not_json"]


def test_source_never_logs_the_key():
    src = (ROOT / "python_vm_api/cure_bridge.py").read_text()
    tail = src[src.index("# ---- the mail worker's request"):]
    for bad in ("print(", "logging", "repr(key", "str(key", "environ", "getenv"):
        assert bad not in tail, bad
