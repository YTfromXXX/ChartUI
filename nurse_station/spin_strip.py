"""The ledger as strata, read as the owner's snake (0) and tree (1).

A claim is a tree (1) only when it is 'verified' (an opened primary source, or two opened sources). Everything else (unchecked, reported, single-source, gap, unverified) stays a snake (0).
So the strip honestly shows how much of the paper has grown into a tree: today, none. Offline; reads one ledger file."""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
STATUSES = ("verified", "reported", "reported-single-source", "search-gap", "unverified")
SNAKE, TREE = "蛇", "木"


def load(path=None):
    return json.loads(pathlib.Path(path or HERE / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def bits(ledger):
    out = []
    for c in ledger["claims"]:
        if c["status"] not in STATUSES:
            raise ValueError("unknown status for %s" % c["id"])
        out.append((c["id"], 1 if c["status"] == "verified" else 0))
    return out


def strip(ledger):
    return "".join(TREE if b else SNAKE for _, b in bits(ledger))


def summary(ledger):
    b = bits(ledger)
    trees = sum(x for _, x in b)
    return {"claims": len(b), "tree": trees, "snake": len(b) - trees, "binary": "".join(str(x) for _, x in b)}
