#!/usr/bin/env python3
"""Turn an e-Gov law-data XML (API v1 `lawdata/<LawId>`) into a plain markdown of the MAIN PROVISION, verbatim, with a provenance header.

  python tools/egov_law_text.py law.xml --url https://laws.e-gov.go.jp/api/1/lawdata/324AC0000000204 --fetched 2026-12-31 > text.md

The XML is untrusted input: a DOCTYPE or entity declaration is refused (no entity expansion), the size is capped, and only the text of Article / Paragraph / Item / Sentence elements is read.
The sha256 of the exact bytes is printed so the file can be re-fetched and compared. Statutes are not covered by copyright in Japan (Copyright Act, Art. 13), so quoting them is fine.
"""
import argparse
import hashlib
import pathlib
import sys
import xml.etree.ElementTree as ET

MAX_BYTES = 2_000_000


class LawError(ValueError):
    pass


def parse(raw):
    if len(raw) > MAX_BYTES:
        raise LawError("file too large")
    head = raw[:4096].lower()
    if b"<!doctype" in raw.lower() or b"<!entity" in raw.lower() or b"<?xml-stylesheet" in head:
        raise LawError("DOCTYPE, entity declarations and stylesheets are refused")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise LawError("not well-formed XML")
    code = root.findtext("Result/Code")
    if code not in (None, "0"):
        raise LawError("the API reported an error")
    law = root.find(".//Law")
    if law is None or law.find(".//MainProvision") is None:
        raise LawError("no Law/MainProvision found")
    return root, law


def sentences(e):
    return "".join(s.text or "" for s in e.iter("Sentence"))


def articles(law):
    out = []
    for a in law.find(".//MainProvision").iter("Article"):
        paras = []
        for p in a.findall("Paragraph"):
            ps = p.find("ParagraphSentence")
            paras.append({"num": p.get("Num"), "text": sentences(ps) if ps is not None else "",
                          "items": [{"num": it.get("Num"), "text": sentences(it)} for it in p.findall("Item")]})
        out.append({"num": a.get("Num"), "caption": (a.findtext("ArticleCaption") or "").strip(), "paragraphs": paras})
    return out


def to_markdown(raw, url, fetched, note=""):
    root, law = parse(raw)
    digest = hashlib.sha256(raw).hexdigest()
    title = law.findtext(".//LawTitle") or ""
    num = law.findtext("LawNum") or ""
    lines = ["# %s (%s)" % (title, num), "",
             "Verbatim main provision (本則) from the e-Gov law-data API. Supplementary provisions (附則) are not included.", "",
             "- source: %s" % url, "- fetched: %s" % fetched, "- sha256 of the XML bytes: `%s`" % digest]
    if note:
        lines.append("- note: %s" % note)
    lines.append("")
    for a in articles(law):
        n = a["num"].replace("_", "の")
        lines.append("## 第%s条%s" % (n, (" " + a["caption"]) if a["caption"] else ""))
        for p in a["paragraphs"]:
            if p["text"]:
                lines.append("%s%s" % (("%s　" % p["num"]) if len(a["paragraphs"]) > 1 else "", p["text"]))
            for it in p["items"]:
                lines.append("　　%s　%s" % (it["num"], it["text"]))
        lines.append("")
    return "\n".join(lines), digest


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("xml")
    ap.add_argument("--url", required=True)
    ap.add_argument("--fetched", required=True)
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    try:
        md, digest = to_markdown(pathlib.Path(a.xml).read_bytes(), a.url, a.fetched, a.note)
    except (LawError, OSError) as e:
        print("egov_law_text: %s" % e, file=sys.stderr)
        return 1
    sys.stdout.write(md)
    print("[law] sha256=%s" % digest, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
