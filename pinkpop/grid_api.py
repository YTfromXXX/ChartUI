"""FastAPI router: /api/v1/grid/* — signed grid-node updates (gridnode/1) with blinded label commitments.

POST /api/v1/grid/sync     {round, seat, claim}   the player's own σ2 key (registered through Pop Pass) signs the claim; replayed nonces are refused
GET  /api/v1/grid/node/{game}/{cell}               the latest accepted commitment for a cell (commitment, colour letter, root, signer key id; never a label)
GET  /api/v1/grid/nodes                            OPERATOR role: all current nodes
GET  /api/v1/grid/chain                            OPERATOR role: re-check the nonce file's hash chain (detects edits since start)
POST /api/v1/grid/compact                          OPERATOR role: move claims too old to replay into an immutable archive segment

Accepted claims are appended (hash-chained, fsynced) to <PINKPOP_DATA_ROOT>/grid/nonces.jsonl and reloaded on start, so a restart does not reopen old nonces. If that file is
damaged or its chain is broken the endpoints answer 503 rather than run without a replay guard. Compaction runs by itself at GRID_MAX_LIVE lines (default 10000). No CORS is granted. Rate limit GRID_RATE_LIMIT per minute per address (default 60).
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from cure_oracle.qpu_lego import grid_claim as gc
from cure_oracle.security import Role, require_role
from pinkpop.pass_api import PassState, RateLimiter, get_state

router = APIRouter(prefix="/api/v1/grid", tags=["grid"])


class GridState:
    def __init__(self, root: str | Path, rate_limit: int = 60, clock=time.time, max_live: int = 10000):
        self.clock, self.limiter = clock, RateLimiter(rate_limit)
        self.ledger = gc.Ledger(clock, path=Path(root) / "grid" / "nonces.jsonl", max_live=max_live)


_state: GridState | None = None


def get_grid_state() -> GridState:
    global _state
    if _state is None:
        try:
            _state = GridState(os.getenv("PINKPOP_DATA_ROOT", "."), rate_limit=int(os.getenv("GRID_RATE_LIMIT", "60")),
                                    max_live=int(os.getenv("GRID_MAX_LIVE", "10000")))
        except gc.ClaimError as e:
            raise HTTPException(503, str(e)) from None
    return _state


def _limited(request: Request, state: GridState) -> None:
    if not state.limiter.allow(request.client.host if request.client else "unknown"):
        raise HTTPException(429, "too many requests; wait a minute")


class SyncIn(BaseModel):
    round: int | None = None
    seat: str = Field(pattern=r"^[A-Za-z0-9_-]{1,8}$")
    claim: dict


def _public(e: dict) -> dict:
    return {k: e[k] for k in ("game", "cell", "color", "commit", "merkle_root", "key_id", "iat")}


@router.post("/sync")
def grid_sync(body: SyncIn, request: Request, state: GridState = Depends(get_grid_state), pass_state: PassState = Depends(get_state)) -> dict:
    _limited(request, state)
    trusted = pass_state.registry.trusted(body.round, body.seat)
    if not trusted:
        raise HTTPException(404, "no key registered for this seat")
    try:
        kid = state.ledger.accept(body.claim, trusted)
    except gc.ClaimError as e:
        return {"ok": False, "reason": str(e)}
    except OSError:
        raise HTTPException(503, "could not record the nonce; claim not accepted") from None
    return {"ok": True, "key_id": kid, "game": body.claim["game"], "cell": body.claim["cell"], "commit": body.claim["commit"]}


@router.get("/node/{game}/{cell}")
def grid_node(game: str, cell: str, request: Request, state: GridState = Depends(get_grid_state)) -> dict:
    _limited(request, state)
    e = state.ledger.nodes.get((game, cell))
    if not e:
        raise HTTPException(404, "no accepted claim for this cell")
    return _public(e)


@router.get("/nodes")
def grid_nodes(state: GridState = Depends(get_grid_state), _role: Role = Depends(require_role(Role.OPERATOR))) -> dict:
    return {"count": len(state.ledger.nodes), "nodes": [_public(e) for e in state.ledger.nodes.values()]}


@router.get("/chain")
def grid_chain(state: GridState = Depends(get_grid_state), _role: Role = Depends(require_role(Role.OPERATOR))) -> dict:
    return state.ledger.verify_chain()


@router.post("/compact")
def grid_compact(state: GridState = Depends(get_grid_state), _role: Role = Depends(require_role(Role.OPERATOR))) -> dict:
    try:
        return state.ledger.compact()
    except OSError:
        raise HTTPException(503, "compaction failed; the live file is unchanged") from None
