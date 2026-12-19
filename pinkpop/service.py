"""PinkPop OS system service: cure-oracle MENTE score API.

Run by systemd as ``python -m pinkpop.service`` (see
packaging/pinkpop/systemd/cure-oracle.service).

Only the QPU router, the PinkPop status, story-pack, Pop Pass, sonnet-exercise and grid routers are mounted — not the
full ChartUI app in main.py, which pulls in MT5 and market-data
dependencies the OS service does not need.

The service fails closed: it refuses to start when CURE_API_TOKENS is
missing or malformed (cure_oracle.security otherwise treats any bearer
token as OPERATOR when no tokens are configured), or when asked to bind
to a non-loopback address.  ``--check`` runs these checks and exits; the
unit uses it as ExecStartPre so a bad config shows up in ``systemctl
status`` instead of a half-started API.

Environment
-----------
CURE_API_TOKENS          JSON {"<token>": "viewer|operator|qpu_admin"}  (required)
PINKPOP_HOST             bind address  (default 127.0.0.1)
PINKPOP_PORT             bind port     (default 8739)
PINKPOP_DATA_ROOT        dir holding docs/qpu_campaign/  (default .)
PINKPOP_ALLOW_REMOTE=1   permit a non-loopback bind
PINKPOP_ALLOW_DEV_MODE=1 permit running without CURE_API_TOKENS (dev only)
PINKPOP_ENABLE_DOCS=1    serve /docs and /openapi.json
PPC_PASS_SECRET          Pop Pass ticket/challenge secret; without it /api/v1/pass/* answers 503
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import sys
from collections.abc import Mapping, Sequence

from fastapi import FastAPI

from pinkpop import DEFAULT_HOST, DEFAULT_PORT, OS_NAME, VERSION

MIN_TOKEN_LENGTH = 32
_VALID_ROLES = {"viewer", "operator", "qpu_admin"}


def _flag(env: Mapping[str, str], name: str) -> bool:
    return env.get(name, "").strip() == "1"


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def resolve_bind(env: Mapping[str, str]) -> tuple[str, int]:
    host = env.get("PINKPOP_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    port = int(env.get("PINKPOP_PORT", str(DEFAULT_PORT)))
    return host, port


def validate_environment(env: Mapping[str, str]) -> list[str]:
    """Return a list of configuration errors (empty = OK to start)."""
    errors: list[str] = []

    raw = env.get("CURE_API_TOKENS", "").strip()
    if not raw:
        if not _flag(env, "PINKPOP_ALLOW_DEV_MODE"):
            errors.append(
                "CURE_API_TOKENS is not set; without it any bearer token is treated "
                "as OPERATOR. Set it in /etc/pinkpop/cure-oracle.env."
            )
    else:
        try:
            mapping = json.loads(raw)
        except json.JSONDecodeError:
            mapping = None
        if not isinstance(mapping, dict) or not mapping:
            errors.append("CURE_API_TOKENS must be a non-empty JSON object {token: role}.")
        else:
            for token, role in mapping.items():
                if role not in _VALID_ROLES:
                    errors.append(f"CURE_API_TOKENS has an unknown role: {role!r}.")
                if not isinstance(token, str) or len(token) < MIN_TOKEN_LENGTH:
                    errors.append(
                        f"CURE_API_TOKENS has a token shorter than {MIN_TOKEN_LENGTH} characters."
                    )

    try:
        host, port = resolve_bind(env)
    except ValueError:
        errors.append("PINKPOP_PORT must be an integer.")
    else:
        if not 1 <= port <= 65535:
            errors.append("PINKPOP_PORT must be between 1 and 65535.")
        if not _is_loopback(host) and not _flag(env, "PINKPOP_ALLOW_REMOTE"):
            errors.append(
                f"PINKPOP_HOST={host} is not a loopback address; set "
                "PINKPOP_ALLOW_REMOTE=1 only behind TLS and a firewall."
            )
    return errors


def create_app(enable_docs: bool = False) -> FastAPI:
    from cure_oracle.qpu_router import router as qpu_router
    from cure_oracle.security import SecurityAuditMiddleware
    from pinkpop import pass_api
    from pinkpop.ppc_store import router as ppc_router
    from pinkpop.grid_api import router as grid_router
    from pinkpop.sonnet_exercise_api import router as exercise_router
    from pinkpop.status import router as status_router

    app = FastAPI(
        title=f"{OS_NAME} — cure-oracle",
        version=VERSION,
        docs_url="/docs" if enable_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if enable_docs else None,
    )
    app.add_middleware(SecurityAuditMiddleware)
    app.include_router(status_router)
    app.include_router(ppc_router)
    pass_api.install(app)
    app.include_router(exercise_router)
    app.include_router(grid_router)
    app.include_router(qpu_router)
    return app


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pinkpop.service", description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="validate configuration and exit")
    args = parser.parse_args(argv)

    env = os.environ
    errors = validate_environment(env)
    if errors:
        for err in errors:
            print(f"pinkpop: config error: {err}", file=sys.stderr)
        return 2
    if args.check:
        print(f"pinkpop: configuration OK ({VERSION})")
        return 0

    import uvicorn

    host, port = resolve_bind(env)
    uvicorn.run(
        create_app(enable_docs=_flag(env, "PINKPOP_ENABLE_DOCS")),
        host=host,
        port=port,
        server_header=False,
        proxy_headers=False,
        log_level=env.get("PINKPOP_LOG_LEVEL", "info"),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
