"""cure_bridge: the thin bridge between the cassette's private grid matrices and the Sig2 front-end channel display.

Only minimal, coded fields cross it: a colour LETTER (S|R|B|P), grid coordinates and a hashed id. Raw labels and hex values that the private JSON may
hold are never returned. Nothing here opens a socket. Data from this bridge is simulated/unsigned, so every projection carries isProvisional = true.

Private matrices: MATRIX_PATH_LENIA / MATRIX_PATH_LUNA name the files; each must lie inside CASSETTE_PRIVATE_DIR (default /opt/cassette/private) or the
repository's demo directory (the committed demo files hold fake labels for tests only). Errors carry fixed messages and never echo a path or file content.
"""
import datetime
import hashlib
import hmac
import json
import math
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


# ---- cure-handshake/v1: oracle -> VM vault ------------------------------------------------------------------------------------
HANDSHAKE_FILE = ROOT / "schema/JSON/handshake_mail_vault.json"
SCHEMA_SDL = ROOT / "schema/apollo_book_rack.graphql"
_RULES = json.loads(HANDSHAKE_FILE.read_text(encoding="utf-8"))["rules"]
MAX_AGE_S, MAX_FUTURE_S = _RULES["max_age_seconds"], _RULES["max_future_seconds"]
POPKIVY_LO, POPKIVY_HI = _RULES["popkivy_mod_bounds"]
MIN_NONCE_TTL_S = _RULES["nonce_ttl_must_be_at_least_seconds"]
_RX = {k: re.compile(_RULES[k]) for k in ("cert_id_pattern", "nonce_pattern", "pairing_driver_pattern", "botanical_set_pattern", "dept_tag_pattern")}
_OPTIONAL = {"popkivy_mod", "dept_tag"}
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
# strings that look like a credential or a mail address anywhere in the payload
_SECRETISH = re.compile(r"(@|sk-[A-Za-z0-9]{8,}|AIza[0-9A-Za-z_-]{16,}|hf_[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|-----BEGIN|Bearer\s+\S{8,}|[A-Za-z0-9+/_=-]{40,})")
_KEYISH = re.compile(r"(sk-[A-Za-z0-9]{8,}|AIza[0-9A-Za-z_-]{16,}|hf_[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|-----BEGIN|Bearer)")
_EXEMPT = {("mail_digest", "raw_message_hash"), ("nonce",)}            # long random tokens by design: they get their own strict pattern, plus the key-shape check below
_KEYS = {"": {"schema", "direction", "cert_id", "nonce", "timestamp_utc", "routing_meta", "rack_binding", "mail_digest", "guardrails"},
         "routing_meta": {"area", "code_namespace", "pairing_driver", "botanical_set", "dept_tag"},
         "rack_binding": {"subgraph", "allowed_color_letters", "default_channel_id", "fallback_mode"},
         "mail_digest": {"algo", "raw_message_hash", "route_type"},
         "guardrails": {"popkivy_mod_range", "popkivy_mod", "loop_guard", "allow_raw_secrets", "is_provisional"}}


def schema_color_letters():
    """The colour letters apollo_book_rack.graphql declares for FikuNodeCoord.color (from its `# S | R | B | P` comment)."""
    sdl = SCHEMA_SDL.read_text(encoding="utf-8")
    block = re.search(r"type FikuNodeCoord \{(.*?)\n\}", sdl, re.S).group(1)
    line = next(l for l in block.splitlines() if l.strip().startswith("color:"))
    return tuple(re.findall(r"\b([A-Z])\b", line.split("#", 1)[1]))


