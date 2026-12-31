import copy
import importlib.util
import json
import pathlib
import subprocess
import sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rl", ROOT / "tools/research_ledger.py")
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)
LED = json.loads((ROOT / "docs/research/dissection_law_ledger.json").read_text(encoding="utf-8"))


def mut(edit):
    d = copy.deepcopy(LED)
    edit(d)
    return d


def test_the_shipped_ledger_balances_and_claims_nothing_is_verified():
    b = rl.check(LED)
    assert b == {"claims": 8, "sources": 6, "verified": 0, "gaps": 2, "opened": 0}
    assert all(c["status"] != "verified" for c in LED["claims"]) and "nothing here is verified yet" in LED["rule"]
    assert "no single 'day'" in LED["answerSoFar"]


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["claims"][0].update(sources=[]), "not paid for"),
    (lambda d: d["claims"][0].update(sources=["S99"]), "not paid for"),
    (lambda d: d.update(claims=[c for c in d["claims"] if c["id"] not in ("C7", "C8")]), "back no claim"),          # S6 is then cited by nobody
    (lambda d: d["sources"].append({"id": "S7", "title": "x", "url": "https://example.org/a", "kind": "secondary", "opened": False, "note": "n"}), "back no claim"),
    (lambda d: d["claims"][0].update(status="verified"), "without an opened"),
    (lambda d: d["claims"][5].update(sources=["S5", "S6"]), "single-source"),
    (lambda d: d["claims"][0].update(status="proven"), "malformed"),
    (lambda d: d["claims"][0].update(caveat=""), "malformed"),
    (lambda d: d["claims"][0].update(scope="CN"), "malformed"),
    (lambda d: d["claims"].append(dict(d["claims"][0])), "unique"),
    (lambda d: d["sources"].append(dict(d["sources"][0])), "unique"),
    (lambda d: d["sources"][0].update(url="http://insecure.example/a"), "malformed"),
    (lambda d: d["sources"][0].update(url=None), "malformed"),
    (lambda d: d["sources"][0].update(kind="rumour"), "malformed"),
    (lambda d: d["sources"][0].update(opened="yes"), "malformed"),
    (lambda d: d.update(format="x"), "research-ledger"),
])
def test_the_check_refuses_unpaid_orphan_or_false_verified_entries(edit, needle):
    d = mut(edit)
    try:
        rl.check(d)
    except rl.LedgerError as e:
        assert needle in str(e) or needle == "back no claim"
    else:
        pytest.fail("accepted a bad ledger")


def test_verified_needs_an_opened_primary_source_or_two_opened_sources():
    d = mut(lambda d: (d["sources"][0].update(opened=True), d["claims"][0].update(status="verified")))
    assert rl.check(d)["verified"] == 1                                                              # S1 is primary-law-text and opened
    d = mut(lambda d: (d["sources"][4].update(opened=True), d["claims"][5].update(status="verified")))
    with pytest.raises(rl.LedgerError):
        rl.check(d)                                                                                  # one opened secondary source is not enough
    d = mut(lambda d: (d["sources"][4].update(opened=True), d["sources"][5].update(opened=True), d["claims"][5].update(status="verified", sources=["S5", "S6"])))
    assert rl.check(d)["verified"] == 1


def test_search_summary_may_have_no_url_but_nothing_else_may():
    s4 = next(s for s in LED["sources"] if s["id"] == "S4")
    assert s4["kind"] == "search-summary" and s4["url"] is None and "weak evidence" in s4["note"]


def test_cli(tmp_path):
    ok = subprocess.run([sys.executable, str(ROOT / "tools/research_ledger.py"), str(ROOT / "docs/research/dissection_law_ledger.json")], capture_output=True, text=True)
    assert ok.returncode == 0 and "[ledger] balanced: claims=8 sources=6 opened=0 verified=0 gaps=2" in ok.stdout
    bad = tmp_path / "b.json"
    bad.write_text(json.dumps(mut(lambda d: d["claims"][0].update(sources=[]))))
    r = subprocess.run([sys.executable, str(ROOT / "tools/research_ledger.py"), str(bad)], capture_output=True, text=True)
    assert r.returncode == 1 and "not paid for" in r.stderr
    assert subprocess.run([sys.executable, str(ROOT / "tools/research_ledger.py")], capture_output=True).returncode == 2
    bad.write_text("{not json")
    assert subprocess.run([sys.executable, str(ROOT / "tools/research_ledger.py"), str(bad)], capture_output=True).returncode == 1


def test_the_note_stores_nothing_about_the_persons_doctors_or_medication():
    note = (ROOT / "docs/research/dissection_burial_inheritance_note.md").read_text(encoding="utf-8")
    for bad in ("リスペリドン", "risperidone", "ADHD", "睡眠薬", "5人目", "scientolog", "エホバ", "Jehovah"):
        assert bad.lower() not in note.lower() and bad.lower() not in json.dumps(LED, ensure_ascii=False).lower()
    assert "nothing about them or about any medication is stored" in note
