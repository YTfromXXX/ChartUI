#!/usr/bin/env python3
"""Provenance records for persona knowledge: nothing enters a persona's material without a record of where it came from and on what terms.

The historical lesson behind it (see docs/persona_research_fabrica.md): anatomy advanced on bodies whose origin nobody had to account for, and the reform that followed was
about origin and consent. The same rule for data: unknown origin is quarantined, never "used for now". Offline; one function, fixed reasons.

A record: {id, kind, source, terms, consent, reviewer, sha256}. kind is one of
  own          written by the project owner for this purpose (terms: "owner")
  licensed     a licence that allows this use (terms: the licence name; source: where the licence text is)
  public-law   statutes and other works not covered by copyright (terms: "no-copyright-statute" or similar)
  consented    from a person who agreed to this use (consent: a reference to the written consent, never the person's name)
  quote        a short quotation from a published work, kept within the limits of lawful quotation (terms: "quotation"; the passage must be short and attributed)
  unknown      origin not known: always QUARANTINE
"""
import re

KINDS = ("own", "licensed", "public-law", "consented", "quote", "unknown")
ID = re.compile(r"^[a-z0-9_-]{3,40}$")
SHA = re.compile(r"^[0-9a-f]{64}$")
URL = re.compile(r"^https://[A-Za-z0-9.-]+/\S*$")
REF = re.compile(r"^[A-Za-z0-9_.:-]{3,60}$")
TEXT = re.compile(r"^[^\n<>@]{1,120}$")
MAX_QUOTE_CHARS = 200
DECISIONS = ("USE", "QUARANTINE", "REFUSE")


def decide(rec):
    """Returns {decision, reasons}. USE only when the record is complete for its kind. Reasons are fixed codes."""
    why = []
    if not isinstance(rec, dict):
        return {"decision": "REFUSE", "reasons": ["not_a_record"]}
    if not (isinstance(rec.get("id"), str) and ID.match(rec["id"])):
        why.append("bad_id")
    kind = rec.get("kind")
    if kind not in KINDS:
        return {"decision": "REFUSE", "reasons": why + ["unknown_kind"]}
    if kind == "unknown":
        return {"decision": "QUARANTINE", "reasons": why + ["origin_unknown"]}
    if not (isinstance(rec.get("sha256"), str) and SHA.match(rec["sha256"])):
        why.append("bad_sha256")
    if not (isinstance(rec.get("terms"), str) and TEXT.match(rec["terms"])):
        why.append("terms_missing")
    if not (isinstance(rec.get("reviewer"), str) and REF.match(rec["reviewer"])):
        why.append("no_human_reviewer")
    if kind in ("licensed", "public-law", "quote") and not (isinstance(rec.get("source"), str) and URL.match(rec["source"])):
        why.append("source_url_missing")
    if kind == "consented" and not (isinstance(rec.get("consent"), str) and REF.match(rec["consent"])):
        why.append("consent_reference_missing")
    if kind == "quote":
        q = rec.get("quote")
        if not (isinstance(q, str) and 1 <= len(q) <= MAX_QUOTE_CHARS) or not isinstance(rec.get("attribution"), str) or not TEXT.match(rec.get("attribution", "")):
            why.append("quote_too_long_or_unattributed")
    if kind == "own" and rec.get("terms") != "owner":
        why.append("own_means_terms_owner")
    return {"decision": "USE" if not why else "REFUSE", "reasons": why}


def gate(records):
    """A batch may feed a persona only if EVERY record is USE; one quarantined or refused record keeps the whole batch out and the reasons are listed per id."""
    out = {"admitted": [], "held": {}}
    for r in records:
        d = decide(r)
        (out["admitted"].append(r["id"]) if d["decision"] == "USE" else out["held"].__setitem__(r.get("id", "?") if isinstance(r, dict) else "?", d))
    out["batchOk"] = not out["held"] and bool(out["admitted"])
    return out
