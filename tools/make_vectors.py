#!/usr/bin/env python3
"""Conformance vectors for ports of the luna-6 memory chain and the sigma2 paper/hand-over signatures (Go, Swift, ...).

  python tools/make_vectors.py [out.json]      default: docs/mobile/conformance_vectors.json
The signing seed below is a TEST VECTOR derived from a public phrase. It protects nothing and must never be used for a real signature.
A port is correct when it reproduces every `expected` value byte for byte and verifies every signature here.
"""
import base64
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datasets.teaching_corpus import freedom, luna6_memory as lm, whitepaper as wp  # noqa: E402
from ppc_sdk import sigma2  # noqa: E402

SEED_PHRASE = "sig2-conformance-test-vector-only"
OUT = ROOT / "docs/mobile/conformance_vectors.json"


def key(phrase):
    return sigma2.key_from_private(hashlib.sha256(phrase.encode()).digest())


def build():
    # ---- luna-6 hash chain (three exchanges, fixed clock) ----
    entries, prev = [], lm.GENESIS
    for i, (q, a) in enumerate([("第7拍 山", "answer one\n[mode: luna-6 / offline-deterministic / no-api-quota-used]"), ("zzzz", "no source: 出典なし"), ("<tag> & \"quote\" / slash", "ok")]):
        e = {"seq": i, "ts": "2026-12-25T00:00:00Z", "mode": "luna-6", "query": q, "query_sha256": lm._sha(q), "answer": a,
             "answer_sha256": lm._sha(a), "prev": prev}
        e["hash"] = lm.line_hash(e)
        prev = e["hash"]
        entries.append({"entry": e, "canonical_json_of_line_without_hash": lm._canon({k: v for k, v in e.items() if k != "hash"}),
                        "file_line": lm._canon(e)})
    # ---- white paper two-signer rule ----
    k1, k2 = key(SEED_PHRASE + "-A"), key(SEED_PHRASE + "-B")
    text = "conformance text 日本語 ✓\nsecond line"
    b = wp.make_bundle("conformance", text)
    b = wp.sign(wp.sign(b, k1), k2)
    pub = lambda k: sigma2._b64(k.public)
    # ---- hand-over statement ----
    msg = wp.handover_message("white-paper-frame", pub(k1), pub(k2), "to the next holder")
    h_old, h_new = wp.sign_handover(msg, k1), wp.sign_handover(msg, k2)
    return {
        "format": "sig2-conformance/1",
        "warning": "TEST VECTORS ONLY. The seeds are derived from public phrases and protect nothing.",
        "canonical_json_rules": "UTF-8, object keys sorted by Unicode code point, separators ',' and ':' without spaces, non-ASCII characters written as themselves "
                                "(no \\u escapes), no HTML escaping of < > &, no escaping of '/', integers and strings and null only.",
        "luna6_chain": {"genesis_prev": lm.GENESIS, "line_hash": "sha256 (hex) of the canonical JSON of the line without the 'hash' field",
                        "sha256_of_text": "sha256 (hex) of the UTF-8 bytes", "entries": entries},
        "paper_signature": {
            "domain_prefix_utf8": freedom.DOMAIN.decode(), "digest": "sha256(domain_prefix + text) as lowercase hex",
            "signed_message": "domain_prefix + digest_hex (UTF-8 bytes); Ed25519 signature over those bytes",
            "sigma_format": "<prefix>:<public key b64>:<signature b64>; b64 = base64url (alphabet - and _) without = padding; Ed25519 public key 32 bytes, signature 64 bytes", "sigma_prefix": sigma2.PREFIX,
            "text": text, "digest_hex": freedom.paper_digest(text), "signatures": b["signatures"],
            "public_keys_b64": [pub(k1), pub(k2)], "key_ids": [k1.id, k2.id],
            "expected": {"valid_distinct_signers": 2, "status": "dual_signed"},
            "tampered_text": text + "x", "expected_after_tamper": {"valid_distinct_signers": 0, "status": "draft"}},
        "handover": {
            "domain_prefix_utf8": wp.HAND_DOMAIN.decode(), "role": "white-paper-frame", "from_pub_b64": pub(k1), "to_pub_b64": pub(k2), "note": "to the next holder",
            "message_canonical_body": json.dumps({"role": "white-paper-frame", "from": pub(k1), "to": pub(k2), "note": "to the next holder"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
            "sig_old": h_old, "sig_new": h_new, "expected_valid": True,
            "rejects": ["the same signature in both slots", "a changed note", "from == to"]}}


def main(out=OUT):
    pathlib.Path(out).write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
