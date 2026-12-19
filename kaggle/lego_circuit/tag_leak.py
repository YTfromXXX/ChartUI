"""How much does a deterministic tag leak about which label was used? (toy data, simulation with real HMAC / SHA-256)

An observer sees only (cell, tag) for each update plus the public colour letter, and knows the label list and the label frequencies
(the attacker's prior). Four tag schemes:
  global   HMAC(key, label)                 same label -> same tag everywhere
  percell  HMAC(key, cell|label)            same label -> same tag only inside one cell
  nonce    HMAC(key, cell|nonce|label)      every update has a fresh tag
  commit   sha256(domain|label|r)           fresh 128-bit blinder per update
Metrics, all measured over repeated random trials:
  link    chance that two updates with the same label look linked (equal tag)
  false   chance that two updates with different labels look linked (always 0 for deterministic tags)
  acc     fraction of updates whose label the observer names correctly by frequency analysis (rank repeated tag groups by size, match to label ranks; one-off tags get the prior's mode)
  base    the same fraction with NO tags at all (guess the most frequent label), and base_letter with only the public colour letter
"""
import hashlib
import hmac
import random
import secrets
from collections import Counter, defaultdict

import hash_conceal as hc

LABELS = hc.labels()                                       # 12, grouped 3 per colour letter
LETTER = {l: c for c, (n, subs) in hc.COLORS.items() for l in (n, *subs)}
KEY = b"k" * 32


def prior(kind: str) -> list[float]:
    w = [1.0] * len(LABELS) if kind == "uniform" else [1.0 / (i + 1) for i in range(len(LABELS))]
    s = sum(w)
    return [x / s for x in w]


def tag(scheme: str, cell: str, label: str, rng) -> str:
    if scheme == "global":
        return hmac.new(KEY, label.encode(), hashlib.sha256).hexdigest()
    if scheme == "percell":
        return hmac.new(KEY, f"{cell}|{label}".encode(), hashlib.sha256).hexdigest()
    if scheme == "nonce":
        return hmac.new(KEY, f"{cell}|{rng.getrandbits(64):016x}|{label}".encode(), hashlib.sha256).hexdigest()
    return hc.commit(label, rng.getrandbits(128).to_bytes(16, "big"))[0]


def trial(scheme: str, p: list[float], n: int, rng: random.Random) -> dict:
    cells = hc.cells()
    ups = [(rng.choice(cells), rng.choices(LABELS, p)[0]) for _ in range(n)]
    obs = [(c, tag(scheme, c, l, rng)) for c, l in ups]
    key_of = (lambda c, t: t) if scheme == "global" else (lambda c, t: (c, t))     # what an observer can compare
    groups = defaultdict(list)
    for i, (c, t) in enumerate(obs):
        groups[key_of(c, t)].append(i)
    # linkability over all pairs, by counting (not enumerating)
    same = Counter(l for _, l in ups)
    same_pairs = sum(v * (v - 1) // 2 for v in same.values())
    linked_pairs = sum(len(g) * (len(g) - 1) // 2 for g in groups.values())
    true_linked = sum(sum(v * (v - 1) // 2 for v in Counter(ups[i][1] for i in g).values()) for g in groups.values())
    # frequency analysis: within one comparable scope, biggest group gets the most frequent label, and so on
    order = [l for _, l in sorted(zip(p, LABELS), key=lambda x: -x[0])]
    correct = 0
    scopes = defaultdict(list)
    for k, g in groups.items():
        scopes[k[0] if scheme == "percell" else None].append(g)
    for gs in scopes.values():
        for rank, g in enumerate(sorted(gs, key=len, reverse=True)):
            guess = order[rank] if rank < len(order) and len(g) > 1 else order[0]      # a single sighting says nothing: fall back to the prior's mode
            correct += sum(ups[i][1] == guess for i in g)
    best = order[0]
    best_in = {c: max((l for l in LABELS if LETTER[l] == c), key=lambda l: p[LABELS.index(l)]) for c in hc.COLORS}
    return {"link": true_linked / same_pairs if same_pairs else 0.0, "false": (linked_pairs - true_linked) / max(1, n * (n - 1) // 2 - same_pairs),
            "acc": correct / n, "base": sum(l == best for _, l in ups) / n, "base_letter": sum(l == best_in[LETTER[l]] for _, l in ups) / n}


def run(sizes=(20, 100, 500, 2000), trials=40, seed=2026) -> dict:
    out = {}
    for kind in ("uniform", "zipf"):
        p = prior(kind)
        for scheme in ("global", "percell", "nonce", "commit"):
            for n in sizes:
                rng = random.Random(f"{seed}/{kind}/{scheme}/{n}")
                rs = [trial(scheme, p, n, rng) for _ in range(trials)]
                out[(kind, scheme, n)] = {k: sum(r[k] for r in rs) / trials for k in rs[0]}
    return out


if __name__ == "__main__":
    res = run()
    print(f"{'prior':8}{'scheme':9}{'n':>6}{'link':>8}{'false':>8}{'acc':>8}{'base':>8}{'letter':>8}")
    for (kind, scheme, n), r in res.items():
        print(f"{kind:8}{scheme:9}{n:>6}{r['link']:8.3f}{r['false']:8.3f}{r['acc']:8.3f}{r['base']:8.3f}{r['base_letter']:8.3f}")
