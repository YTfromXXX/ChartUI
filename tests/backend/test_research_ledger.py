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


def src(d, i):
    return next(s for s in d["sources"] if s["id"] == i)


def clm(d, i):
    return next(c for c in d["claims"] if c["id"] == i)


def test_the_shipped_ledger_balances_and_only_statute_backed_claims_are_verified():
    b = rl.check(LED)
    assert b == {"claims": 13, "sources": 7, "verified": 7, "gaps": 2, "opened": 1}
    verified = {c["id"] for c in LED["claims"] if c["status"] == "verified"}
    assert verified == {"C1", "C2", "C9", "C10", "C11", "C12", "C13"} and all("S7" in clm(LED, i)["sources"] for i in verified)
    assert src(LED, "S7")["opened"] is True and src(LED, "S7")["kind"] == "primary-law-text" and all(not src(LED, x)["opened"] for x in ("S1", "S2", "S3", "S4", "S5", "S6"))
    assert "does not itself mark a 'day'" in LED["answerSoFar"]


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["claims"][0].update(sources=[]), "not paid for"),
    (lambda d: d["claims"][0].update(sources=["S99"]), "not paid for"),
    (lambda d: d.update(claims=[c for c in d["claims"] if c["id"] not in ("C7", "C8")]), "back no claim"),          # S6 is then cited by nobody
    (lambda d: d["sources"].append({"id": "S7", "title": "x", "url": "https://example.org/a", "kind": "secondary", "opened": False, "note": "n"}), "back no claim"),
    (lambda d: clm(d, "C3").update(status="verified"), "without an opened"),
    (lambda d: clm(d, "C6").update(sources=["S5", "S6"]), "single-source"),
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
    d = mut(lambda d: src(d, "S7").update(opened=False))
    with pytest.raises(rl.LedgerError):
        rl.check(d)                                                                                  # the statute claims fall back to unverified if the statute was not opened
    d = mut(lambda d: (src(d, "S5").update(opened=True), clm(d, "C6").update(status="verified")))
    with pytest.raises(rl.LedgerError):
        rl.check(d)                                                                                  # one opened secondary source is not enough
    d = mut(lambda d: (src(d, "S5").update(opened=True), src(d, "S6").update(opened=True), clm(d, "C6").update(status="verified", sources=["S5", "S6"])))
    assert rl.check(d)["verified"] == 8 and rl.check(d)["opened"] == 3


def test_search_summary_may_have_no_url_but_nothing_else_may():
    s4 = next(s for s in LED["sources"] if s["id"] == "S4")
    assert s4["kind"] == "search-summary" and s4["url"] is None and "weak evidence" in s4["note"]


def test_cli(tmp_path):
    ok = subprocess.run([sys.executable, str(ROOT / "tools/research_ledger.py"), str(ROOT / "docs/research/dissection_law_ledger.json")], capture_output=True, text=True)
    assert ok.returncode == 0 and "[ledger] balanced: claims=13 sources=7 opened=1 verified=7 gaps=2" in ok.stdout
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


# ---- the statute text -------------------------------------------------------------------------------------------------------------
egov_spec = importlib.util.spec_from_file_location("egov", ROOT / "tools/egov_law_text.py")
egov = importlib.util.module_from_spec(egov_spec)
egov_spec.loader.exec_module(egov)
TEXT = (ROOT / "docs/research/shitai_kaibo_hozonho_text.md").read_text(encoding="utf-8")
XML = b"""<?xml version="1.0" encoding="UTF-8"?><DataRoot><Result><Code>0</Code><Message></Message></Result><ApplData><LawFullText><Law><LawNum>test</LawNum><LawBody><LawTitle>Test Act</LawTitle>
<MainProvision><Article Num="1"><ArticleCaption>(Purpose)</ArticleCaption><ArticleTitle>x</ArticleTitle><Paragraph Num="1"><ParagraphSentence><Sentence>First.</Sentence></ParagraphSentence></Paragraph></Article>
<Article Num="2"><Paragraph Num="1"><ParagraphSentence><Sentence>Two a.</Sentence></ParagraphSentence><Item Num="1"><ItemSentence><Sentence>item one</Sentence></ItemSentence></Item></Paragraph><Paragraph Num="2"><ParagraphSentence><Sentence>Two b.</Sentence></ParagraphSentence></Paragraph></Article>
</MainProvision></LawBody></Law></LawFullText></ApplData></DataRoot>"""


def test_the_statute_text_quotes_the_articles_the_ledger_relies_on_and_its_hash_matches_the_ledger():
    for needle in ("# 死体解剖保存法 (昭和二十四年法律第二百四号)", "保健所長の許可を受けなければならない", "その遺族の承諾を受けなければならない", "死亡確認後三十日を経過しても、なおその死体について引取者のない場合",
                   "死者の相続人その他死者と相当の関係のある引取者から引渡の要求があつたときは", "特に礼意を失わないように注意しなければならない", "六月以下の拘禁刑又は三万円以下の罰金に処する",
                   "墓地、埋葬等に関する法律（昭和二十三年法律第四十八号）第五条第一項", "二万円以下の罰金に処する"):
        assert needle in TEXT, needle
    h = [l for l in TEXT.splitlines() if "sha256 of the XML bytes" in l][0].split("`")[1]
    assert len(h) == 64 and h in src(LED, "S7")["note"]
    assert "Supplementary provisions" in TEXT and "enforcement date" in TEXT and TEXT.count("\n## 第") == 22


def test_egov_tool_extracts_verbatim_articles_and_refuses_hostile_xml():
    md, digest = egov.to_markdown(XML, "https://laws.e-gov.go.jp/api/1/lawdata/X", "2026-12-31")
    assert "# Test Act (test)" in md and "## 第1条 (Purpose)" in md and "First." in md and "## 第2条" in md and "1　Two a." in md and "　　1　item one" in md and "2　Two b." in md
    assert digest == __import__("hashlib").sha256(XML).hexdigest() and digest in md
    for bad in (XML.replace(b"<DataRoot>", b'<!DOCTYPE x [<!ENTITY a "b">]><DataRoot>'), XML.replace(b"<Code>0</Code>", b"<Code>1</Code>"), b"<not xml", b"<DataRoot/>", b"x" * 2_000_001,
                XML.replace(b"<?xml", b'<?xml-stylesheet href="x"?><?xml', 1)):
        with pytest.raises(egov.LawError):
            egov.to_markdown(bad, "u", "d")


def test_egov_tool_cli(tmp_path):
    f = tmp_path / "t.xml"
    f.write_bytes(XML)
    r = subprocess.run([sys.executable, str(ROOT / "tools/egov_law_text.py"), str(f), "--url", "https://laws.e-gov.go.jp/api/1/lawdata/X", "--fetched", "2026-12-31"], capture_output=True, text=True)
    assert r.returncode == 0 and "Test Act" in r.stdout and "[law] sha256=" in r.stderr
    f.write_bytes(b"<broken")
    assert subprocess.run([sys.executable, str(ROOT / "tools/egov_law_text.py"), str(f), "--url", "u", "--fetched", "d"], capture_output=True).returncode == 1
