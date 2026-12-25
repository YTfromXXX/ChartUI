import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import pytest

pytest.importorskip("cryptography")
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = pathlib.Path(__file__).resolve().parents[2]
V = json.load(open(ROOT / "docs/mobile/conformance_vectors.json", encoding="utf-8"))


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def ok(pub_b64, sig_b64, msg):
    try:
        Ed25519PublicKey.from_public_bytes(b64d(pub_b64)).verify(b64d(sig_b64), msg)
        return True
    except InvalidSignature:
        return False


def test_vectors_regenerate_identically(tmp_path):
    out = tmp_path / "v.json"
    subprocess.run([sys.executable, str(ROOT / "tools/make_vectors.py"), str(out)], check=True, capture_output=True)
    assert out.read_text(encoding="utf-8") == (ROOT / "docs/mobile/conformance_vectors.json").read_text(encoding="utf-8")


def test_luna6_chain_with_plain_hashlib():
    prev = V["luna6_chain"]["genesis_prev"]
    for item in V["luna6_chain"]["entries"]:
        e = item["entry"]
        body = {k: v for k, v in e.items() if k != "hash"}
        assert item["canonical_json_of_line_without_hash"] == canon(body)
        assert item["file_line"] == canon(e) and "\n" not in item["file_line"]
        assert e["prev"] == prev and e["hash"] == sha(canon(body))
        assert e["query_sha256"] == sha(e["query"]) and e["answer_sha256"] == sha(e["answer"])
        prev = e["hash"]
    q = V["luna6_chain"]["entries"][2]["entry"]["query"]
    assert "<" in q and "&" in q and "/" in q and '"' in q                    # the escaping traps are in the vector
    assert "\\u" not in V["luna6_chain"]["entries"][0]["file_line"] and "第7拍" in V["luna6_chain"]["entries"][0]["file_line"]


def test_paper_signatures_with_plain_ed25519():
    p = V["paper_signature"]
    digest = hashlib.sha256((p["domain_prefix_utf8"] + p["text"]).encode("utf-8")).hexdigest()
    assert digest == p["digest_hex"]
    msg = (p["domain_prefix_utf8"] + digest).encode("utf-8")
    assert len(p["signatures"]) == 2 and len(set(p["public_keys_b64"])) == 2
    for s, pub in zip(p["signatures"], p["public_keys_b64"]):
        prefix, spub, ssig = s.split(":")
        assert prefix == p["sigma_prefix"] and spub == pub and len(b64d(ssig)) == 64 and len(b64d(spub)) == 32
        assert ok(spub, ssig, msg)
    tampered = (p["domain_prefix_utf8"] + hashlib.sha256((p["domain_prefix_utf8"] + p["tampered_text"]).encode()).hexdigest()).encode()
    assert not any(ok(s.split(":")[1], s.split(":")[2], tampered) for s in p["signatures"])
    assert p["expected"] == {"valid_distinct_signers": 2, "status": "dual_signed"} and p["expected_after_tamper"]["status"] == "draft"


def test_handover_with_plain_ed25519():
    h = V["handover"]
    body = canon({"role": h["role"], "from": h["from_pub_b64"], "to": h["to_pub_b64"], "note": h["note"]})
    assert body == h["message_canonical_body"]
    msg = (h["domain_prefix_utf8"] + body).encode("utf-8")
    _, pub_old, sig_old = h["sig_old"].split(":")
    _, pub_new, sig_new = h["sig_new"].split(":")
    assert pub_old == h["from_pub_b64"] and pub_new == h["to_pub_b64"] and pub_old != pub_new
    assert ok(pub_old, sig_old, msg) and ok(pub_new, sig_new, msg)
    assert not ok(pub_new, sig_old, msg)                                            # one holder's signature does not stand in for the other
    changed = (h["domain_prefix_utf8"] + canon({"role": h["role"], "from": h["from_pub_b64"], "to": h["to_pub_b64"], "note": "changed"})).encode()
    assert not ok(pub_old, sig_old, changed)


def test_vectors_say_they_are_test_only():
    assert "TEST VECTORS ONLY" in V["warning"]
    assert "never use them for a real signature" in (ROOT / "docs/mobile/README.md").read_text(encoding="utf-8")
