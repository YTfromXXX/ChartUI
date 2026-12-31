import copy
import importlib.util
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pr", NS / "provenance_record.py")
pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr)
H = "a" * 64


def rec(kind="own", **kw):
    base = {"own": {"terms": "owner"}, "licensed": {"terms": "CC-BY-4.0", "source": "https://example.org/license"},
            "public-law": {"terms": "no-copyright-statute", "source": "https://laws.e-gov.go.jp/api/1/lawdata/324AC0000000204"},
            "consented": {"terms": "agreed use in persona notes", "consent": "consent-2026-001"},
            "quote": {"terms": "quotation", "source": "https://example.org/book", "quote": "a short quoted passage", "attribution": "Author, Title, p. 12"}}[kind]
    r = {"id": "rec-001", "kind": kind, "sha256": H, "reviewer": "reviewer-01"}
    r.update(base)
    r.update(kw)
    return r


@pytest.mark.parametrize("kind", ["own", "licensed", "public-law", "consented", "quote"])
def test_complete_records_of_every_allowed_kind_are_used(kind):
    assert pr.decide(rec(kind)) == {"decision": "USE", "reasons": []}


def test_unknown_origin_is_quarantined_never_used_for_now():
    assert pr.decide({"id": "x-unknown", "kind": "unknown"}) == {"decision": "QUARANTINE", "reasons": ["origin_unknown"]}
    assert pr.decide(dict(rec("own"), kind="unknown"))["decision"] == "QUARANTINE"


@pytest.mark.parametrize("kind,edit,code", [
    ("own", {"sha256": "short"}, "bad_sha256"), ("own", {"terms": ""}, "terms_missing"), ("own", {"terms": "something else"}, "own_means_terms_owner"), ("own", {"reviewer": ""}, "no_human_reviewer"),
    ("own", {"reviewer": "a b"}, "no_human_reviewer"), ("own", {"id": "Bad Id"}, "bad_id"), ("licensed", {"source": "http://example.org/x"}, "source_url_missing"), ("licensed", {"source": None}, "source_url_missing"),
    ("public-law", {"source": "ftp://x"}, "source_url_missing"), ("consented", {"consent": ""}, "consent_reference_missing"), ("consented", {"consent": "Taro Yamada"}, "consent_reference_missing"),
    ("quote", {"quote": "x" * 201}, "quote_too_long_or_unattributed"), ("quote", {"quote": ""}, "quote_too_long_or_unattributed"), ("quote", {"attribution": ""}, "quote_too_long_or_unattributed"),
    ("quote", {"attribution": "a@b.c"}, "quote_too_long_or_unattributed"), ("own", {"terms": "o<script>"}, "terms_missing"),
])
def test_incomplete_records_are_refused_with_a_fixed_reason(kind, edit, code):
    r = pr.decide(rec(kind, **edit))
    assert r["decision"] == "REFUSE" and code in r["reasons"]


@pytest.mark.parametrize("bad", [None, 5, "x", [], {"kind": "grave"}, {"id": "abc", "kind": "stolen"}])
def test_garbage_and_unknown_kinds_are_refused(bad):
    assert pr.decide(bad)["decision"] == "REFUSE"


def test_a_batch_is_admitted_only_if_every_record_is_clean():
    ok = pr.gate([rec("own"), rec("public-law", id="rec-002")])
    assert ok == {"admitted": ["rec-001", "rec-002"], "held": {}, "batchOk": True}
    mixed = pr.gate([rec("own"), {"id": "rec-003", "kind": "unknown"}, rec("quote", id="rec-004", quote="y" * 300)])
    assert mixed["batchOk"] is False and mixed["admitted"] == ["rec-001"] and set(mixed["held"]) == {"rec-003", "rec-004"} and mixed["held"]["rec-003"]["decision"] == "QUARANTINE"
    assert pr.gate([])["batchOk"] is False and pr.gate([None])["batchOk"] is False


def test_records_never_carry_a_person_name_or_address_by_construction():
    r = rec("consented", consent="a@b.c")
    assert pr.decide(r)["decision"] == "REFUSE"
    for field in ("terms", "attribution"):
        assert pr.decide(rec("quote", **{field: "someone@example.com"}))["decision"] == "REFUSE"


def test_module_is_offline():
    src = (NS / "provenance_record.py").read_text()
    for bad in ("import socket", "import urllib", "requests", "subprocess", "open(", "environ"):
        assert bad not in src
