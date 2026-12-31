#!/usr/bin/env python3
"""Pacioli check for a research ledger: every claim (debit) must be paid for by at least one listed source (credit), and every source must back at least one claim.

  python tools/research_ledger.py docs/research/dissection_law_ledger.json

A claim may be marked `verified` only when it cites a primary source that was OPENED, or two independent sources that were opened. Gaps ("search-gap") are claims about what was NOT found and are
kept apart from findings. Offline; it reads the one file and prints a balance.
"""
import json
import pathlib
import re
import sys

STATUSES = ("verified", "reported", "reported-single-source", "search-gap", "unverified")
KINDS = ("primary-law-text", "primary-law-record", "primary", "secondary", "search-summary", "book")
URL = re.compile(r"^https://[A-Za-z0-9.-]+(:\d+)?/[^\s]*$")
ID = re.compile(r"^[SC][0-9]{1,3}$")


class LedgerError(ValueError):
    pass


def check(led):
    if led.get("format") != "research-ledger/1":
        raise LedgerError("not a research-ledger/1 document")
    src = {}
    for s in led["sources"]:
        if not ID.match(s["id"]) or not s["id"].startswith("S") or s["id"] in src:
            raise LedgerError("source ids must be unique S-numbers")
        if s["kind"] not in KINDS or not isinstance(s["opened"], bool) or not s.get("note") or not (URL.match(s["url"] or "") or (s["url"] is None and s["kind"] == "search-summary")):
            raise LedgerError("source %s is malformed" % s["id"])
        src[s["id"]] = s
    used, ids = set(), set()
    for c in led["claims"]:
        if not ID.match(c["id"]) or not c["id"].startswith("C") or c["id"] in ids:
            raise LedgerError("claim ids must be unique C-numbers")
        ids.add(c["id"])
        if c["status"] not in STATUSES or not c.get("text") or not c.get("caveat") or c.get("scope") not in ("JP", "KR", "GENERAL"):
            raise LedgerError("claim %s is malformed (status, text, caveat, scope)" % c["id"])
        if not c["sources"] or any(x not in src for x in c["sources"]):
            raise LedgerError("claim %s is not paid for: it needs at least one listed source" % c["id"])
        used.update(c["sources"])
        opened = [src[x] for x in c["sources"] if src[x]["opened"]]
        if c["status"] == "verified" and not (any(s["kind"].startswith("primary") for s in opened) or len(opened) >= 2):
            raise LedgerError("claim %s says verified without an opened primary source or two opened sources" % c["id"])
        if c["status"] == "reported-single-source" and len(c["sources"]) != 1:
            raise LedgerError("claim %s is marked single-source but cites several" % c["id"])
    orphans = sorted(set(src) - used)
    if orphans:
        raise LedgerError("sources that back no claim: %s" % ", ".join(orphans))
    return {"claims": len(led["claims"]), "sources": len(src), "verified": sum(1 for c in led["claims"] if c["status"] == "verified"),
            "gaps": sum(1 for c in led["claims"] if c["status"] == "search-gap"), "opened": sum(1 for s in src.values() if s["opened"])}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        b = check(json.loads(pathlib.Path(argv[0]).read_text(encoding="utf-8")))
    except (LedgerError, KeyError, TypeError, OSError, ValueError) as e:
        print("research_ledger: %s" % (e if isinstance(e, LedgerError) else "malformed ledger (%s)" % type(e).__name__), file=sys.stderr)
        return 1
    print("[ledger] balanced: claims=%(claims)d sources=%(sources)d opened=%(opened)d verified=%(verified)d gaps=%(gaps)d" % b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