def _walk(obj, path=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, path + (k,))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _walk(v, path)
    elif isinstance(obj, str):
        yield path, obj


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate_handshake_vault(payload, nonce_store, now=None, departments=None):
    """Validate a cure-handshake/v1 payload and, only if everything else passes, consume its nonce.

    `departments` (optional) maps dept_tag -> department label; with it, an unknown tag is refused and an accepted result names the department (`department`, else None).
    Returns {accepted, decision, route, reasons, loopGuardTriggered, isProvisional, department}. `reasons` are fixed codes: they never echo any payload value.
    Out-of-range popkivy parameters trip the loop guard: the request is rejected and the route is the offline luna-6 fallback.
    Raises ValueError only for a misconfigured store (its TTL must outlive the accepted time window), never for a bad payload.
    """
    ttl = getattr(nonce_store, "ttl", None)
    if ttl is not None and ttl < MIN_NONCE_TTL_S:
        raise ValueError("the nonce store's TTL must be at least %d s so a nonce outlives the accepted time window" % MIN_NONCE_TTL_S)
    bad = []

    def fail(code):
        if code not in bad:
            bad.append(code)

    out = {"accepted": False, "decision": "REJECT", "route": "none", "reasons": bad, "loopGuardTriggered": False, "isProvisional": True, "department": None}
    if not isinstance(payload, dict):
        fail("not_an_object")
        return out
    # 1. structure: exactly the known keys, nothing else
    for path, allowed in _KEYS.items():
        d = payload if path == "" else payload.get(path)
        if not isinstance(d, dict):
            fail("missing_or_malformed_" + (path or "root"))
            continue
        if not set(d) <= allowed or not (allowed - _OPTIONAL) <= set(d):
            fail("unexpected_or_missing_keys_in_" + (path or "root"))
    if bad:
        return out
    # 2. raw secrets / e-mail addresses anywhere (the nonce and the digest have their own strict patterns below)
    for path, text in _walk(payload):
        if (path not in _EXEMPT and _SECRETISH.search(text)) or (path in _EXEMPT and _KEYISH.search(text)):
            fail("raw_secret_or_email_in_payload")
    g = payload["guardrails"]
    if g["allow_raw_secrets"] is not False:
        fail("allow_raw_secrets_must_be_false")
    if g["loop_guard"] is not True:
        fail("loop_guard_must_be_true")
    if g["is_provisional"] is not True:
        fail("is_provisional_must_be_true")
    # 3. fixed fields
    if payload["schema"] != "cure-handshake/v1":
        fail("wrong_schema")
    if payload["direction"] != _RULES["direction"]:
        fail("wrong_direction")
    if not isinstance(payload["cert_id"], str) or not _RX["cert_id_pattern"].match(payload["cert_id"]):
        fail("bad_cert_id")
    if not isinstance(payload["nonce"], str) or not _RX["nonce_pattern"].match(payload["nonce"]):
        fail("bad_nonce_format")
    rm = payload["routing_meta"]
    if rm["area"] not in _RULES["areas"] or rm["code_namespace"] not in _RULES["code_namespaces"]:
        fail("bad_routing_meta")
    tag = rm.get("dept_tag")
    if "dept_tag" in rm and (not isinstance(tag, str) or not _RX["dept_tag_pattern"].match(tag)):
        fail("bad_dept_tag")
    elif tag is not None and departments is not None and tag not in departments:
        fail("unknown_dept_tag")
    if not isinstance(rm["pairing_driver"], str) or not _RX["pairing_driver_pattern"].match(rm["pairing_driver"]):
        fail("pairing_driver_must_name_an_env_variable")
    if not isinstance(rm["botanical_set"], str) or not _RX["botanical_set_pattern"].match(rm["botanical_set"]):
        fail("bad_botanical_set")
    md = payload["mail_digest"]
    if md["algo"] != _RULES["digest_algo"] or md["route_type"] not in _RULES["route_types"]:
        fail("bad_mail_digest")
    if not isinstance(md["raw_message_hash"], str) or not _HEX64.match(md["raw_message_hash"]):
        fail("raw_message_hash_must_be_64_lowercase_hex")
    # 4. rack binding against the schema
    rb = payload["rack_binding"]
    letters = rb["allowed_color_letters"]
    if rb["subgraph"] != _RULES["subgraph"]:
        fail("bad_subgraph")
    if not (isinstance(letters, list) and all(isinstance(x, str) for x in letters) and len(set(letters)) == len(letters) and set(letters) == set(schema_color_letters())):
        fail("color_letters_differ_from_FikuNodeCoord_color")
    lo, hi = _RULES["channel_id_range"]
    if type(rb["default_channel_id"]) is not int or not lo <= rb["default_channel_id"] <= hi:
        fail("bad_default_channel_id")
    if rb["fallback_mode"] != _RULES["fallback_mode"]:
        fail("bad_fallback_mode")
    # 5. time window
    ts = None
    try:
        ts = datetime.datetime.strptime(payload["timestamp_utc"], _RULES["timestamp_format"]).replace(tzinfo=datetime.timezone.utc).timestamp()
    except (TypeError, ValueError):
        fail("bad_timestamp")
    t_now = datetime.datetime.now(datetime.timezone.utc).timestamp() if now is None else float(now)
    if ts is not None and not (-MAX_FUTURE_S <= t_now - ts <= MAX_AGE_S):
        fail("timestamp_outside_window")
    # 6. popkivy guardrail: out of range trips the loop guard and routes to the offline fallback
    rng, mod = g["popkivy_mod_range"], g.get("popkivy_mod")
    in_range = (isinstance(rng, list) and len(rng) == 2 and all(_num(v) for v in rng) and POPKIVY_LO <= rng[0] <= rng[1] <= POPKIVY_HI
                and (mod is None or (_num(mod) and POPKIVY_LO <= mod <= POPKIVY_HI)))
    if not in_range:
        fail("popkivy_out_of_range")
        out["loopGuardTriggered"] = True
        out["decision"], out["route"] = "REJECT", "luna-6"
    if bad:
        return out
    # 7. last: consume the nonce. Everything else passed, so only a replay can fail here
    if not nonce_store.check_and_record(payload["nonce"], t_now):
        fail("nonce_replay")
        return out
    out.update(accepted=True, decision="ACCEPT", route="provisional", department=(departments or {}).get(tag) if tag is not None else None)
    return out


