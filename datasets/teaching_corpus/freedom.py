"""Freedom level of a Genesis Mesh corpus (own data only).

Four counts decide the level:
  chars     total characters of text in the corpus
  personas  distinct persona names
  gospels   entries of kind exemplar (the "gospel" side)
  papers    papers that carry signatures of at least `min_signers` distinct
            keys (MENTE rule: two or more models/people sign; default 2)
A paper is counted only if every signature verifies over the paper's own
text hash. Thresholds are parameters: the owner has not fixed them yet, the
defaults below are placeholders and are reported with every result.
This measures how much material there is; it says nothing about quality.
"""
import hashlib
import json

PLACEHOLDER_TIERS = [  # (level, chars, personas, gospels, papers)
    (1, 10_000, 3, 1, 0),
    (2, 50_000, 9, 6, 1),
    (3, 200_000, 18, 18, 3),
    (4, 1_000_000, 36, 54, 9),
]
DOMAIN = b"genesis-mesh/paper/1\n"


def paper_digest(text):
    return hashlib.sha256(DOMAIN + text.encode("utf-8")).hexdigest()


def sign_paper(paper, key):
    from ppc_sdk import sigma2
    msg = DOMAIN + paper_digest(paper["text"]).encode()
    sig = sigma2.sign_bytes(key, msg)
    s = "%s:%s:%s" % (sigma2.PREFIX, sigma2._b64(key.public), sigma2._b64(sig))
    return dict(paper, signatures=list(paper.get("signatures", [])) + [s])


def valid_signers(paper):
    """Key ids whose signature verifies; any bad signature makes the paper invalid (empty set)."""
    from ppc_sdk import sigma2
    out = set()
    msg = DOMAIN + paper_digest(paper.get("text", "")).encode()
    for s in paper.get("signatures", []):
        try:
            pub, sig = sigma2.parse(s)
        except ValueError:
            return set()
        if not sigma2.verify_bytes(pub, sig, msg):
            return set()
        out.add(sigma2.key_id(pub))
    return out


def counts(entries, papers, min_signers=2):
    texts = [e.get("text", "") for e in entries] + [p.get("text", "") for p in papers]
    personas = {s.get("name") for e in entries for s in e.get("speakers", []) if s.get("role") == "fictional_person"}
    return {
        "chars": sum(len(t) for t in texts),
        "personas": len(personas),
        "gospels": sum(1 for e in entries if e.get("kind") == "exemplar"),
        "papers": sum(1 for p in papers if len(valid_signers(p)) >= min_signers),
        "min_signers": min_signers,
    }


def level(c, tiers=PLACEHOLDER_TIERS):
    best = 0
    for lv, ch, pe, go, pa in tiers:
        if c["chars"] >= ch and c["personas"] >= pe and c["gospels"] >= go and c["papers"] >= pa:
            best = lv
    prov = tiers is PLACEHOLDER_TIERS
    return {"level": best, "counts": c, "tiers_are_placeholders": prov,
            "note": "仮（段階の数字は仮置き）" if prov else "tiers set by the owner"}


if __name__ == "__main__":
    import sys
    d = json.load(open(sys.argv[1]))
    print(json.dumps(level(counts(d.get("entries", []), d.get("papers", []))), ensure_ascii=False, indent=1))
