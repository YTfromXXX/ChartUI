"""White-paper bundle with a two-signer rule, and a key hand-over statement.

Only public keys and signatures ever appear here. A private key is never
read, stored or passed on by this module; `sign_*` take a Key object the
signer holds on their own machine. Signatures say "this key holder vouches
for these exact bytes"; they say nothing about who the key holder is.
"""
import hashlib
import json

from ppc_sdk import sigma2
from . import freedom

STATUS_DRAFT = "draft"
STATUS_DUAL = "dual_signed"


def make_bundle(title, text, version="0.1"):
    return {"format": "whitepaper/1", "title": title, "version": version, "text": text, "signatures": []}


def sign(bundle, key):
    return freedom.sign_paper(bundle, key)


def status(bundle, min_signers=2):
    ids = freedom.valid_signers(bundle)
    return {"status": STATUS_DUAL if len(ids) >= min_signers else STATUS_DRAFT,
            "signers": sorted(ids), "needed": min_signers,
            "digest": freedom.paper_digest(bundle.get("text", ""))}


HAND_DOMAIN = b"genesis-mesh/handover/1\n"


def handover_message(role, old_pub_b64, new_pub_b64, note=""):
    body = json.dumps({"role": role, "from": old_pub_b64, "to": new_pub_b64, "note": note},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return HAND_DOMAIN + body.encode("utf-8")


def sign_handover(msg, key):
    sig = sigma2.sign_bytes(key, msg)
    return "%s:%s:%s" % (sigma2.PREFIX, sigma2._b64(key.public), sigma2._b64(sig))


def verify_handover(msg, sig_old, sig_new, old_pub_b64, new_pub_b64):
    """A hand-over is valid only if BOTH the outgoing and the incoming holder signed this exact statement."""
    for s, want in ((sig_old, old_pub_b64), (sig_new, new_pub_b64)):
        try:
            pub, sig = sigma2.parse(s)
        except ValueError:
            return False
        if sigma2._b64(pub) != want or not sigma2.verify_bytes(pub, sig, msg):
            return False
    return old_pub_b64 != new_pub_b64
