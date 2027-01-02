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
_s = importlib.util.spec_from_file_location("purple_polls", NS / "deck/purple_polls.py")
pp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pp)
S = json.loads((NS / "play/purple_polls.json").read_text(encoding="utf-8"))
HTML = (NS / "play/purple_polls.html").read_text(encoding="utf-8")


def test_spec_and_page_are_valid_current_deterministic_and_self_contained():
    assert pp.check(S, HTML) is True and HTML == pp.build_html() == pp.build_html() and len(HTML) < 40000
    assert S["keeper"] == "gemPurple" and S["adult_only"] is True and S["store_theme"]["real_brand"] is False


def test_only_adult_age_bands_an_option_not_to_say_closed_lists_and_no_text_input():
    assert S["age_bands"] == ["20代", "30代", "40代", "50代", "60代以上", "答えたくない"] and not any("10代" in a for a in S["age_bands"])
    assert [p["max"] for p in S["polls"]] == [3, 3, 1] and [len(p["options"]) for p in S["polls"]] == [10, 10, 5]
    assert not __import__("re").search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', HTML) and "<textarea" not in HTML and "<form" not in HTML
    assert "成人の自己申告" in HTML and "保存も送信もしません" in HTML and "ヴィレッジヴァンガード" not in HTML and "ヴィレッジヴァンガード" not in json.dumps(S, ensure_ascii=False)
    assert S["data"] == {"stored": False, "sent": False, "free_text": False, "personal_fields": ["age band (self-declared, adult)"], "note": S["data"]["note"]}


def test_pluggable_formats_two_implemented_and_ranking_reserved():
    assert [(f["id"], f["implemented"]) for f in S["formats_pluggable"]] == [("pick_up_to_3", True), ("pick_one", True), ("rank_3", False)]
    assert [p["format"] for p in S["polls"]] == ["pick_up_to_3", "pick_up_to_3", "pick_one"]
    assert S["polls"][2]["options"] == ["ギター", "マイク", "二胡", "オカリナ", "ピアノ"]
    pers = json.loads((NS / "play/music_personas.json").read_text(encoding="utf-8"))
    assert [p["instrument"] for p in pers["personas"]] == S["polls"][2]["options"]


def test_no_network_storage_timer_or_unsafe_dom_and_the_policy_is_pinned():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "sendBeacon", "indexedDB", "setTimeout", "setInterval"):
        assert bad not in js, bad
    assert "default-src 'none'" in HTML and "form-action 'none'" in HTML and "href=" not in HTML


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_tally_logic_counts_by_age_band_and_refuses_bad_votes():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    code = js.split("/*tally-begin*/")[1].split("/*tally-end*/")[0]
    prog = code + """
var t=newTally();addVote(t,'30代',{games:['パズル','リズム'],music:['ジャズ(ピアノ)'],instrument:['二胡']});addVote(t,'30代',{games:['パズル'],music:[],instrument:[]});addVote(t,'答えたくない',{games:['レース'],music:['クラシック'],instrument:['ピアノ']});
var bad=[];[['10代',{}],['30代',{games:['パズル','リズム','レース','スポーツ']}],['30代',{games:['パズル','パズル']}],['30代',{games:['存在しない']}]].forEach(function(x){try{addVote(t,x[0],x[1]);bad.push('no');}catch(e){bad.push('threw');}});
console.log(JSON.stringify({n:t.n,puzzle:total(t,'games','パズル'),puzzle30:t.games['パズル']['30代'],race:total(t,'games','レース'),erhu:total(t,'instrument','二胡'),bad:bad}));"""
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == {"n": 3, "puzzle": 2, "puzzle30": 2, "race": 1, "erhu": 1, "bad": ["threw"] * 4}


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_three_picks_at_most_a_vote_counts_and_reset_clears_with_no_errors_and_no_requests():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:620,height:1100}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');await p.click('#vote');const m0=await p.innerText('#msg');await p.check('input[name=age][value="30代"]');
for(const g of ['パズル','リズム','レース'])await p.locator('input[name=games][value="'+g+'"]').check();
const dis=await p.evaluate(()=>[...document.querySelectorAll('input[name=games]')].filter(x=>x.disabled).length);await p.locator('input[name=games][value="レース"]').uncheck();const dis2=await p.evaluate(()=>[...document.querySelectorAll('input[name=games]')].filter(x=>x.disabled).length);
await p.locator('input[name=games][value="レース"]').check();await p.check('input[name=instrument][value="二胡"]');await p.click('#vote');
const head=await p.innerText('#out p');const row=await p.evaluate(()=>[...document.querySelectorAll('#out tr')].filter(r=>r.firstChild.textContent==='パズル')[0].innerText);await p.click('#reset');const head2=await p.innerText('#out p');
console.log(JSON.stringify({e,f,m0,dis,dis2,head,row,head2}));await b.close();})()""" % str(NS / "play/purple_polls.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and "年代を選んでください" in o["m0"] and o["dis"] == 7 and o["dis2"] == 0 and "1 票" in o["head"] and o["row"].split("\t")[:2] == ["パズル", "1"] and "0 票" in o["head2"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s.update(adult_only=False), "adults only"), (lambda s: s["age_bands"].append("10代"), "adult age bands"), (lambda s: s["polls"][0].update(max=5), "three closed-list polls"),
    (lambda s: s["polls"][0]["options"].pop(), "three closed-list polls"), (lambda s: s["formats_pluggable"][2].update(implemented=True), "pluggable"), (lambda s: s["data"].update(stored=True), "nothing is stored"),
    (lambda s: s["data"].update(free_text=True), "nothing is stored"), (lambda s: s["data"]["personal_fields"].append("name"), "nothing is stored"), (lambda s: s["store_theme"].update(real_brand=True), "generic store theme"),
    (lambda s: s["guards"].pop(), "seven guards"), (lambda s: s.update(note="polls"), "must state"), (lambda s: s["store_theme"].update(mood="ヴィレッジヴァンガード風"), "banned"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pp.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace('<button id="vote"', '<input type="text" id="n"><button id="vote"'), "text input|pins"), (lambda h: h.replace("</script>", "fetch('x')</script>"), "pins|forbidden"),
    (lambda h: h.replace("保存も送信もしません", ""), "pins|demo"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pins"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pp.check(S, mut(HTML))
