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


def _load(rel, name):
    sp = importlib.util.spec_from_file_location(name, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


mp, cb = _load("deck/music_personas.py", "music_personas"), _load("deck/card_ballots.py", "card_ballots")
S = json.loads((NS / "play/music_personas.json").read_text(encoding="utf-8"))
HTML = (NS / "play/music_personas.html").read_text(encoding="utf-8")
CH7 = json.loads((NS / "play/ch7_api_plan.json").read_text(encoding="utf-8"))


def test_spec_and_page_are_valid_current_deterministic_and_self_contained():
    assert mp.check(S, HTML) is True and HTML == mp.build_html() == mp.build_html() and len(HTML) < 40000


def test_the_four_requested_instruments_come_first_then_the_piano_and_each_has_a_persona_type_a_costume_and_a_short_line():
    assert [(p["instrument"], p["genre"]) for p in S["personas"]][:4] == [("ギター", "ロック"), ("マイク", "ヒップホップ"), ("二胡", "劇の音楽"), ("オカリナ", "アニメ・ファンタジー")] and S["personas"][4]["instrument"] == "ピアノ"
    assert all(p["type"] and p["tone"] and p["costume"] and 1 <= len(p["sample_line"]) <= 60 and p["drawn_by"] == "code" for p in S["personas"])
    assert S["offered_to"] == "all five gems" and S["default_wearer"] == "red" and [g["id"] for g in S["gems"]] == ["red", "blue", "green", "yellow", "purple"]


def test_the_llm_pairing_uses_the_five_chapter_7_entrances_once_each_and_is_arbitrary_with_no_key_and_no_model_claim():
    names = {a["name"] for a in CH7["apis"].values() if a["kind"] == "llm"}
    assert {l["name"] for l in S["llm_entrances"]} == names and [l["id"] for l in S["llm_entrances"]] == ["openai", "anthropic", "gemini", "mistral", "hf"]
    assert sorted(p["llm_pair"] for p in S["personas"]) == sorted(l["id"] for l in S["llm_entrances"])
    assert S["pairing"] == {"arbitrary": True, "claims_about_models": False, "owner_can_reassign": True, "note": S["pairing"]["note"]}
    assert all(l["auth"] == "user-held (not connected, no key here)" for l in S["llm_entrances"]) and "no claim about any model" in S["note"]
    blob = json.dumps(S, ensure_ascii=False)
    for w in ("最強", "より賢い", "より高性能", "一番優れ", "sk-", "@"):
        assert w not in blob, w
    assert not re.search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', HTML) and "鍵は入力せず、どこにも接続しません" in HTML


def test_no_network_storage_or_unsafe_dom_and_the_policy_is_pinned():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "sendBeacon", "indexedDB", "setTimeout", "setInterval"):
        assert bad not in js, bad
    assert "default-src 'none'" in HTML and "form-action 'none'" in HTML and "href=" not in HTML and "<image" not in HTML


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_every_gem_and_instrument_draws_and_the_card_and_llm_pairing_follow():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:460,height:1000}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');const out=[];
for(const g of ['red','blue','green','yellow','purple'])for(const i of ['guitar','mic','erhu','ocarina','piano']){await p.check('input[value='+g+']');await p.check('input[value='+i+']');out.push(await p.evaluate(()=>({g:document.querySelector('#fig g').getAttribute('data-gem'),p:document.querySelector('#fig g').getAttribute('data-persona'),n:document.querySelector('#fig g').children.length,llm:document.getElementById('llm').value,card:document.getElementById('card').textContent})));}
await p.selectOption('#llm','openai');const last=await p.evaluate(()=>document.getElementById('card').textContent);
console.log(JSON.stringify({e,f,out,last}));await b.close();})()""" % str(NS / "play/music_personas.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=240, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and len(o["out"]) == 25 and all(x["n"] >= 6 for x in o["out"])
    pair = {p["id"]: p["llm_pair"] for p in S["personas"]}
    for x in o["out"]:
        assert x["llm"] == pair[x["p"]] and "接続しません" in x["card"]
    assert "OpenAI API" in o["last"] and "。」。" not in o["last"]


def test_card_ballots_tie_the_two_pasted_cards_to_the_exam_and_the_polls_with_three_items_each():
    B = cb.load()
    ex = json.loads((NS / "play/wig_exam.json").read_text(encoding="utf-8"))
    po = json.loads((NS / "play/purple_polls.json").read_text(encoding="utf-8"))
    me = json.loads((NS / "play/botanical_menu.json").read_text(encoding="utf-8"))
    assert cb.check(B, ex, po, S, me) is True
    assert [x["card"] for x in B["ballots"]] == ["S1", "C1"] and all(len(x["items"]) == 3 and x["card_picture_stored"] is False for x in B["ballots"])
    assert not list((NS / "play").glob("*.webp")) and not [q for q in (NS / "play").glob("*.png") if q.name not in ("shop_window_art.png", "gemred_portrait.png")] and not list((NS / "play").glob("*.jpg"))
    assert "意味が違えば直す" in B["reading_note"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s.update(offered_to="red only"), "all five gems"), (lambda s: s["personas"].pop(), "guitar, microphone"), (lambda s: s["personas"][0].update(llm_pair="mistral"), "paired once"),
    (lambda s: s["pairing"].update(claims_about_models=True), "paired once"), (lambda s: s["pairing"].update(owner_can_reassign=False), "paired once"), (lambda s: s["llm_entrances"][0].update(auth="key"), "user-held"),
    (lambda s: s["personas"][1].update(sample_line="あ" * 61), "matches the page|short"), (lambda s: s["personas"][1].update(tone="違う"), "matches the page"), (lambda s: s["personas"][2].update(drawn_by="photo"), "matches the page"),
    (lambda s: s["guards"].pop(), "seven guards"), (lambda s: s.update(note="personas"), "must state"), (lambda s: s["personas"][0].update(type="最強の相棒"), "banned|matches"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        mp.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace('<select id="llm">', '<input type="text"><select id="llm">'), "text input|pins"), (lambda h: h.replace("</script>", "localStorage.x=1</script>"), "pins|forbidden"),
    (lambda h: h.replace("鍵は入力せず、どこにも接続しません", ""), "pins|demo"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        mp.check(S, mut(HTML))
