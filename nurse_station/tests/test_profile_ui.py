import copy
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("profile_ui", NS / "deck/profile_ui.py")
pu = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pu)
S = json.loads((NS / "play/instructor_profiles.json").read_text(encoding="utf-8"))
HTML = (NS / "play/profile_shop_ui.html").read_text(encoding="utf-8")
L = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_spec_and_page_are_valid_current_deterministic_and_script_free():
    assert pu.check(S, HTML, L) is True and HTML == pu.build_html(S) == pu.build_html(S) and len(HTML) < 40000
    assert "<script" not in HTML and "script-src" not in HTML and "default-src 'none'" in HTML and "form-action 'none'" in HTML
    assert [h for h in re.findall(r'href="([^"]*)"', HTML) if not h.startswith("#")] == ["botanical_menu.html"] and (NS / "play/botanical_menu.html").exists()


def test_six_invented_instructors_and_two_courses_of_38_hours_no_real_name_in_them_or_in_the_page():
    assert [i["id"] for i in S["instructors"]] == ["i1", "i2", "i3", "i4", "i5", "i6"] and S["instructors"] == pu.INSTRUCTORS and sum(S["hours"].values()) == 38
    blob = json.dumps(S["instructors"], ensure_ascii=False)
    for w in pu.REAL_WORDS:
        assert w not in blob and w not in HTML, w
    assert "偶然の一致があっても実在の人物ではありません" in HTML and "資格や認定ではありません" in HTML and "架空の人物" in HTML
    assert all(len(i["career"]) <= 60 and len(i["style"]) <= 60 and len(i["teaches"]) == 3 for i in S["instructors"])


def test_the_real_profile_is_a_reference_only_not_an_instructor_not_endorsed_not_shown_and_its_claims_are_reported():
    r = S["references"][0]
    assert r["name"] == "植村隆博(故人)" and r["kind"] == "real, deceased, reference only" and r["is_instructor"] is False and r["endorses"] is False and r["claims"] == ["C99", "C100", "C101"]
    assert "関わっていない" in r["relation_to_this_project"] and "参考" in r["used_for"] and "亡くなった" in r["respect_note"]
    st = {c["id"]: c for c in L["claims"]}
    assert all(st[c]["status"] == "reported" and "NOT an instructor" in st[c]["caveat"] for c in r["claims"])
    assert st["C99"]["sources"] == ["S174", "S175", "S176"] and all(not s["opened"] for s in L["sources"] if s["id"] in ("S174", "S175", "S176", "S177", "S178"))
    assert "植村" not in HTML and "DADA" not in HTML and "実在の方の紹介文は、形式の参考としてだけ使い、講師には含めていません" in HTML


def test_the_named_shop_page_was_not_opened_so_nothing_of_it_is_reproduced_and_the_principles_are_general():
    rs = S["reference_site"]
    assert rs["opened"] is False and rs["reproduced"] is False and rs["assets_used"] is False and "could not be opened" in rs["reason"] + S["note"]
    assert "shashasha" not in HTML and "Ninagawa" not in HTML and "蜷川" not in HTML and len(S["principles"]) == 8 and len(S["components"]) == 6
    assert "<img" not in HTML and "https://" not in HTML and "data:image" not in HTML


def test_text_contrast_is_at_least_4_5_and_the_stored_table_matches_the_computation():
    table = [{"fg": a, "bg": b, "ratio": round(pu.contrast(pu.TOKENS[a], pu.TOKENS[b]), 2)} for a, b in pu.TEXT_PAIRS]
    assert S["contrast"] == table and all(t["ratio"] >= 4.5 for t in table) and min(t["ratio"] for t in table) > 6
    assert round(pu.contrast("#000000", "#ffffff"), 1) == 21.0 and round(pu.contrast("#777777", "#ffffff"), 2) < 4.5 and pu.contrast("#1f1b2e", "#f7f4ef") == pu.contrast("#f7f4ef", "#1f1b2e")


def test_motion_is_slow_and_stops_under_reduced_motion_and_focus_is_visible():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert "transition:transform .4s ease" in css and "prefers-reduced-motion:reduce" in css and ".card .art{transition:none}" in css and "outline:3px solid" in css and "@keyframes" not in css and "animation" not in css


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_each_card_opens_its_own_profile_only_and_nothing_loads_from_outside():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:900}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');const out=[];for(const id of ['i1','i2','i3','i4','i5','i6']){await p.click('a[href="#'+id+'"]');out.push(await p.evaluate(()=>[...document.querySelectorAll('.profile')].map(s=>getComputedStyle(s).display==='block'?s.id:null).filter(Boolean)));}
const cards=await p.locator('a.card svg').count();const wide=await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth);await p.setViewportSize({width:390,height:800});const narrow=await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth);
console.log(JSON.stringify({e,f,out,cards,wide,narrow}));await b.close();})()""" % str(NS / "play/profile_shop_ui.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and o["out"] == [["i%d" % k] for k in range(1, 7)] and o["cards"] == 6 and o["wide"] and o["narrow"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["instructors"][0].update(name="植村 凪"), "as built|real name"), (lambda s: s["instructors"].pop(), "six invented"), (lambda s: s["hours"].update(stylist_test_course=30), "38 hours"),
    (lambda s: s["references"][0].update(is_instructor=True), "one real reference"), (lambda s: s["references"][0].update(endorses=True), "one real reference"), (lambda s: s["references"][0].update(claims=["C99"]), "one real reference"),
    (lambda s: s["references"][0].update(relation_to_this_project="この講座の講師"), "named once"), (lambda s: s["tokens"].update(muted="#aaaaaa"), "tokens as built"),
    (lambda s: s["contrast"][0].update(ratio=1.0), "contrast table"), (lambda s: s["reference_site"].update(opened=True), "was not opened"), (lambda s: s["reference_site"].update(reproduced=True), "was not opened"),
    (lambda s: s["principles"].pop(), "eight principles"), (lambda s: s["guards"].pop(), "eight principles|guards"), (lambda s: s.update(note="ui"), "must state"), (lambda s: s["ui"].update(hero_text="今すぐ見てください"), "banned"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pu.check(s, HTML, L)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>1</script></body>"), "no script"), (lambda h: h.replace("</body>", '<img src="x"></body>'), "only anchors|no image"), (lambda h: h.replace("</body>", "植村</body>"), "real name"),
    (lambda h: h.replace('href="botanical_menu.html"', 'href="https://example.com"'), "only anchors|external"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"),
    (lambda h: h.replace("資格や認定ではありません", "資格です"), "says it is a demo"), (lambda h: h.replace('id="i3"', 'id="zz"'), "every anchor|six cards"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pu.check(S, mut(HTML), L)
