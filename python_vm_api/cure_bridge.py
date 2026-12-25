"""cure_bridge: the thin bridge between the cassette's private grid matrices and the Sig2 front-end channel display.

Only minimal, coded fields cross it: a colour LETTER (S|R|B|P), grid coordinates and a hashed id. Raw labels and hex values that the private JSON may
hold are never returned. Nothing here opens a socket. Data from this bridge is simulated/unsigned, so every projection carries isProvisional = true.

Private matrices: MATRIX_PATH_LENIA / MATRIX_PATH_LUNA name the files; each must lie inside CASSETTE_PRIVATE_DIR (default /opt/cassette/private) or the
repository's demo directory (the committed demo files hold fake labels for tests only). Errors carry fixed messages and never echo a path or file content.
"""
import json
import os
import pathlib
import re

from python_vm_api import vm_bridge as vb

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "datasets/teaching_corpus/cassette_demo"
LETTERS = ("S", "R", "B", "P")
CELL = re.compile(r"^[GL]_[0-7]_[0-5]$")
TOKEN = re.compile(r"^[A-Za-z0-9#_.-]{1,24}$")
GAMES = {"L": "FAIRY_LIFE_GAME", "G": "SPIRAL_FAIRY"}                      # Luna / Lenia Fairy
ENV = {"FAIRY_LIFE_GAME": "MATRIX_PATH_LUNA", "SPIRAL_FAIRY": "MATRIX_PATH_LENIA"}
DEMO_FILE = {"FAIRY_LIFE_GAME": "luna_matrix.json", "SPIRAL_FAIRY": "lenia_matrix.json"}
COLS, ROWS = 8, 6
NOTE = "simulated, unsigned cassette data; masses, hashes and letters are placeholders until the owner's private matrices are mounted"


class BridgeError(ValueError):
    """Message is a fixed phrase: no path, file content or secret is ever put in it."""


def _allowed_roots():
    private = pathlib.Path(os.environ.get("CASSETTE_PRIVATE_DIR", "/opt/cassette/private"))
    return [private.resolve(), DEMO_DIR.resolve()]


def _matrix_path(game):
    raw = os.environ.get(ENV[game], "")
    p = pathlib.Path(raw) if raw else DEMO_DIR / DEMO_FILE[game]
    try:
        p = p.resolve(strict=True)
    except OSError:
        raise BridgeError("matrix file not found")
    if not any(root == p or root in p.parents for root in _allowed_roots()):
        raise BridgeError("matrix path is outside the private directory")
    return p


def _load(game):
    try:
        data = json.loads(_matrix_path(game).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise BridgeError("matrix file is not valid JSON")
    if data.get("game_id") != game:
        raise BridgeError("matrix file is for another game")
    return data


def _color_map(color_map):
    out = {l: l for l in LETTERS}
    for letter, token in (color_map or {}).items():
        if letter not in LETTERS:
            raise BridgeError("colorMap letters must be S, R, B or P")
        if not isinstance(token, str) or not TOKEN.match(token):
            raise BridgeError("colorMap tokens must be short plain strings")
        out[letter] = token
    return out


def resolve_matrix_projection(channel_id, cell, color_map=None):
    """Projection of the 8x6 grid for one channel and one nav-core cell. `color_map` is {letter: display token}."""
    if type(channel_id) is not int or not 1 <= channel_id <= 19:
        raise BridgeError("channelId must be 1..19")
    if not isinstance(cell, str) or not CELL.match(cell):
        raise BridgeError("cell must match ^[GL]_[0-7]_[0-5]$")
    tokens = _color_map(color_map)
    game = GAMES[cell[0]]
    data = _load(game)
    allowed = set(data.get("guardrail", {}).get("allowed_color_letters", LETTERS)) & set(LETTERS)
    grid = [[None] * COLS for _ in range(ROWS)]
    target = None
    for node in data.get("quiz_grid_nodes", []):
        letter = str(node.get("color_letter", "")).upper()
        nid, x, y = node.get("cell_id"), node.get("axis_x"), node.get("axis_y")
        if letter not in allowed or not isinstance(nid, str) or not CELL.match(nid) or nid[0] != cell[0]:
            raise BridgeError("matrix file holds an invalid node")
        if not (isinstance(x, int) and isinstance(y, int) and 0 <= x < COLS and 0 <= y < ROWS and nid == "%s_%d_%d" % (nid[0], x, y)):
            raise BridgeError("matrix file holds an invalid node")
        grid[y][x] = tokens[letter]
        if nid == cell:
            target = (letter, str(node.get("str_hash", "")))
    if target is None:
        raise BridgeError("cell is not declared in the matrix")
    door = vb.zap_channel(channel_id, True)["doorState"]                      # the offline (luna-6) view of the door; no external call
    return {"channelId": channel_id, "doorState": door, "game": game, "cell": cell, "color": target[0], "strHash": target[1],
            "matrix": grid, "isProvisional": True, "note": NOTE}
