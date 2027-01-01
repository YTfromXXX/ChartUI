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
_s = importlib.util.spec_from_file_location("botanical_shop", NS / "deck/botanical_shop.py")
bs = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bs)
S = json.loads((NS / "play/botanical_shop.json").read_text(encoding="utf-8"))
HTML = (NS / "play/botanical_shop.html").read_text(encoding="utf-8")


def test_spec_and_page_are_valid_current_deterministic_and_self_contained():
    assert bs.check_spec(S, HTML) is True
    assert HTML == bs.build_html() == bs.build_html() and len(HTML) < 40000
    assert S["keepers"] == {"gemPurple": "紫", "gemRed": "紅"} and [t["id"] for t in S["trees"]] == ["maple", "ginkgo", "pine"] and [v["id"] for v in S["vases"]] == bs.VASES
    assert S["adjust"]["hue"] == [0, 360] and "hsl('+hue+'" in HTML and 'id="hue" type="range" min="0" max="360"' in HTML


def test_it_is_a_demo_points_are_not_money_and_nothing_takes_personal_or_payment_data():
    assert "a DEMO" in S["note"] and "no real purchase or payment" in S["note"] and S["points"]["money"] is False and S["points"]["withdrawable"] is False
    assert "これはデモです。実際の購入も支払いもありません" in HTML and "出金不可" in HTML and "休んでもかまいません" in HTML
    assert not re.search(r'<input[^>]*type="(text|email|tel|password|number|search|url|file)"', HTML) and "<form" not in HTML and "<textarea" not in HTML
    for w in ("クレジットカード", "カード番号", "住所", "電話", "メール", "現金", "今すぐ", "限定", "残りわずか", "先着", "在庫", "期間限定"):
        assert w not in HTML, w
    fab = json.loads((NS / "play/fabrica_plan.json").read_text(encoding="utf-8"))
    assert fab["points"]["withdrawable"] is False and "fabrica_plan.json" in S["note"]


def test_no_network_storage_timer_or_unsafe_dom_in_the_page():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "eval(", "new Function", "sendBeacon", "indexedDB", "setInterval", "setTimeout"):
        assert bad not in js, bad
    assert "default-src 'none'" in HTML and "form-action 'none'" in HTML and "<image" not in HTML and "href=" not in HTML


def test_vases_are_imagined_styles_not_authentic_crafts_and_not_ranked():
    assert [v["country"] for v in S["vases"]] == ["日本", "中国", "イタリア", "トルコ", "エジプト"]
    assert all(v["label"].endswith("風") and "想像の形" in v["note"] for v in S["vases"])
    assert "imagined forms" in S["note"] and "not authentic" in S["note"] and any("not ranked" in g for g in S["guards"]) and "花瓶(各国の想像の形)" in HTML
    assert set(bs.FEES) == set(bs.VASES) and all(30 <= f <= 60 for f in bs.FEES.values())


