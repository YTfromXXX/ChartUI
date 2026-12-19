"""Seed-cell titles for the 6 x 8 game grid, kept as blinded commitments in anything public.

The grid's cell titles are product names printed on a commercial chart, so they are NOT stored in this repository. They live in a private local file
(local/chart_text.json, git-ignored). A public pack carries only a commitment per cell: c1 = sha256(domain | title | blinder), with the blinder derived from a private
local secret (local/seed_secret.hex): blinder = HMAC-SHA256(secret, "seedgrid/1|x|y|title")[:16]. Whoever holds the file and the secret can rebuild the private pack with the names
(`private_pack`) and check any cell with `opens`. Without them the commitments reveal nothing about the titles (see docs/papers/2026-12_hash_concealment.md).
Axis: x = 0 (SATIVA, high) .. 7 (INDICA, stoned), y = 0 (WEAKER) .. 5 (STRONGER); a cell may hold one title or several joined by " & ", and one cell may be blank.
"""
import hashlib
import hmac
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cure_oracle.qpu_lego import grid_claim as gc  # noqa: E402

COLS, ROWS = 8, 6


def new_secret() -> bytes:
    return secrets.token_bytes(32)


def title_of(cell) -> str | None:
    return " & ".join(cell) if cell else None


def blinder(secret: bytes, x: int, y: int, title: str) -> bytes:
    if len(secret) < 16:
        raise ValueError("secret must be at least 128 bits")
    return hmac.new(secret, f"seedgrid/1|{x}|{y}|{title}".encode(), hashlib.sha256).digest()[:16]


def cell_commit(secret: bytes, x: int, y: int, title: str) -> str:
    return gc.commit(title, blinder(secret, x, y, title))[0]


def commitments(grid, secret: bytes) -> dict:
    """{(x, y): commit or None} for the 6 x 8 grid of titles (lists of names, or None for a blank cell)."""
    if len(grid) != ROWS or any(len(r) != COLS for r in grid):
        raise ValueError("grid must be 6 rows of 8 cells")
    return {(x, y): (None if grid[y][x] is None else cell_commit(secret, x, y, title_of(grid[y][x]))) for y in range(ROWS) for x in range(COLS)}


def opens(secret: bytes, x: int, y: int, title: str, commit: str) -> bool:
    return hmac.compare_digest(cell_commit(secret, x, y, title), commit)


def public_grid(grid, secret: bytes) -> list[dict]:
    cs = commitments(grid, secret)
    return [{"x": x, "y": y, "commit": cs[(x, y)]} for y in range(ROWS) for x in range(COLS)]


def private_pack(manifest: dict, grid) -> dict:
    """The manifest plus each entry's seed title; for the owner's own use, never committed."""
    out = json.loads(json.dumps(manifest))
    for e in out["entries"]:
        x, y = e["cell"]
        e["seed_title"] = title_of(grid[y][x])
    out["private"] = True
    return out
