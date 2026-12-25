#!/usr/bin/env python3
"""Batch generator: A/B route URLs and growth commands for FairyLifeGame on the Sig2 front-end channels (Ch.1..19).

  python tools/generate_fairy_urls.py [--out DIR] [--gens N] [--base /sig2/play]

Everything is deterministic and offline. For each channel (1..19) and each colour letter (S|R|B|P) a small Game-of-Life world on the 8x6 grid is seeded from
sha256("fairy-life/1:<ch>:<letter>") (with the two fixed anchors forced alive) and evolved N generations (birth, survival, underpopulation, overcrowding; no wrap).
Each generation gives an A/B pair: A reads the world as Luna's L_x_y cells, B as Lenia Fairy's G_x_y cells.

URLs are RELATIVE paths under an allowed base (default /sig2/play, or the allow-list in SIG2_PUBLIC_BASE_URL, a comma-separated list of relative base paths).
No scheme, host, '//' or '..' is ever produced or accepted. Scores and live-stream effects are simulation only; the manifest is isProvisional and UNSIGNED.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datasets.teaching_corpus import shell_architect as sa  # noqa: E402
from python_vm_api import letter_rack, vm_bridge as vb  # noqa: E402

COLS, ROWS = 8, 6
LETTERS = "SRBP"
ANCHOR_A, ANCHOR_B = (3, 2), (6, 4)
DEFAULT_BASES = ["/sig2/play"]
BASE_RE = re.compile(r"^/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*$")
MAX_GENS = 24
URL_RE = r"^%s/life\?ch=(?:[1-9]|1[0-9])&branch=[AB]&gen=\d{2}&cell=[GL]_[0-7]_[0-5]&color=[SRBP]$"
STATUS = "SIMULATED / PROVISIONAL"


def allowed_bases(env=None):
    raw = (os.environ if env is None else env).get("SIG2_PUBLIC_BASE_URL", "")
    bases = [b.strip() for b in raw.split(",") if b.strip()] if raw.strip() else list(DEFAULT_BASES)
    for b in bases:
        if not BASE_RE.match(b) or b.startswith("//"):
            raise ValueError("every allowed base must be a relative path like /sig2/play (no scheme, host, '..' or query)")
    return bases


def is_safe_url(url, bases):
    return isinstance(url, str) and any(re.match(URL_RE % re.escape(b), url) for b in bases)


def seed_world(ch, letter):
    d = hashlib.sha256(("fairy-life/1:%d:%s" % (ch, letter)).encode()).digest()
    alive = {(i % COLS, i // COLS) for i in range(COLS * ROWS) if (d[i // 8] >> (i % 8)) & 1}
    return alive | {ANCHOR_A, ANCHOR_B}


def step(alive):
    """One generation. Returns (next_world, births, survivals, underpopulation, overcrowding)."""
    nxt, births, surv, under, over = set(), 0, 0, 0, 0
    for y in range(ROWS):
        for x in range(COLS):
            n = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and (x + dx, y + dy) in alive)
            if (x, y) in alive:
                if n in (2, 3):
                    nxt.add((x, y)); surv += 1
                elif n < 2:
                    under += 1
                else:
                    over += 1
            elif n == 3:
                nxt.add((x, y)); births += 1
    return nxt, births, surv, under, over


def _pick(alive, anchor):
    if anchor in alive:
        return anchor, False
    if alive:
        return min(alive, key=lambda p: (p[1], p[0])), False
    return anchor, True


def _stage(births, deaths):
    return "BIRTH" if births > deaths else "SPARSE" if deaths > births else "SURVIVAL"


def _bpm(ch):
    return 90 + (ch - 1) * 50 // 18


def _commands(ch, bpm):
    cmds = ["zap %d" % ch, "compile socket0", "deploy %d" % ch, "sync %d" % bpm, "emerge"]
    assert all(letter_rack.valid_command(c) for c in cmds)
    return [{"command": c, "executed": False} for c in cmds]


def generate(gens=3, base=None, bases=None):
    bases = bases or allowed_bases()
    base = base or bases[0]
    if base not in bases:
        raise ValueError("base %r is not in the allowed list %s" % (base, bases))
    if not isinstance(gens, int) or isinstance(gens, bool) or not 1 <= gens <= MAX_GENS:
        raise ValueError("gens must be an integer 1..%d" % MAX_GENS)
    doors = {c["channelId"]: c["doorState"] for c in vb.channel_dock(True)}
    poly = {c["id"]: c["polyhedron"] for c in sa.channels()["channels"]}
    entries = []
    for ch in range(1, 20):
        for letter in LETTERS:
            world = seed_world(ch, letter)
            for g in range(1, gens + 1):
                world, b, s, u, o = step(world)
                for br, (pre, anchor) in (("A", ("L", ANCHOR_A)), ("B", ("G", ANCHOR_B))):
                    (x, y), extinct = _pick(world, anchor)
                    cell = "%s_%d_%d" % (pre, x, y)
                    url = "%s/life?ch=%d&branch=%s&gen=%02d&cell=%s&color=%s" % (base, ch, br, g, cell, letter)
                    assert is_safe_url(url, bases)
                    entries.append({"channelId": ch, "color": letter, "branch": br, "gen": g, "cell": cell, "url": url, "doorState": doors[ch],
                                    "polyhedron": poly[ch], "alive": len(world), "extinct": extinct,
                                    "births": b, "survivals": s, "underpopulation": u, "overcrowding": o, "stage": _stage(b, u + o),
                                    "commands": _commands(ch, _bpm(ch))})
    body = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {"format": "fairy-urls/1", "game": "FAIRY_LIFE_GAME", "base": base, "allowedBases": bases, "channels": 19, "letters": list(LETTERS), "generations": gens,
            "count": len(entries), "entriesSha256": hashlib.sha256(body.encode("utf-8")).hexdigest(), "isProvisional": True, "simulated": True,
            "status": STATUS, "signatureStatus": "UNSIGNED", "entries": entries}


def write(manifest, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(manifest, sort_keys=True, indent=1, ensure_ascii=False) + "\n"
    (out / "fairy_urls.json").write_text(text, encoding="utf-8")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    (out / "fairy_urls.json.sha256").write_text("%s  fairy_urls.json\n" % digest, encoding="utf-8")
    return digest


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "chartui_local/fairy_urls"))
    ap.add_argument("--gens", type=int, default=3)
    ap.add_argument("--base", default=None)
    a = ap.parse_args(argv)
    try:
        m = generate(a.gens, a.base)
    except ValueError as e:
        print("generate_fairy_urls: %s" % e, file=sys.stderr)
        return 2
    d = write(m, a.out)
    print("[fairy_urls] count=%d gens=%d base=%s status=%s" % (m["count"], m["generations"], m["base"], STATUS))
    print("[fairy_urls] sha256=%s file=%s" % (d, pathlib.Path(a.out) / "fairy_urls.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