def test_reference_price_function_and_the_examples_and_its_limits():
    assert bs.price(100, 3, "japan") == 50 + 20 + 30 + 40 == 140 and bs.price(60, 1, "egypt") == 50 + 12 + 10 + 35 == 107 and bs.price(140, 7, "turkey") == 50 + 28 + 70 + 55 == 203
    assert [e["points"] for e in S["examples"]] == [140, 107, 203]
    for bad in ((59, 3, "japan"), (141, 3, "japan"), (100, 0, "japan"), (100, 8, "japan"), (100, 3, "mars")):
        with pytest.raises(ValueError):
            bs.price(*bad)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_price_function_in_the_page_equals_the_python_reference():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    code = js.split("/*price-begin*/")[1].split("/*price-end*/")[0]
    grid = [(s, n, v) for s in (60, 75, 100, 123, 140) for n in range(1, 8) for v in bs.VASES]
    out = subprocess.run(["node", "-e", code + "\nconst g=%s;console.log(JSON.stringify(g.map(x=>price(x[0],x[1],x[2]))));" % json.dumps(grid)], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [bs.price(*g) for g in grid]
    bad = subprocess.run(["node", "-e", code + "\ntry{price(200,3,'japan');console.log('no')}catch(e){console.log('threw')}"], capture_output=True, text=True, timeout=60)
    assert bad.stdout.strip() == "threw"


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_trees_vases_colour_size_and_the_demo_memo_work_with_no_errors_and_no_requests():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:460,height:1100}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');const st=()=>p.evaluate(()=>({tree:document.getElementById('tree').getAttribute('data-tree'),n:document.getElementById('tree').children.length,tf:document.getElementById('tree').getAttribute('transform'),vase:document.getElementById('vase').getAttribute('data-vase'),stems:document.getElementById('flowers').querySelectorAll('g').length,fill:(document.getElementById('tree').querySelector('polygon,path[fill^=hsl],ellipse')||{getAttribute:()=>null}).getAttribute('fill'),hue:document.getElementById('hue').value}));
const out={};out.a=await st();
await p.check('input[value=ginkgo]');out.b=await st();await p.check('input[value=pine]');out.c=await st();
await p.check('input[value=maple]');await p.evaluate(()=>{const h=document.getElementById('hue');h.value=200;h.dispatchEvent(new Event('input'));const s=document.getElementById('size');s.value=60;s.dispatchEvent(new Event('input'));const t=document.getElementById('stems');t.value=7;t.dispatchEvent(new Event('input'));});out.d=await st();
const vs=[];for(const v of ['japan','china','italy','turkey','egypt']){await p.selectOption('#vasesel',v);vs.push((await st()).vase);}out.vs=vs;
await p.click('#order');out.memo=await p.innerText('#memo');out.say=await p.innerText('#say');out.e=e;out.f=f;console.log(JSON.stringify(out));await b.close();})()""" % str(NS / "play/botanical_shop.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["e"] == [] and o["f"] == [] and o["a"]["tree"] == "maple" and o["b"]["tree"] == "ginkgo" and o["c"]["tree"] == "pine" and o["a"]["stems"] == 3 and o["a"]["n"] > 20 and o["c"]["n"] > 10
    assert o["a"]["hue"] == "8" and o["b"]["hue"] == "48" and o["c"]["hue"] == "140"                       # each tree starts at its own colour, and the hue is free to move afterwards
    assert o["d"]["hue"] == "200" and "hsl(200" in o["d"]["fill"] and "scale(0.6)" in o["d"]["tf"] and o["d"]["stems"] == 7
    assert o["vs"] == ["japan", "china", "italy", "turkey", "egypt"]
    assert "注文メモ(デモ)" in o["memo"] and "もみじ" in o["memo"] and "合計 %d ポイント" % bs.price(60, 7, "egypt") in o["memo"] and "出金不可" in o["memo"] and "実際の購入や支払いはありません" in o["memo"]
    assert o["say"].startswith(("紫: ", "紅: "))


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s.update(fictional=False), "fiction"), (lambda s: s["keepers"].pop("gemRed"), "gemPurple and gemRed"), (lambda s: s["trees"].pop(), "three trees"), (lambda s: s["vases"][0].update(label="日本"), "style of"),
    (lambda s: s["vases"][1].update(note="本物の工芸"), "style of"), (lambda s: s["adjust"].update(hue=[0, 100]), "free colour"), (lambda s: s["points"].update(withdrawable=True), "points match"),
    (lambda s: s["points"].update(money=True), "points match"), (lambda s: s["points"]["vase_fee"].update(japan=999), "points match"), (lambda s: s["examples"][0].update(points=1), "examples"),
    (lambda s: s["guards"].pop(), "eight guards"), (lambda s: s["vases"][2].update(note="今すぐ買う。想像の形"), "banned"), (lambda s: s["adjust"].update(note="住所を入力"), "banned"), (lambda s: s.update(note="shop"), "must state"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        bs.check_spec(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace('<button id="order"', '<input type="text" id="name"><button id="order"'), "personal or payment|pins"), (lambda h: h.replace("</script>", "fetch('x')</script>"), "pins|forbidden"),
    (lambda h: h.replace("出金不可", "出金可"), "pins|demo"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pins"), (lambda h: h.replace("</figure>", '<image href="x"/></figure>'), "forbidden"),
    (lambda h: h.replace("これはデモです。実際の購入も支払いもありません", "どうぞ"), "demo|pins"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        bs.check_spec(S, mut(HTML))
