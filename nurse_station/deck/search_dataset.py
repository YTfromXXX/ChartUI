#!/usr/bin/env python3
"""A small, signed-able search dataset for the iOS app: a strict format, a validator and a bundle with a SHA-256 manifest. Standard library only, offline.
The rules are the point: a record must name a permitted source (an official API the owner has a key for, or the owner's own curation), carries short text only, has an https link or none, and can never carry a binary, an APK or a data: link.
Nothing here collects anything: no Google Play page, no Google search page and no AI-overview page is scraped (no public API exists for them and their terms forbid it). The owner fills records from permitted sources on the owner's own account.
The iOS app downloads `bundle.json`, checks its SHA-256 against the manifest and the holder's signature (deck/sign_measured_file.py works on any file), and only then shows it.
  python deck/search_dataset.py   # writes play/search_dataset_sample.json (owner-curated sample text written by Claude; no third-party content)"""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
FORMAT = "search-dataset/1"
SOURCES = ("owner-curated", "programmable-search-api", "gemini-api-grounded")        # the only permitted origins
FIELDS = ("query", "source", "title", "url", "snippet", "retrieved_on", "note")
MAX_TITLE, MAX_SNIPPET, MAX_RECORDS, MAX_BYTES = 120, 200, 500, 1_000_000
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
BANNED_URL = re.compile(r"(\.apk|\.aab|\.ipa|\.exe|^data:|^javascript:|play\.google\.com/store/apps|google\.com/search)", re.I)


def validate_record(r):
    if not isinstance(r, dict):
        return ["not a dict"]
    out = []
    extra, missing = set(r) - set(FIELDS), set(FIELDS) - set(r)
    if extra:
        out.append("unknown field(s): " + ", ".join(sorted(map(str, extra))))
    if missing:
        out.append("missing field(s): " + ", ".join(sorted(missing)))
    if out:
        return out
    if not (isinstance(r["query"], str) and 1 <= len(r["query"]) <= 60):
        out.append("query must be 1..60 characters")
    if r["source"] not in SOURCES:
        out.append("source must be one of " + ", ".join(SOURCES))
    if not (isinstance(r["title"], str) and 1 <= len(r["title"]) <= MAX_TITLE):
        out.append("title must be 1..%d characters" % MAX_TITLE)
    u = r["url"]
    if u is not None and not (isinstance(u, str) and u.startswith("https://") and len(u) <= 300 and not BANNED_URL.search(u)):
        out.append("url must be null or an https link that is not a binary, an app-store page or a search-result page")
    if r["source"] == "owner-curated" and u is not None:
        out.append("an owner-curated record carries no url (it is the owner's own text)")
    if r["source"] != "owner-curated" and u is None:
        out.append("a record from an API must carry the url it came from")
    if not (isinstance(r["snippet"], str) and len(r["snippet"]) <= MAX_SNIPPET):
        out.append("snippet must be at most %d characters (a short quotation, not a copy)" % MAX_SNIPPET)
    if not (isinstance(r["retrieved_on"], str) and DATE.match(r["retrieved_on"])):
        out.append("retrieved_on must be YYYY-MM-DD")
    if not (isinstance(r["note"], str) and len(r["note"]) <= 200):
        out.append("note must be at most 200 characters")
    return out


def validate_dataset(records):
    if not isinstance(records, list) or not 1 <= len(records) <= MAX_RECORDS:
        return ["records must be a list of 1..%d" % MAX_RECORDS]
    out = []
    for i, r in enumerate(records):
        out += ["record %d: %s" % (i, p) for p in validate_record(r)]
    return out


def build_bundle(records, version):
    problems = validate_dataset(records)
    if problems:
        raise ValueError("; ".join(problems))
    body = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if len(body.encode("utf-8")) > MAX_BYTES:
        raise ValueError("dataset is too large")
    return {"format": FORMAT, "version": version, "isProvisional": True, "records": records,
            "manifest": {"sha256_of_records": hashlib.sha256(body.encode("utf-8")).hexdigest(), "count": len(records), "bytes": len(body.encode("utf-8")), "signature": None,
                         "signature_note": "empty: the holder signs the file with deck/sign_measured_file.py; Claude never signs"}}


def verify_bundle(bundle):
    """(ok, reason): format, every record, and the manifest hash and count."""
    try:
        if bundle["format"] != FORMAT:
            return False, "format"
        problems = validate_dataset(bundle["records"])
        if problems:
            return False, problems[0]
        body = json.dumps(bundle["records"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        m = bundle["manifest"]
        if m["sha256_of_records"] != hashlib.sha256(body.encode("utf-8")).hexdigest() or m["count"] != len(bundle["records"]) or m["bytes"] != len(body.encode("utf-8")):
            return False, "manifest does not match the records"
    except (KeyError, TypeError):
        return False, "malformed"
    return True, "ok"


SAMPLE = [("花", "花の検索語の見本。視点を回して見せる表示の題材(見本の文章)。"), ("蛇", "蛇の検索語の見本。視点を回して見せる表示の題材(見本の文章)。"),
          ("大人(カードゲーム)", "大人向けのカードゲームの検索語の見本(見本の文章)。"), ("子供(ボードゲーム)", "ボードゲームという題材の検索語の見本。18歳以上のアプリの中の題材で、子供の利用者は対象にしない(見本の文章)。")]


def sample():
    return [{"query": q, "source": "owner-curated", "title": q + "(見本)", "url": None, "snippet": s, "retrieved_on": "2027-01-02", "note": "sample text written for the format check; replace with your own curation or API results"} for q, s in SAMPLE]


def main():
    (ROOT / "play/search_dataset_sample.json").write_text(json.dumps(build_bundle(sample(), "sample-1"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/search_dataset_sample.json")


if __name__ == "__main__":
    sys.exit(main())
