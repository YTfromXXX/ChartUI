"""LEGO part analysis with dynamic signatures (teaching model, not chain data).

Each LEGO part of the toy circuit is described by a small record. "Dynamic" here means
the signature covers a fresh challenge (nonce + tick + expiry), so an old signed record
cannot be replayed as a new one. Signing uses the σ2 Ed25519 key of ppc_sdk.sigma2.

Not MWEB: real MWEB kernels use Schnorr-type signatures over hidden amounts. This only
shows the idea (sign what you can see, bind it to a challenge, check offline).
"""
from __future__ import annotations

import hashlib
import json

from ppc_sdk import sigma2

# part id -> role in the 6-byte toy circuit (illustration only)
PARTS = {
    "brick_2x4": "wire",
    "plate_1x2": "gate",
    "tile_1x1": "input",
    "round_1x1": "output",
    "slope_2x2": "peg-in",
    "technic_pin": "peg-out",
}


def fingerprint(part: str, six: bytes) -> str:
    """6-byte circuit state of a part, as a short hash (public, structural)."""
    if len(six) != 6:
        raise ValueError("circuit state is exactly 6 bytes")
    return hashlib.sha256(part.encode() + b"\0" + six).hexdigest()[:16]


def _msg(rec: dict) -> bytes:
    return json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()


def sign_part(key, part: str, six: bytes, nonce: str, tick: int, ttl: int = 8) -> dict:
    if part not in PARTS:
        raise ValueError("unknown part")
    rec = {"part": part, "role": PARTS[part], "fp": fingerprint(part, six),
           "nonce": nonce, "tick": tick, "expires": tick + ttl}
    return {"rec": rec, "pub": key.public.hex(),
            "sig": sigma2.sign_bytes(key, _msg(rec)).hex()}


def verify_part(signed: dict, now: int, expect_nonce: str) -> str:
    """ok | bad-signature | replay | expired — checked offline."""
    rec = signed["rec"]
    if not sigma2.verify_bytes(bytes.fromhex(signed["pub"]), bytes.fromhex(signed["sig"]), _msg(rec)):
        return "bad-signature"
    if rec["nonce"] != expect_nonce:
        return "replay"
    return "expired" if now > rec["expires"] else "ok"
