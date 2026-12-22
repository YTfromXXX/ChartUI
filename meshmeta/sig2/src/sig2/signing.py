"""Timestamped package signed with HMAC-SHA512. `sig72` is the first 72 hex chars (a display fingerprint)."""
from __future__ import annotations
import hashlib, hmac, json, secrets, time
from datetime import datetime, timezone

def _canon(body: dict) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()

def sign(email: str, sensors: dict, key: bytes) -> dict:
    ns = time.time_ns()
    body = {"v": 1, "email": email, "issued_at": datetime.fromtimestamp(ns / 1e9, timezone.utc).isoformat(),
            "issued_at_ns": ns, "nonce": secrets.token_hex(8), "sensors": sensors, "alg": "HMAC-SHA512"}
    sig = hmac.new(key, _canon(body), hashlib.sha512).hexdigest()
    return {**body, "sig": sig, "sig72": sig[:72]}

def verify(pkg: dict, key: bytes, max_age_s: float | None = None) -> bool:
    body = {k: v for k, v in pkg.items() if k not in ("sig", "sig72")}
    good = hmac.compare_digest(hmac.new(key, _canon(body), hashlib.sha512).hexdigest(), str(pkg.get("sig", "")))
    if good and max_age_s is not None:
        good = 0 <= (time.time_ns() - body["issued_at_ns"]) / 1e9 <= max_age_s
    return good
