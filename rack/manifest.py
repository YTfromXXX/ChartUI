"""`fikurack/1`: the manifest of ONE rack container.

The rule decided 2026-12-21: every container holds exactly ONE virtual AI model slot, Lenia Fairy (quoAI, FIKU-B) or Luna (sigAI, FIKU-A), together with ONE botanical CRN file
(a selection of the unitpack/2 botanical units) and 2 to 8 selected APIs. Containers are built side by side and may behave differently; they are meant for computer-use research.
Here a "CRN file" is the game's botanical file (unitpack/2), not an IBM cloud resource name, and no such value may appear in a manifest.

This module only CHECKS a manifest. It starts no container, calls no API and holds no key. The model slot is empty until the operator chooses a model; the operator holds the key
(or the player holds their own); no key, token or password is ever written into a manifest or an image. The container's network is limited to the hosts of its selected APIs.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

FORMAT = "fikurack/1"
PERSONAS = {   # ai slot -> (FIKU side, name, game)
    "sigAI": ("A", "Luna", "FAIRY_LIFE_GAME"),
    "quoAI": ("B", "Lenia Fairy", "SPIRAL_FAIRY"),
}
UNITS = [f"unit{i:02d}" for i in range(1, 19)]
KINDS = {u: ("flower" if i < 8 else "herb") for i, u in enumerate(UNITS)}
# id -> (hosts, where the key goes, who holds it). hosts None: the player or operator supplies them per container.
API_REGISTRY = {
    "chartui_backend": (["127.0.0.1", "localhost"], "bearer-or-ticket", "operator"),   # the virtual backend (Pop Pass server); loopback only
    "mapbox": (["api.mapbox.com"], "query", "operator"),
    "purpleair": (["api.purpleair.com"], "header", "operator"),
    "huggingface": (["huggingface.co"], "header", "operator"),
    "gemini": (["generativelanguage.googleapis.com"], "header", "operator"),
    "news_feeds": (None, "none", "player"),
}
MODES = ("computer_use_research",)
SECRET_NAMES = re.compile(r"(secret|token|password|passwd|api_?key|private|credential|authorization)", re.I)
HOST = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,40}$")
TOP = {"format", "container", "persona", "model", "crn", "apis", "mode", "limits", "human_takeover", "audit_log"}


class RackError(ValueError):
    pass


def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def crn_digest(entries: list[dict], units: list[str]) -> str:
    """Digest of the chosen units' entries, in file order (the same canonical form as unitpack)."""
    return hashlib.sha256(canon([e for e in entries if e["unit"] in units])).hexdigest()


