"""Commit/reveal for the hidden burst point, and a hash-chained signed round log. Stdlib only.

Signing here is HMAC-SHA256 with a server key (the key lives in meshmeta/secrets/*.age, never in git).
"""
from __future__ import annotations
import hashlib, hmac, json, secrets

def commit(burst_at: float, nonce: str) -> str:
    return hashlib.sha256(f"{burst_at:.6f}|{nonce}".encode()).hexdigest()

def new_nonce() -> str:
    return secrets.token_hex(16)

def verify_reveal(commitment: str, burst_at: float, nonce: str) -> bool:
    return hmac.compare_digest(commitment, commit(burst_at, nonce))

class Ledger:
    def __init__(self, key: bytes) -> None:
        self.key, self.records = key, []

    def _sig(self, body: dict, prev: str) -> str:
        msg = (prev + json.dumps(body, sort_keys=True)).encode()
        return hmac.new(self.key, msg, hashlib.sha256).hexdigest()

    def append(self, body: dict) -> dict:
        prev = self.records[-1]["sig"] if self.records else ""
        rec = {"body": body, "prev": prev, "sig": self._sig(body, prev)}
        self.records.append(rec)
        return rec

    def verify(self) -> bool:
        prev = ""
        for rec in self.records:
            if rec["prev"] != prev or not hmac.compare_digest(rec["sig"], self._sig(rec["body"], prev)):
                return False
            prev = rec["sig"]
        return True
