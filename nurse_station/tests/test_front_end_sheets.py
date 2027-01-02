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
_s = importlib.util.spec_from_file_location("front_end_sheets", NS / "deck/front_end_sheets.py")
fe = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fe)
S = json.loads((NS / "play/front_end_sheets.json").read_text(encoding="utf-8"))
HTML = (NS / "play/front_end_sheets.html").read_text(encoding="utf-8")


def test_spec_and_page_are_valid_current_deterministic_with_the_colours_read_from_the_header_sheet():
    assert fe.check(S, HTML) is True and S == fe.build_spec() and HTML == fe.build_html(S) == fe.build_html(S)
    assert fe.PALETTE["navy"] == "#00195E" and fe.PALETTE["orange"] == "#F58242" and fe.PALETTE["sky"] == "#7BBDFF"
    assert 'style="' not in HTML and "<img" not in HTML and "<image" not in HTML and len(re.findall(r'type="text"', HTML)) == 1


def test_every_text_and_background_pair_reaches_4_5_and_the_ratios_are_computed():
    assert all(c["ratio"] >= 4.5 for c in S["contrast"]) and fe.contrast("#000000", "#FFFFFF") == 21.0 and fe.contrast("#FFFFFF", "#FFFFFF") == 1.0
    assert min(c["ratio"] for c in S["contrast"]) == 6.27                                                              # navy on orange is the tightest pair


def test_the_owners_sheets_are_neither_stored_nor_copied_and_nothing_is_fetched():
    o = S["owner_sheets"]
    assert o["header_sheet"]["stored"] is False and o["header_sheet"]["logo_image_used"] is False and o["loose_leaf_sheet"]["copied"] is False and o["loose_leaf_sheet"]["third_party_photo"] is True and o["loose_leaf_sheet"]["redrawn_in_code"] is True
    assert "(item):(value)" in " ".join(o["header_sheet"]["used"]) and HTML.count("(モード):(検索)") == 1 and "Sonnet Browser" in HTML
    for bad in ("fetch(", "XMLHttpRequest", "localStorage", "innerHTML", "https://", "<img"):
        assert bad not in HTML
    assert HTML.count("DEMO") >= 5 and "ネットからは、取っていません" in HTML and "娯楽で、助言ではありません" in HTML and HTML.count("休んでもかまいません") >= 4


def test_tarot_cards_are_recomputed_from_the_sixteen_card_files():
    cards = fe.cards()
    assert len(cards) == 16 and S["tarot"]["cards"] == cards and cards[0] == ["00000000", 0.9299]
    for i, (bits, p) in enumerate(cards):
        d = json.loads((NS / ("play/qcard12/qcard12_%02d.json" % i)).read_text(encoding="utf-8"))
        dist = d["simulated"]["spin_distribution_256"]
        assert round(max(dist), 4) == p and len(bits) == 8 and set(bits) <= {"0", "1"}
    assert S["castle"]["rules"] == "undecided, the owner's to give" and S["tarot"]["advice"] is False


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_screens_switch_tarot_picks_three_no_policy_violation_no_request_no_overflow():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const e=[],f=[];const p=await b.newPage({viewport:{width:390,height:900}});
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://'))f.push(r.url())});
const u='file://%s';const vis=async()=>p.evaluate(()=>[...document.querySelectorAll('main>section')].filter(s=>getComputedStyle(s).display!=='none').map(s=>s.id));
const o={};await p.goto(u);o.v0=await vis();await p.goto(u+'#news');o.v1=await vis();await p.goto(u+'#castle');o.v2=await vis();
await p.goto(u+'#tarot');o.pressed0=await p.evaluate(()=>document.querySelectorAll('#grid button[aria-pressed=true]').length);
for(const i of [2,6,11,14])await p.click('#grid button:nth-child('+i+')');o.pressed1=await p.evaluate(()=>document.querySelectorAll('#grid button[aria-pressed=true]').length);o.spread=await p.innerText('#spread');
await p.click('#grid button:nth-child(6)');o.pressed2=await p.evaluate(()=>document.querySelectorAll('#grid button[aria-pressed=true]').length);await p.click('#reset');o.pressed3=await p.evaluate(()=>document.querySelectorAll('#grid button[aria-pressed=true]').length);
await p.goto(u);await p.fill('#q','ことばのテスト');await p.click('#go');o.msg=await p.innerText('#msg');await p.fill('#q','');await p.click('#go');o.msg2=await p.innerText('#msg');
o.over=[];for(const h of ['','#news','#tarot','#castle']){await p.goto(u+h);o.over.push(await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1));}
o.errs=e;o.req=f;console.log(JSON.stringify(o));await b.close();})()""" % str(NS / "play/front_end_sheets.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["req"] == [] and o["over"] == [True, True, True, True]
    assert o["v0"] == ["search"] and o["v1"] == ["news"] and o["v2"] == ["castle"]
    assert (o["pressed0"], o["pressed1"], o["pressed2"], o["pressed3"]) == (0, 3, 2, 0)                              # a fourth pick is refused; deselecting frees a slot; reset clears
    assert "きっかけ: カード 01" in o["spread"] and "いま: カード 05" in o["spread"] and "つぎ: カード 10" in o["spread"]
    assert "この画面の中だけで使います" in o["msg"] and o["msg2"] == "ことばを入れてください。"


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["owner_sheets"]["header_sheet"].update(stored=True), "neither stored"), (lambda s: s["owner_sheets"]["loose_leaf_sheet"].update(redrawn_in_code=False), "neither stored"), (lambda s: s["owner_sheets"]["header_sheet"].update(logo_image_used=True), "neither stored"),
    (lambda s: s["contrast"][1].update(ratio=2.0), "contrast"), (lambda s: s["tarot"]["cards"].pop(), "tarot"), (lambda s: s["tarot"].update(advice=True), "tarot"), (lambda s: s["castle"].update(rules="Klondike"), "empty slots"),
    (lambda s: s.update(note="x"), "must state"), (lambda s: s["demo_items"]["news"].append("今すぐ買う"), "banned"),
])
def test_spec_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        fe.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>fetch('x')</script></body>"), "pinned|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace('maxlength="60"', 'maxlength="60"><input type="text"'), "exactly one"),
    (lambda h: h.replace('href="#news"', 'href="https://example.com"', 1), "banned|forbidden|in-page"), (lambda h: h.replace("<nav", '<nav style="x"', 1), "exactly one"), (lambda h: h.replace('id="castle"', 'id="castel"', 1), "missing screen"),
])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        fe.check(S, mut(HTML))
