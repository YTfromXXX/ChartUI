"""gridnode/1: a signed grid-node update whose label is a blinded commitment instead of a bare hash.

Replaces the design notes' `str_hash` (sha256 of a small label, invertible by a dictionary; see docs/papers/2026-12_hash_concealment.md).
The player commits to the label with 128 secret random bits and signs the claim with their own sigma2 key. The OS keeps public keys, the
commitment and a nonce ledger; it never sees the label or the blinder unless the player chooses to open the commitment. Numpy-free.
Signed bytes: b"gridnode/1 sigma2\\0" + canonical JSON of the claim without `sigma`.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets

from .exercise_claim import ClaimError, canon

FORMAT = "gridnode/1"
DOMAIN = b"gridnode/1 sigma2\x00"
COMMIT_DOMAIN = b"hashconceal/1 commit\x00"          # same construction as kaggle/lego_circuit/hash_conceal.py
BODY_KEYS = {"format", "game", "cell", "color", "commit", "merkle_root", "nonce", "iat"}
GAMES = {"SPIRAL_FAIRY": "G", "FAIRY_LIFE_GAME": "L"}
LABELS = {"S": ("SWEET", "FLOWERY", "FRUITY"), "R": ("SOUR", "CITRUS", "DAIRY"),
          "B": ("BITTER", "NUTTY", "VEGETAL"), "P": ("SPICY", "WARM", "SHARP")}
_HEX64, _COMMIT, _NONCE, _CELL = re.compile(r"^[0-9a-f]{64}$"), re.compile(r"^c1:[0-9a-f]{64}$"), re.compile(r"^[0-9a-f]{16,32}$"), re.compile(r"^([GL])_([0-7])_([0-4])$")
WINDOW = 600


def commit(label: str, r: bytes | None = None) -> tuple[str, bytes]:
    """Returns ("c1:<hex>", blinder). The blinder stays with the player."""
    r = r if r is not None else secrets.token_bytes(16)
    if len(r) < 16:
        raise ClaimError("blinder must be at least 128 bits")
    b = label.encode()
    return "c1:" + hashlib.sha256(COMMIT_DOMAIN + len(b).to_bytes(2, "big") + b + r).hexdigest(), r


def make(game: str, cell: str, color: str, commitment: str, merkle_root: str, iat: int, nonce: str | None = None) -> dict:
    return validate({"format": FORMAT, "game": game, "cell": cell, "color": color, "commit": commitment, "merkle_root": merkle_root,
                     "nonce": nonce or secrets.token_hex(8), "iat": iat})


def validate(c) -> dict:
    if not isinstance(c, dict) or not (set(c) == BODY_KEYS or set(c) == BODY_KEYS | {"sigma"}):
        raise ClaimError("claim must have exactly: " + ", ".join(sorted(BODY_KEYS)) + " (+ sigma)")
    if c["format"] != FORMAT or c["game"] not in GAMES or c["color"] not in LABELS:
        raise ClaimError("unknown format, game or colour letter")
    m = _CELL.match(c["cell"]) if isinstance(c["cell"], str) else None
    if not m or m.group(1) != GAMES[c["game"]]:
        raise ClaimError("cell is not on this game's 8x5 grid")
    if not (isinstance(c["commit"], str) and _COMMIT.match(c["commit"])):
        raise ClaimError("commit must be c1: + 64 hex (a bare label hash is not accepted)")
    if not (isinstance(c["merkle_root"], str) and _HEX64.match(c["merkle_root"])):
        raise ClaimError("merkle_root must be 64 hex")
    if not (isinstance(c["nonce"], str) and _NONCE.match(c["nonce"])):
        raise ClaimError("nonce must be 16..32 hex")
    if not (isinstance(c["iat"], int) and not isinstance(c["iat"], bool) and c["iat"] > 0):
        raise ClaimError("iat must be a positive integer")
    return c


def message(c: dict) -> bytes:
    return DOMAIN + canon({k: v for k, v in validate(c).items() if k != "sigma"})


def sign(c: dict, key) -> dict:
    from ppc_sdk import sigma2
    sig = sigma2.sign_bytes(key, message(c))
    return dict({k: v for k, v in c.items() if k != "sigma"}, sigma=f"{sigma2.PREFIX}:{sigma2._b64(key.public)}:{sigma2._b64(sig)}")


def verify(c: dict, trusted: set[str] | None = None) -> str:
    from ppc_sdk import sigma2
    try:
        pub, sig = sigma2.parse(c.get("sigma") if isinstance(c, dict) else None)
    except ValueError as e:
        raise ClaimError(str(e)) from None
    if not sigma2.verify_bytes(pub, sig, message(c)):
        raise ClaimError("signature does not match this claim")
    kid = sigma2.key_id(pub)
    if trusted is not None and kid not in trusted:
        raise ClaimError(f"key {kid} is not registered")
    return kid


def open_commit(c: dict, label: str, blinder: bytes) -> bool:
    """The player's voluntary reveal: the label must belong to the claim's colour letter and match the commitment."""
    validate(c)
    return label in LABELS[c["color"]] and len(blinder) >= 16 and hmac.compare_digest(commit(label, blinder)[0], c["commit"])


class Ledger:
    """Replay guard: each (key id, nonce) is accepted once, and iat must be within WINDOW seconds of the server clock.
    With `path` the accepted claims are appended to a JSON-lines file (fsynced) and reloaded on start, so a restart does not reopen old nonces.
    The file holds key ids, nonces, cells, commitments and roots only: no labels, blinders or signatures."""

    def __init__(self, clock, window: int = WINDOW, path=None):
        import threading
        from pathlib import Path
        self.clock, self.window, self.lock = clock, window, threading.Lock()
        self.path = Path(path) if path else None
        self.seen: set[tuple[str, str]] = set()
        self.nodes: dict[tuple[str, str], dict] = {}
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
                    if not line.strip():
                        continue
                    try:
                        e = json.loads(line)
                        self.seen.add((e["key_id"], e["nonce"]))
                        self.nodes[(e["game"], e["cell"])] = e
                    except (ValueError, KeyError):
                        raise ClaimError(f"nonce ledger is damaged at line {n}; refusing to start with a partial replay guard") from None

    def accept(self, c: dict, trusted: set[str] | None = None) -> str:
        kid = verify(c, trusted)
        if abs(int(self.clock()) - c["iat"]) > self.window:
            raise ClaimError("claim is outside the time window")
        with self.lock:
            if (kid, c["nonce"]) in self.seen:
                raise ClaimError("nonce already used")
            e = {"t": int(self.clock()), "key_id": kid, "nonce": c["nonce"], "game": c["game"], "cell": c["cell"], "color": c["color"],
                 "commit": c["commit"], "merkle_root": c["merkle_root"], "iat": c["iat"]}
            if self.path:                                   # write first: if it fails the nonce is not consumed in memory either
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(e, sort_keys=True) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
            self.seen.add((kid, c["nonce"]))
            self.nodes[(c["game"], c["cell"])] = e
        return kid
