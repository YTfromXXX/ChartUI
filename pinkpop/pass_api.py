"""FastAPI router: /api/v1/pass/* — Pop Pass login and σ2 key registration.

POST   /api/v1/pass/login                 {url, referrer?}
    Runs passlogin.admit (the ticket nonce is spent and kept on disk). For a
    play seat the answer carries a keyreg/1 challenge (5 min, single use).
POST   /api/v1/pass/keys                  {challenge, pub, sig, endorse?}
    keyreg.Registry.register: proves the private key and binds the public key
    to the challenge's round/seat. 201 registered/rotated, 200 unchanged.
GET    /api/v1/pass/keys/{round}/{seat}
    The registered public key and key id (public data, for verifiers).
POST   /api/v1/pass/verify                {round, seat, score}
    Checks a σ2-signed sonnetscore/1 against the seat's registered key.
DELETE /api/v1/pass/keys/{round}/{seat}?reason=…
    Admin reset of a lost or leaked key. QPU_ADMIN role.
GET    /api/v1/pass/art/{code}.svg
    The monochrome picture for a /keys answer (201 200 409 410 400 422);
    every /keys answer names its picture in the X-Pass-Art header.

The player endpoints need no bearer token: a valid ticket or a valid
challenge is the credential. They are rate limited per client address.
Errors say what failed but never echo tickets, challenges or keys.

PPC_PASS_SECRET     ticket + challenge secret (≥ 32 chars, required)
PPC_GAME_HOSTS      allowed game hosts (comma separated)
PINKPOP_DATA_ROOT   data dir; state lives in <root>/pass/ (keys.json, spent.json)
PASS_RATE_LIMIT     requests per minute per client for POST endpoints (default 20)
PASS_CORS_ORIGINS   origins allowed to call /api/v1/pass/* from a browser, comma
                    separated exact origins (e.g. https://sonnet.example.test).
                    Empty = same-origin only. "*" is refused: the player
                    endpoints take tickets, so the caller must be a known page.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections import deque
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from cure_oracle.security import Role, require_role
from ppc_sdk import keyreg, passlogin, sigma2, status_art
from ppc_sdk.sonnetscore import ScoreError

router = APIRouter(prefix="/api/v1/pass", tags=["pass"])
_log = logging.getLogger(__name__)
B64 = r"^[A-Za-z0-9_-]+$"
TOKEN = r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$"


# ---------- state ----------

class RateLimiter:
    def __init__(self, limit: int, window: float = 60.0, clock: Callable[[], float] = time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.hits: dict[str, deque] = {}
        self.lock = threading.Lock()

    def allow(self, who: str) -> bool:
        now = self.clock()
        with self.lock:
            q = self.hits.setdefault(who, deque())
            while q and q[0] <= now - self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            if len(self.hits) > 10_000:                      # forget idle clients
                for k in [k for k, v in self.hits.items() if not v]:
                    del self.hits[k]
            return True


class PassState:
    """Spent ticket nonces and the key registry, kept under <root>/pass/."""

    def __init__(self, root: str | Path, secret: bytes, clock: Callable[[], float] = time.time,
                 rate_limit: int = 20):
        self.dir = Path(root) / "pass"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.secret, self.clock = secret, clock
        self.lock = threading.Lock()
        self.registry = keyreg.Registry(self.dir / "keys.json")
        self.spent_path = self.dir / "spent.json"
        self.spent: dict[str, int] = json.loads(self.spent_path.read_text()) if self.spent_path.exists() else {}
        self.limiter = RateLimiter(rate_limit)

    def now(self) -> int:
        return int(self.clock())

    def save_spent(self) -> None:
        cutoff = self.now() - passlogin.TTL - 86400          # tickets older than this are expired anyway
        self.spent = {n: t for n, t in self.spent.items() if t > cutoff}
        tmp = self.spent_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.spent), encoding="utf-8")
        os.replace(tmp, self.spent_path)


_state: PassState | None = None


def get_state() -> PassState:
    global _state
    if _state is None:
        try:
            secret = passlogin.secret_from_env()
        except passlogin.TicketError as e:
            raise HTTPException(503, "pass service not configured") from e
        _state = PassState(os.getenv("PINKPOP_DATA_ROOT", "."), secret,
                           rate_limit=int(os.getenv("PASS_RATE_LIMIT", "20")))
    return _state


def _limited(request: Request, state: PassState) -> None:
    who = request.client.host if request.client else "unknown"
    if not state.limiter.allow(who):
        raise HTTPException(429, "too many requests; wait a minute")


# ---------- models ----------

class LoginIn(BaseModel):
    url: str = Field(max_length=passlogin.MAX_URL)
    referrer: str | None = Field(default=None, max_length=2048)


class KeyIn(BaseModel):
    challenge: str = Field(max_length=1024, pattern=TOKEN)
    pub: str = Field(min_length=43, max_length=44, pattern=B64)
    sig: str = Field(min_length=86, max_length=88, pattern=B64)
    endorse: str | None = Field(default=None, min_length=86, max_length=88, pattern=B64)


class VerifyIn(BaseModel):
    round: int | None = None
    seat: str = Field(max_length=8)
    score: dict


# ---------- endpoints ----------

@router.post("/login")
def pass_login(body: LoginIn, request: Request, state: PassState = Depends(get_state)) -> dict:
    _limited(request, state)
    with state.lock:
        spent = set(state.spent)
        a = passlogin.admit(body.url, state.secret, state.now(), spent, referrer=body.referrer)
        if not a.ok:
            raise HTTPException(403, a.reason)
        for n in spent - set(state.spent):
            state.spent[n] = state.now()
        state.save_spent()
    out = {"seat": a.seat, "round": a.round, "backend": a.backend, "table": a.table, "mode": a.mode,
           "start": a.start, "next": a.next, "flags": a.flags, "challenge": None}
    if a.mode == "play":
        out["challenge"] = keyreg.challenge(a, state.secret, state.now(), passlogin.game_hosts()[0])
        out["challenge_ttl"] = keyreg.TTL
    return out


def _art(code: int) -> dict[str, str]:
    return {"X-Pass-Art": f"{router.prefix}/art/{code}.svg"}


def _status(msg: str) -> int:
    if "already used" in msg or "already has key" in msg:
        return 409
    if "expired" in msg:
        return 410
    return 400


@router.post("/keys")
def pass_register_key(body: KeyIn, request: Request, response: Response,
                      state: PassState = Depends(get_state)) -> dict:
    _limited(request, state)
    with state.lock:
        try:
            r = state.registry.register(body.model_dump(exclude_none=True), state.secret, state.now())
        except keyreg.RegError as e:
            raise HTTPException(_status(str(e)), str(e), headers=_art(_status(str(e)))) from e
    response.status_code = 200 if r["action"] == "unchanged" else 201
    response.headers.update(_art(response.status_code))
    _log.info("key %s %s for %s/%s", r["key_id"], r["action"], r["round"], r["seat"])
    return r


def _slot(round_: str) -> int | None:
    if round_ == "None":
        return None
    try:
        return int(round_)
    except ValueError as e:
        raise HTTPException(400, "round must be an integer") from e


@router.get("/keys/{round_}/{seat}")
def pass_get_key(round_: str, seat: str, state: PassState = Depends(get_state)) -> dict:
    e = state.registry.entry(_slot(round_), seat)
    if not e:
        raise HTTPException(404, "no key registered for this seat")
    return {k: e[k] for k in ("round", "seat", "backend", "key_id", "pub", "registered_at")}


@router.post("/verify")
def pass_verify(body: VerifyIn, request: Request, state: PassState = Depends(get_state)) -> dict:
    _limited(request, state)
    trusted = state.registry.trusted(body.round, body.seat)
    if not trusted:
        raise HTTPException(404, "no key registered for this seat")
    try:
        kid = sigma2.verify_score(body.score, trusted)
    except ScoreError as e:
        return {"ok": False, "reason": str(e)}
    return {"ok": True, "key_id": kid, "round": body.round, "seat": body.seat}


@router.delete("/keys/{round_}/{seat}")
def pass_revoke_key(round_: str, seat: str, reason: str, state: PassState = Depends(get_state),
                    _role: Role = Depends(require_role(Role.QPU_ADMIN))) -> dict:
    if not reason.strip():
        raise HTTPException(400, "reason required")
    with state.lock:
        try:
            return state.registry.revoke(_slot(round_), seat, state.now(), reason)
        except keyreg.RegError as e:
            raise HTTPException(404, str(e)) from e


@router.get("/art/{code}.svg")
def pass_art(code: int) -> Response:
    if code not in status_art.CODES:
        raise HTTPException(404, "no picture for this code")
    return Response(status_art.svg(code), media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=86400"})


def cors_origins(env: dict | None = None) -> set[str]:
    raw = (env if env is not None else os.environ).get("PASS_CORS_ORIGINS", "")
    out = set()
    for o in (x.strip().rstrip("/") for x in raw.split(",")):
        if not o:
            continue
        if o == "*" or not (o.startswith("https://") or o.startswith("http://localhost") or o.startswith("http://127.0.0.1")):
            raise ValueError(f"PASS_CORS_ORIGINS: {o!r} must be an exact https origin (or http on localhost)")
        out.add(o)
    return out


def install(app) -> None:
    """Mount the router, answer CORS for /api/v1/pass/* from the allowed origins only,
    and give pydantic's 422 on POST /keys its picture header too."""
    from fastapi.exception_handlers import request_validation_exception_handler
    from fastapi.exceptions import RequestValidationError
    from starlette.responses import Response as Plain

    app.include_router(router)
    allowed = cors_origins()

    @app.middleware("http")
    async def _cors(request: Request, call_next):
        origin = request.headers.get("origin")
        ours = request.url.path.startswith(router.prefix + "/")
        ok = ours and origin is not None and origin in allowed
        if ours and request.method == "OPTIONS" and origin is not None:
            if not ok:
                return Plain(status_code=403)
            resp = Plain(status_code=204)
        else:
            resp = await call_next(request)
        if ok:
            resp.headers.update({
                "Access-Control-Allow-Origin": origin, "Vary": "Origin",
                "Access-Control-Allow-Methods": "GET, POST",
                "Access-Control-Allow-Headers": "content-type",
                "Access-Control-Expose-Headers": "X-Pass-Art",
                "Access-Control-Max-Age": "600"})
        return resp

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        resp = await request_validation_exception_handler(request, exc)
        if request.method == "POST" and request.url.path == f"{router.prefix}/keys":
            resp.headers.update(_art(422))
        return resp
