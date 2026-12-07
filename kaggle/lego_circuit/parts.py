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


# --- the 6-byte frame (48 bit): what passes through the "hole" of the octagon device ---
LANES = {"METAL": 0, "ANIMAL": 1, "CRYPTO": 2, "META": 3}
PHASES = {"PEG_IN": 0, "PEG_OUT": 1, "CUT_THROUGH": 2, "VERIFY_OK": 3, "VERIFY_WARN": 4}


def frame_pack(lane: str, phase: str, intensity: int, coord: int = 0) -> bytes:
    """Byte0 lane, Byte1 phase, Byte2-3 intensity (0..65535), Byte4-5 check.

    ``coord`` (0..255) is folded into the check: check = sha256(b0..b3 + coord)[:2].
    Only the check is sent, so the grid coordinate stays recoverable only by trying values."""
    if not 0 <= intensity <= 0xFFFF or not 0 <= coord <= 0xFF:
        raise ValueError("intensity 0..65535, coord 0..255")
    head = bytes([LANES[lane], PHASES[phase]]) + intensity.to_bytes(2, "big")
    return head + hashlib.sha256(head + bytes([coord])).digest()[:2]


def frame_unpack(frame: bytes, coord: int = 0) -> dict:
    if len(frame) != 6:
        raise ValueError("a frame is exactly 6 bytes")
    head = frame[:4]
    ok = hashlib.sha256(head + bytes([coord])).digest()[:2] == frame[4:]
    inv_l = {v: k for k, v in LANES.items()}
    inv_p = {v: k for k, v in PHASES.items()}
    return {"lane": inv_l.get(head[0]), "phase": inv_p.get(head[1]),
            "intensity": int.from_bytes(head[2:], "big"), "check_ok": ok}


# --- authorship statement: sign the hash of a paper, publish the public key ---
def sign_document(key, text: bytes, title: str) -> dict:
    """Proves who wrote a document. It grants no access to anyone and is not an identity check."""
    rec = {"title": title, "sha256": hashlib.sha256(text).hexdigest()}
    return {"rec": rec, "pub": key.public.hex(), "sig": sigma2.sign_bytes(key, _msg(rec)).hex()}


def verify_document(signed: dict, text: bytes) -> bool:
    rec = signed["rec"]
    return (rec["sha256"] == hashlib.sha256(text).hexdigest() and
            sigma2.verify_bytes(bytes.fromhex(signed["pub"]), bytes.fromhex(signed["sig"]), _msg(rec)))
