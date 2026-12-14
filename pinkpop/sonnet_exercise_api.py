"""FastAPI router: /api/v1/sonnet-exercise/* — the 420-qubit sonnet exercise engine on PinkPop OS.

GET   /api/v1/sonnet-exercise/layout
    The layout: id, notation line, 28 cells, the 28 MENTE slot names (one coefficient per cell).
POST  /api/v1/sonnet-exercise/sheet        {seed, mente?, score_digest?}
    One practice sheet (14 lines x 10 syllables: stress and pitch steps) and an UNSIGNED sonnetexercise/1 claim that carries the per-cell MENTE
    vector and its fingerprint. The player signs the claim on their own device with their σ2 key; the private key never comes here.
POST  /api/v1/sonnet-exercise/verify       {round, seat, claim, store?}
    Checks the signed claim against the public key registered for that Pop Pass seat. With store=true a valid claim's digest is appended to a
    hash-chained log under <PINKPOP_DATA_ROOT>/sonnet_exercise/log.jsonl (digests, never the sheet or any key).
GET   /api/v1/sonnet-exercise/log          OPERATOR role: the last 50 log entries and whether the chain is intact.

The player endpoints need no bearer token (a registered key is the credential for /verify; /layout and /sheet are public computation) and are
rate limited per client address like /api/v1/pass/*. No CORS is granted here: call them same-origin, or ask for an allow-list first.
The sheet needs numpy (503 without it); layout and verify do not.

EXERCISE_RATE_LIMIT   requests per minute per client for POST endpoints (default 20)
PINKPOP_DATA_ROOT     data dir; the log lives in <root>/sonnet_exercise/
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from cure_oracle.qpu_lego import exercise_claim as xc
from cure_oracle.qpu_lego import layout as lay
from cure_oracle.security import Role, require_role
from pinkpop.pass_api import PassState, RateLimiter, get_state

router = APIRouter(prefix="/api/v1/sonnet-exercise", tags=["sonnet-exercise"])
ZERO = "0" * 64
Mente = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class ExerciseState:
    """The rate limiter and the hash-chained log of verified claims."""

    def __init__(self, root: str | Path, rate_limit: int = 20, clock=time.time):
        self.dir = Path(root) / "sonnet_exercise"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path, self.clock, self.lock = self.dir / "log.jsonl", clock, threading.Lock()
        self.limiter = RateLimiter(rate_limit)

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    @staticmethod
    def check_chain(entries: list[dict]) -> bool:
        prev = ZERO
        for i, e in enumerate(entries):
            body = {k: v for k, v in e.items() if k != "h"}
            if e.get("i") != i or e.get("prev") != prev or hashlib.sha256(xc.canon(body)).hexdigest() != e.get("h"):
                return False
            prev = e["h"]
        return True

    def append(self, round_, seat: str, key_id: str, claim_digest: str) -> tuple[dict, bool]:
        """Returns (entry, newly_stored). The same claim from the same key is stored once."""
        with self.lock:
            es = self.entries()
            for e in es:
                if e["claim_digest"] == claim_digest and e["key_id"] == key_id:
                    return e, False
            body = {"i": len(es), "t": int(self.clock()), "round": round_, "seat": seat, "key_id": key_id,
                    "claim_digest": claim_digest, "layout": lay.layout_id(lay.SONNET), "prev": es[-1]["h"] if es else ZERO}
            body["h"] = hashlib.sha256(xc.canon(body)).hexdigest()
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(body, sort_keys=True) + "\n")
            return body, True


_state: ExerciseState | None = None


def get_exercise_state() -> ExerciseState:
    global _state
    if _state is None:
        _state = ExerciseState(os.getenv("PINKPOP_DATA_ROOT", "."), rate_limit=int(os.getenv("EXERCISE_RATE_LIMIT", "20")))
    return _state


def _limited(request: Request, state: ExerciseState) -> None:
    who = request.client.host if request.client else "unknown"
    if not state.limiter.allow(who):
        raise HTTPException(429, "too many requests; wait a minute")


class SheetIn(BaseModel):
    seed: int = Field(ge=0, le=2**32 - 1)
    mente: list[Mente] | None = Field(default=None, min_length=lay.SONNET.cells, max_length=lay.SONNET.cells)
    score_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class VerifyIn(BaseModel):
    round: int | None = None
    seat: str = Field(pattern=r"^[A-Za-z0-9_-]{1,8}$")
    claim: dict
    store: bool = False


@router.get("/layout")
def exercise_layout() -> dict:
    s = lay.SONNET
    return {"layout": lay.layout_id(s), "notation": lay.notation(s), "qubits": s.qubits, "cells": s.cells,
            "lines": lay.LINES, "syllables": lay.SYLLABLES, "bits_per_syllable": lay.BITS,
            "mente_slots": lay.mente_slots(s), "claim_format": xc.FORMAT,
            "note": "one MENTE coefficient (0..1) per cell; cells are independent blocks, not one entangled 420-qubit state"}


@router.post("/sheet")
def exercise_sheet(body: SheetIn, request: Request, state: ExerciseState = Depends(get_exercise_state)) -> dict:
    _limited(request, state)
    try:
        from cure_oracle.qpu_lego.sonnet_exercise_engine_from_qpu import sheet
    except ImportError as e:
        raise HTTPException(503, "exercise engine not installed (needs numpy)") from e
    mente = [round(x, 3) for x in (body.mente if body.mente is not None else [0.5] * lay.SONNET.cells)]
    s = sheet(seed=body.seed, mente=mente)
    claim = xc.make(s, mente, iat=int(state.clock()), score_digest=body.score_digest)
    return {"sheet": s, "claim": claim, "sign_with": "your own sigma2 key; the server never sees the private half",
            "signed_bytes": "b'sonnetexercise/1 sigma2\\0' + canonical JSON of the claim without 'sigma'"}


@router.post("/verify")
def exercise_verify(body: VerifyIn, request: Request, state: ExerciseState = Depends(get_exercise_state),
                    pass_state: PassState = Depends(get_state)) -> dict:
    _limited(request, state)
    trusted = pass_state.registry.trusted(body.round, body.seat)
    if not trusted:
        raise HTTPException(404, "no key registered for this seat")
    try:
        kid = xc.verify(body.claim, trusted)
    except xc.ClaimError as e:
        return {"ok": False, "reason": str(e)}
    claim_digest = hashlib.sha256(xc.canon({k: v for k, v in body.claim.items() if k != "sigma"})).hexdigest()
    out = {"ok": True, "key_id": kid, "round": body.round, "seat": body.seat, "claim_digest": claim_digest,
           "mente_commit": body.claim["mente_commit"], "layout": body.claim["layout"]}
    try:
        out["regenerated"] = xc.regenerates(body.claim)       # None when numpy is missing; False means "could not confirm", not forgery
    except ImportError:
        out["regenerated"] = None
    if body.store:
        entry, new = state.append(body.round, body.seat, kid, claim_digest)
        out.update(stored=new, log_index=entry["i"], log_head=entry["h"])
    return out


@router.get("/log")
def exercise_log(state: ExerciseState = Depends(get_exercise_state), _role: Role = Depends(require_role(Role.OPERATOR))) -> dict:
    es = state.entries()
    return {"entries": es[-50:], "count": len(es), "chain_ok": state.check_chain(es), "head": es[-1]["h"] if es else ZERO}
