"""unitpack/2: 270 Game-of-Life circuits (18 botanical units x 15 rounds), each combined with one of 72 sigil slots and placed on a cell of the 6 x 8 seed grid; a signable manifest.

Names: the 72 sigil slots are the 72 leaf words of the flavour wheel (flavorwheel.py), and a circuit is named "<leaf>.<unit>.<round>". The 18 units are 18 of those wheel words (blossom and herb words).
Seed titles for the grid cells are product names and stay private: a public pack has only each cell's commitment (`seed_commit`, see seedgrid.py).

Each entry is a classical 8x8 torus Game of Life run for 16 generations from a seed derived from (unit, sigil, round). The final grid gives one MENTE coefficient per row
(live cells / 8, in permille), so an entry is an 8-cell vector in the layout "life-unit" (64 qubits as 8 cells of 8) with the usual `mv1:` fingerprint.
Nothing here is encryption and nothing is quantum: no secrecy and no quantum-security claim is made (an XOR keystream is not a cipher we use). Sigils are numbers 1..72 only.
The "backend" field only records the name found in docs/qpu_campaign/campaign_config.json; the pack runs nothing on any device.
"""
import hashlib
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flavorwheel as FW  # noqa: E402

FORMAT, DOMAIN = "unitpack/2", b"unitpack/2 sigma2\x00"
UNITS = tuple((f"unit{i + 1:02d}", s, "flower" if i < 8 else "herb") for i, s in enumerate(FW.BOTANICAL))
SIGILS, ROUNDS, GENS, N = 72, 15, 16, 8


def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def step(g: int) -> int:
    """One Life generation on the 8x8 torus; g is a 64-bit int, bit (y*8+x)."""
    out = 0
    for y in range(N):
        for x in range(N):
            n = sum((g >> (((y + dy) % N) * N + (x + dx) % N)) & 1 for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)
            alive = (g >> (y * N + x)) & 1
            if n == 3 or (alive and n == 2):
                out |= 1 << (y * N + x)
    return out


def entry(k: int) -> dict:
    unit, species, kind = UNITS[k % 18]
    sigil, rnd = k % SIGILS + 1, k // 18
    seed = int.from_bytes(hashlib.sha256(f"{FORMAT}|{unit}|{sigil}|{rnd}".encode()).digest()[:8], "big")
    g, pops = seed, [bin(seed).count("1")]
    for _ in range(GENS):
        g = step(g)
        pops.append(bin(g).count("1"))
    mente = [bin((g >> (r * N)) & 0xFF).count("1") * 1000 // N for r in range(N)]
    return {"n": k + 1, "name": f"{FW.sigil_name(sigil)}.{unit}.{rnd:02d}", "unit": unit, "species": species, "kind": kind, "sigil": sigil, "sigil_name": FW.sigil_name(sigil),
            "round": rnd, "cell": [k % 8, (k // 8) % 6], "seed": f"{seed:016x}", "pop": pops, "final": f"{g:016x}", "mente": mente, "fate": "extinct" if g == 0 else ("still" if step(g) == g else "active")}


def entries(count: int = 270) -> list[dict]:
    return [entry(k) for k in range(count)]


def fingerprint(e: dict) -> str:
    import sys
    root = str(Path(__file__).resolve().parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)
    from cure_oracle.qpu_lego import layout as L
    return L.mente_commit(L.uniform("life-unit", 1, 64, 8), [m / 1000 for m in e["mente"]])


def manifest(count: int = 270, backend: str | None = None, seeds: dict | None = None) -> dict:
    """seeds: {(x, y): commitment or None} from seedgrid.commitments; without it entries carry no seed_commit."""
    es = entries(count)
    for e in es:
        e["mv"] = fingerprint(e)
        if seeds is not None:
            e["seed_commit"] = seeds[tuple(e["cell"])]
    cfg = Path(__file__).resolve().parents[2] / "docs/qpu_campaign/campaign_config.json"
    backend = backend or json.loads(cfg.read_text(encoding="utf-8")).get("qpu_backend", "")
    stats = {f: sum(e["fate"] == f for e in es) for f in ("extinct", "still", "active")}
    return {"format": FORMAT, "count": len(es), "units": 18, "sigils": SIGILS, "generations": GENS, "backend_noted": backend, "ran_on_hardware": False,
            "fates": stats, "entries_digest": hashlib.sha256(canon(es)).hexdigest(), "entries": es}


def sign(m: dict, key) -> dict:
    from ppc_sdk import sigma2
    body = {k: v for k, v in m.items() if k != "sigma"}
    return dict(body, sigma=f"{sigma2.PREFIX}:{sigma2._b64(key.public)}:{sigma2._b64(sigma2.sign_bytes(key, DOMAIN + canon(body)))}")


def verify(m: dict, trusted: set[str] | None = None) -> str:
    from ppc_sdk import sigma2
    body = {k: v for k, v in m.items() if k != "sigma"}
    if body.get("format") != FORMAT or hashlib.sha256(canon(body["entries"])).hexdigest() != body.get("entries_digest") or len(body["entries"]) != body.get("count"):
        raise ValueError("manifest content does not match its digest")
    pub, sig = sigma2.parse(m.get("sigma"))
    if not sigma2.verify_bytes(pub, sig, DOMAIN + canon(body)):
        raise ValueError("signature does not match this manifest")
    kid = sigma2.key_id(pub)
    if trusted is not None and kid not in trusted:
        raise ValueError(f"key {kid} is not registered")
    return kid


if __name__ == "__main__":
    # python3 unitpack.py public.json [private.json]   (reads local/chart_text.json and local/seed_secret.hex when present; creates the secret once)
    import seedgrid as SG
    root = Path(__file__).resolve().parents[2] / "local"
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "unitpack-2.json")
    if (root / "chart_text.json").exists():
        root.mkdir(exist_ok=True)
        sec = root / "seed_secret.hex"
        if not sec.exists():
            sec.write_text(SG.new_secret().hex())
        secret, grid = bytes.fromhex(sec.read_text().strip()), json.loads((root / "chart_text.json").read_text(encoding="utf-8"))["grid"]
        m = manifest(seeds=SG.commitments(grid, secret))
        if len(sys.argv) > 2:
            Path(sys.argv[2]).write_text(json.dumps(SG.private_pack(m, grid), ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        m = manifest()
    out.write_text(json.dumps(m, sort_keys=True, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(m["count"], m["fates"], m["entries_digest"])