def build_handshake(message, cert_id, nonce, now=None, channel_id=1, botanical_set="default", dept_tag=None):
    """A valid payload for tests and callers: the digest is the sha256 of `message` (bytes), which itself is never included."""
    t = datetime.datetime.now(datetime.timezone.utc) if now is None else datetime.datetime.fromtimestamp(float(now), datetime.timezone.utc)
    routing = {"area": "sig2", "code_namespace": "COMMUNICATE", "pairing_driver": "env:GEMINI_FLASH_API_KEY", "botanical_set": botanical_set}
    if dept_tag is not None:
        routing["dept_tag"] = dept_tag
    return {"schema": "cure-handshake/v1", "direction": "oracle_to_vm_vault", "cert_id": cert_id, "nonce": nonce, "timestamp_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "routing_meta": routing,
            "rack_binding": {"subgraph": "apollo_book_rack", "allowed_color_letters": list(schema_color_letters()), "default_channel_id": channel_id, "fallback_mode": "luna-6"},
            "mail_digest": {"algo": "sha256", "raw_message_hash": hashlib.sha256(message).hexdigest(), "route_type": "prompt_cure_api"},
            "guardrails": {"popkivy_mod_range": [POPKIVY_LO, POPKIVY_HI], "loop_guard": True, "allow_raw_secrets": False, "is_provisional": True}}


# ---- the mail worker's request ---------------------------------------------------------------------------------------------------
MAX_REQUEST_BYTES = 16 * 1024
SIGNATURE_HEADER = "X-Handshake-Signature"


def verify_worker_signature(body, signature_hex, key):
    """HMAC-SHA256 over the exact body bytes, compared in constant time. `key` is bytes held by the server (from its secret store); it is never logged."""
    if not isinstance(body, (bytes, bytearray)) or not isinstance(key, (bytes, bytearray)) or len(key) < 16:
        return False
    if not isinstance(signature_hex, str) or not re.fullmatch(r"[0-9a-f]{64}", signature_hex):
        return False
    return hmac.compare_digest(hmac.new(bytes(key), bytes(body), hashlib.sha256).hexdigest(), signature_hex)


def dept_tag(key, address):
    """The pseudonymous department tag of a recipient: first 16 hex of HMAC-SHA256(key, 'dept-tag/1\\n' + lower-case address). `key` is bytes from the server's secret store."""
    if not isinstance(key, (bytes, bytearray)) or len(key) < 32 or not isinstance(address, str) or address.count("@") != 1:
        raise ValueError("tag key must be at least 32 bytes and address must be one address")
    return hmac.new(bytes(key), b"dept-tag/1\n" + address.lower().encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def handle_worker_request(body, signature_hex, key, nonce_store, now=None, departments=None):
    """Authenticate the mail worker, then run the handshake validation. A request that fails authentication is refused BEFORE its body is parsed or any nonce is touched."""
    out = {"accepted": False, "decision": "REJECT", "route": "none", "reasons": [], "loopGuardTriggered": False, "isProvisional": True, "department": None}
    if not isinstance(body, (bytes, bytearray)) or len(body) > MAX_REQUEST_BYTES:
        out["reasons"].append("request_too_large")
        return out
    if not verify_worker_signature(body, signature_hex, key):
        out["reasons"].append("bad_signature")
        return out
    try:
        payload = json.loads(bytes(body).decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        out["reasons"].append("not_json")
        return out
    return validate_handshake_vault(payload, nonce_store, now=now, departments=departments)