def _walk_keys(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield f"{path}/{k}", k
            yield from _walk_keys(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _walk_keys(v, f"{path}[{i}]")


def validate(m, crn_file: str | Path | None = None) -> dict:
    """Raises RackError on the first problem; returns the manifest plus the derived `egress` list. With `crn_file` the CRN digest is recomputed and compared."""
    if not isinstance(m, dict) or set(m) != TOP:
        raise RackError("manifest must have exactly: " + ", ".join(sorted(TOP)))
    if m["format"] != FORMAT or not (isinstance(m["container"], str) and ID.match(m["container"])):
        raise RackError("bad format or container id")
    for path, k in _walk_keys(m):
        if SECRET_NAMES.search(k) and k not in ("key_held_by", "key_in"):
            raise RackError(f"a key, token or password must never be written here ({path})")
    p = m["persona"]
    if not (isinstance(p, dict) and set(p) == {"fiku", "name", "ai", "game"}) or p["ai"] not in PERSONAS or (p["fiku"], p["name"], p["game"]) != PERSONAS[p["ai"]]:
        raise RackError("persona must be exactly one of: sigAI = Luna (FIKU-A, FAIRY_LIFE_GAME), quoAI = Lenia Fairy (FIKU-B, SPIRAL_FAIRY)")
    md = m["model"]
    if not (isinstance(md, dict) and set(md) == {"slot", "provider", "model_id", "key_held_by"}) or md["slot"] != p["ai"] or md["key_held_by"] not in ("operator", "player"):
        raise RackError("model: one slot, equal to the persona's ai, with key_held_by operator or player")
    if (md["provider"] is None) != (md["model_id"] is None) or any(v is not None and not (isinstance(v, str) and 0 < len(v) <= 80 and v.isprintable()) for v in (md["provider"], md["model_id"])):
        raise RackError("model provider and model_id are both null (not chosen yet) or both short printable strings")
    c = m["crn"]
    if not (isinstance(c, dict) and set(c) == {"file", "units", "entries_digest"}) or not (isinstance(c["file"], str) and 0 < len(c["file"]) <= 200 and not c["file"].startswith("/") and ".." not in c["file"]):
        raise RackError("crn: one file (a relative path), a list of units and the digest of those units' entries")
    if not (isinstance(c["units"], list) and 1 <= len(c["units"]) <= 18 and len(set(c["units"])) == len(c["units"]) and all(u in UNITS for u in c["units"])):
        raise RackError("crn.units: 1 to 18 distinct botanical units unit01..unit18")
    if not (isinstance(c["entries_digest"], str) and re.fullmatch(r"[0-9a-f]{64}", c["entries_digest"])):
        raise RackError("crn.entries_digest must be 64 hex")
    if crn_file is not None:
        pack = json.loads(Path(crn_file).read_text(encoding="utf-8"))
        if pack.get("format") != "unitpack/2" or crn_digest(pack["entries"], c["units"]) != c["entries_digest"]:
            raise RackError("the CRN file does not match the digest of the chosen units")
    apis = m["apis"]
    if not (isinstance(apis, list) and 2 <= len(apis) <= 8):
        raise RackError("choose 2 to 8 APIs")
    seen, egress = set(), []
    for a in apis:
        if not (isinstance(a, dict) and set(a) == {"id", "hosts"}) or a["id"] not in API_REGISTRY or a["id"] in seen:
            raise RackError("each API is {id, hosts} with an id from the registry, once")
        seen.add(a["id"])
        reg_hosts, _, _ = API_REGISTRY[a["id"]]
        hosts = a["hosts"]
        if not (isinstance(hosts, list) and len(hosts) <= 12 and len(set(hosts)) == len(hosts) and all(isinstance(h, str) for h in hosts)):
            raise RackError(f"{a['id']}: hosts must be a short list of distinct names")
        if reg_hosts is not None and sorted(hosts) != sorted(reg_hosts):
            raise RackError(f"{a['id']}: hosts must be exactly {reg_hosts}")
        for h in hosts:
            if reg_hosts is None and not HOST.match(h):
                raise RackError(f"{a['id']}: '{h}' is not a plain domain name (no wildcards, no IP address, no scheme, no port)")
        egress += hosts
    if "chartui_backend" not in seen:
        raise RackError("every container reaches the virtual backend: include chartui_backend")
    if m["mode"] not in MODES or m["human_takeover"] is not True or m["audit_log"] != "hash-chained":
        raise RackError("mode computer_use_research needs human_takeover true and a hash-chained audit_log")
    lim = m["limits"]
    if not (isinstance(lim, dict) and set(lim) == {"cpus", "memory_mb", "max_steps", "wall_clock_s"}):
        raise RackError("limits: cpus, memory_mb, max_steps, wall_clock_s")
    ok = lambda v, lo, hi, kind=int: isinstance(v, kind) and not isinstance(v, bool) and lo <= v <= hi
    if not (ok(lim["cpus"], 0.5, 8, (int, float)) and ok(lim["memory_mb"], 256, 16384) and ok(lim["max_steps"], 1, 500) and ok(lim["wall_clock_s"], 10, 3600)):
        raise RackError("limits out of range (cpus 0.5..8, memory 256..16384 MB, steps 1..500, wall clock 10..3600 s)")
    return dict(m, egress=sorted(set(egress)))


def validate_rack(manifests: list[dict], crn_file=None) -> list[dict]:
    """Several containers side by side: each valid on its own, ids unique, and no two identical (same persona, same units, same APIs)."""
    out, ids, shapes = [], set(), set()
    for m in manifests:
        v = validate(m, crn_file)
        shape = (m["persona"]["ai"], tuple(m["crn"]["units"]), tuple(sorted(a["id"] for a in m["apis"])))
        if m["container"] in ids or shape in shapes:
            raise RackError(f"container {m['container']}: duplicate id or an identical container already exists")
        ids.add(m["container"]); shapes.add(shape); out.append(v)
    return out
