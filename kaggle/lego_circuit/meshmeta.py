"""`.meshmeta`: a small description of how the glass-tube mesh is drawn. Structure only, never pixels or samples.

Canonical JSON (sorted keys, no spaces), at most 2048 bytes, strict keys. Unknown keys are refused so nothing else can ride along.
"""
import json

MAGIC = "meshmeta/1"
MAX_BYTES = 2048
LIMITS = {"radius": (0.05, 1.0), "turns": (1, 9), "lanes": (1, 6), "bloom": (0.0, 3.0), "samples": (64, 1024)}
KINDS = ("trefoil", "figure_eight", "torus_knot")


class MeshMetaError(ValueError):
    pass


def make(kind="trefoil", radius=0.38, turns=3, lanes=6, bloom=1.2, samples=420, palette=None) -> dict:
    palette = palette or ["#ffd54a", "#ff6b6b", "#ff9f43", "#b57bff", "#4fd1c5", "#6fa8ff"][:lanes]
    return validate({"meshmeta": MAGIC, "kind": kind, "radius": radius, "turns": turns, "lanes": lanes,
                     "bloom": bloom, "samples": samples, "palette": palette})


def validate(d: dict) -> dict:
    if not isinstance(d, dict) or set(d) != {"meshmeta", "kind", "radius", "turns", "lanes", "bloom", "samples", "palette"}:
        raise MeshMetaError("unexpected or missing keys")
    if d["meshmeta"] != MAGIC or d["kind"] not in KINDS:
        raise MeshMetaError("bad magic or kind")
    for k, (lo, hi) in LIMITS.items():
        v = d[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise MeshMetaError(f"{k} out of range")
    for k in ("turns", "lanes", "samples"):
        if int(d[k]) != d[k]:
            raise MeshMetaError(f"{k} must be an integer")
    pal = d["palette"]
    if not isinstance(pal, list) or len(pal) != d["lanes"] or not all(
            isinstance(c, str) and len(c) == 7 and c[0] == "#" and all(h in "0123456789abcdefABCDEF" for h in c[1:]) for c in pal):
        raise MeshMetaError("palette must be one #rrggbb per lane")
    return d


def encode(d: dict) -> bytes:
    raw = json.dumps(validate(d), sort_keys=True, separators=(",", ":")).encode()
    if len(raw) > MAX_BYTES:
        raise MeshMetaError("too large")
    return raw


def decode(raw: bytes) -> dict:
    if len(raw) > MAX_BYTES:
        raise MeshMetaError("too large")
    try:
        d = json.loads(raw)
    except ValueError as e:
        raise MeshMetaError("not JSON") from e
    d = validate(d)
    if encode(d) != raw:
        raise MeshMetaError("not canonical")
    return d
