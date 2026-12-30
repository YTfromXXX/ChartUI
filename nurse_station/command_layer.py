#!/usr/bin/env python3
"""The emergency command layer: when (and only when) a department command may even be PUT IN FRONT OF a human, and what it must carry.

Levels:  L0 notify, L1 propose (a plan, `executed: false`), L2 approve (one trusted human signature), L3 break-glass (two DISTINCT trusted human signatures).
Nurse characters never hold L2 or L3. A command envelope is eligible only at L2 or L3 and is checked here against: the department's verb allow-list, plain-word arguments,
the time window, trusted Ed25519 public keys (never an e-mail address as identity), and a one-time nonce. The result is a REVIEW decision: `executed` is ALWAYS false.
Nothing in this module starts a process, opens a connection or touches a server: running an approved command is a separate, human-operated step (the Plan Approver
extension in ple-harness for plans; your own shell for operations). E-mail is only a way to tell a human that a command is waiting; a mail never carries or triggers one.
"""
import base64
import json
import re
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

DOMAIN = b"nurse-command/1\n"
LEVELS = ("L0", "L1", "L2", "L3")
NEEDS = {"L2": 1, "L3": 2}
MAX_AGE_S, MAX_FUTURE_S = 300, 30
NONCE = re.compile(r"^[A-Za-z0-9_-]{16,128}$")
ARG = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")
REASON = re.compile(r"^[A-Za-z0-9 ,.'_-]{1,120}$")
ALLOWED = {
    "cloud-vultr-server-ops": ("status", "snapshot", "restart-proxy", "rotate-log"),
    "cloud-apollo-graph-server": ("status", "reload-schema", "clear-cache"),
}
KEYS = {"format", "dept", "verb", "args", "level", "nonce", "issued_at", "reason"}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def signing_bytes(envelope):
    return DOMAIN + canon(envelope).encode("utf-8")


def _valid_signers(envelope, signatures, trusted):
    msg, seen = signing_bytes(envelope), set()
    for s in signatures if isinstance(signatures, list) else []:
        try:
            pub, sig = s["pub"], _b64d(s["sig"])
            if pub in trusted and len(sig) == 64:
                Ed25519PublicKey.from_public_bytes(_b64d(pub)).verify(sig, msg)
                seen.add(pub)
        except (KeyError, TypeError, ValueError, InvalidSignature):
            continue
    return seen


def evaluate(envelope, signatures, trusted_pubs, nonce_store, now=None):
    """Returns {decision: REVIEW | REJECT, reasons, needs, executed: False}. The nonce is consumed only when everything else holds."""
    reasons = []
    out = {"decision": "REJECT", "reasons": reasons, "needs": None, "executed": False, "isProvisional": True}
    if not isinstance(envelope, dict) or set(envelope) != KEYS or envelope.get("format") != "nurse-command/1":
        reasons.append("malformed_envelope")
        return out
    dept, verb, args, level = envelope["dept"], envelope["verb"], envelope["args"], envelope["level"]
    if level not in LEVELS:
        reasons.append("unknown_level")
    elif level not in NEEDS:
        reasons.append("level_not_eligible_for_commands")             # L0 and L1 only notify or propose
    else:
        out["needs"] = NEEDS[level]
    if dept not in ALLOWED or verb not in ALLOWED.get(dept, ()):
        reasons.append("verb_not_allowed_for_department")
    if not (isinstance(args, list) and len(args) <= 3 and all(isinstance(a, str) and ARG.match(a) for a in args)):
        reasons.append("bad_arguments")
    if not (isinstance(envelope["reason"], str) and REASON.match(envelope["reason"])):
        reasons.append("bad_reason")
    if not (isinstance(envelope["nonce"], str) and NONCE.match(envelope["nonce"])):
        reasons.append("bad_nonce")
    t = time.time() if now is None else float(now)
    ia = envelope["issued_at"]
    if type(ia) is not int or not -MAX_FUTURE_S <= t - ia <= MAX_AGE_S:
        reasons.append("outside_time_window")
    if reasons:
        return out
    ttl = getattr(nonce_store, "ttl", None)
    if ttl is not None and ttl < MAX_AGE_S + MAX_FUTURE_S:
        raise ValueError("the nonce store's TTL must outlive the time window")
    if len(_valid_signers(envelope, signatures, set(trusted_pubs))) < out["needs"]:
        reasons.append("not_enough_trusted_signatures")
        return out
    if not nonce_store.check_and_record(envelope["nonce"], t):
        reasons.append("nonce_replay")
        return out
    out["decision"] = "REVIEW"
    return out
