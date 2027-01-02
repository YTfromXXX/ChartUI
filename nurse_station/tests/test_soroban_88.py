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
_s = importlib.util.spec_from_file_location("soroban_88", NS / "deck/soroban_88.py")
sb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sb)
S = json.loads((NS / "play/soroban_88.json").read_text(encoding="utf-8"))
HTML = (NS / "play/soroban_88.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_spec_and_page_are_valid_current_and_claim_nothing_beyond_the_arithmetic():
    assert sb.check(S, HTML) is True and S == sb.build_spec() and HTML == sb.build_html()
    assert S["statuses"] == {"sound": False, "network": False, "physics_claimed": False, "learning_effect_claimed": False} and len(S["reading_of_the_text"]["not_derived"]) == 5
    assert re.findall(r'<input[^>]*type="([a-z]+)"', HTML) == ["range"] and "AudioContext" not in HTML and "比喩のままです" in HTML and "音は出ません" in HTML


def test_the_arithmetic_facts_in_the_text_hold():
    assert format(88, "07b") == "1011000" and hex(88) == "0x58" and 88 >> 3 == 11 == 0xB
    assert [format(n, "07b") for n in (72, 73, 74)] == ["1001000", "1001001", "1001010"] and {format(n, "07b")[:4] for n in range(72, 80)} == {"1001"} and 0b1001 == 9
    assert (8 * 9, 9 * 9, 9 * 9 + 7) == (72, 81, 88) and sb.info(88)["rows9"] == [9, 7] and sb.info(72)["rows9"] == [8, 0]
    assert (100 >> 4, 100 & 15) == (6, 4) and hex(100) == "0x64" and sb.info(100)["hex"] == [6, 4]
    assert {5 * u + l for u in range(3) for l in range(6)} == set(range(16)) and 16 * 16 == 256 == 2 ** 8                                   # a rod with two upper beads is one hexadecimal digit; two rods are the eight spins
    assert 3 + 7 * 12 + 1 == 88


def test_every_rod_value_round_trips_and_uses_only_the_beads_a_rod_has():
    for d in range(16):
        u, l = sb.rod(d)
        assert 5 * u + l == d and 0 <= u <= 2 and 0 <= l <= 5
    for n in range(101):
        i = sb.info(n)
        assert 16 * (5 * i["rods"][0][0] + i["rods"][0][1]) + 5 * i["rods"][1][0] + i["rods"][1][1] == n and int(i["bits7"], 2) == n and 9 * i["rows9"][0] + i["rows9"][1] == n
    with pytest.raises(ValueError):
        sb.info(101)
    with pytest.raises(ValueError):
        sb.info(-1)


def test_the_piano_mapping_is_right_and_the_staff_steps_match_known_notes():
    k = {n: sb.info(n) for n in range(0, 101)}
    assert k[1]["name"] == "A0" and k[1]["midi"] == 21 and k[88]["name"] == "C8" and k[88]["midi"] == 108 and k[40]["name"] == "C4" and k[40]["midi"] == 60 and k[49]["name"] == "A4" and k[49]["midi"] == 69
    assert k[0]["key"] is None and all(k[n]["key"] is None for n in range(89, 101)) and all(k[n]["key"] == n for n in range(1, 89))
    assert k[40]["clef"] == "treble" and k[40]["steps"] == -2 and k[39]["clef"] == "bass"
    assert k[44]["name"] == "E4" and k[44]["steps"] == 0 and k[44]["clef"] == "treble"                                         # E4 is the bottom line of the treble staff
    assert k[23]["name"] == "G2" and k[23]["steps"] == 0 and k[23]["clef"] == "bass"                                           # G2 is the bottom line of the bass staff
    assert [k[n]["sharp"] for n in (2, 3, 4)] == [True, False, False] and k[2]["name"] == "A♯0" and sum(1 for n in range(1, 89) if k[n]["sharp"]) == 36


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_arithmetic_in_the_page_equals_the_python_reference_for_every_number():
    jsx = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1).split("/*sor-begin*/")[1].split("/*sor-end*/")[0]
    r = subprocess.run(["node", "-e", jsx + "\nconsole.log(JSON.stringify(Array.from({length:101},(_,n)=>info(n))));"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [sb.info(n) for n in range(101)]
    bad = subprocess.run(["node", "-e", jsx + "\ntry{info(101);console.log('no')}catch(e){console.log('raised')}"], capture_output=True, text=True, timeout=60)
    assert bad.stdout.strip() == "raised"


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_the_slider_drives_the_rods_the_staff_and_the_knots_with_no_violation_or_request():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const e=[],f=[];const p=await b.newPage({viewport:{width:390,height:900}});
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://'))f.push(r.url())});
await p.goto('file://%s');const o={};const set=async(v)=>{await p.evaluate((v)=>{const r=document.getElementById('n');r.value=String(v);r.dispatchEvent(new Event('input'));},v);};
const read=async()=>({nv:await p.innerText('#nv'),bin:await p.innerText('#bin'),top:await p.innerText('#top'),rows:await p.innerText('#rows'),key:await p.innerText('#key'),filled:await p.evaluate(()=>[...document.querySelectorAll('#knots circle')].filter(c=>c.getAttribute('fill')==='#00195E').length),circles:await p.evaluate(()=>document.querySelectorAll('#knots circle').length),active:await p.evaluate(()=>document.querySelectorAll('#soroban circle[fill="#F58242"]').length+document.querySelectorAll('#soroban circle[fill="#7BBDFF"]').length),staffLabel:await p.evaluate(()=>document.querySelector('#staff svg').getAttribute('aria-label'))});
o.d88=await read();await set(73);o.d73=await read();await set(40);o.d40=await read();await set(0);o.d0=await read();await set(100);o.d100=await read();
o.over=await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1);o.errs=e;o.req=f;console.log(JSON.stringify(o));await b.close();})()""" % str(NS / "play/soroban_88.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["req"] == [] and o["over"] is True
    assert o["d88"]["nv"] == "88" and "1011000" in o["d88"]["bin"] and "0x58" in o["d88"]["bin"] and "1011 = 11(16進の B)" in o["d88"]["top"] and "9 行と、あまり 7 個" in o["d88"]["rows"] and "C8" in o["d88"]["key"] and o["d88"]["filled"] == 88 and o["d88"]["circles"] == 100 and "C8" in o["d88"]["staffLabel"]
    assert "1001001" in o["d73"]["bin"] and "1001 = 9" in o["d73"]["top"] and "8 行と、あまり 1 個" in o["d73"]["rows"] and o["d73"]["filled"] == 73 and "A6" in o["d73"]["key"]
    assert "C4" in o["d40"]["key"] and o["d40"]["filled"] == 40 and o["d0"]["filled"] == 0 and "なし(休符)" in o["d0"]["key"] and "休符" in o["d0"]["staffLabel"] and "休符" in o["d100"]["staffLabel"] and o["d100"]["filled"] == 100


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["statuses"].update(physics_claimed=True), "recomputed"), (lambda s: s["statuses"].update(learning_effect_claimed=True), "recomputed"), (lambda s: s["table_0_to_100"][88].update(hex=[0, 0]), "recomputed"),
    (lambda s: s["table_0_to_100"].pop(), "recomputed"), (lambda s: s.update(note="x"), "must state"), (lambda s: s.update(preview="今すぐ"), "banned"),
])
def test_spec_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        sb.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>fetch('x')</script></body>"), "pinned|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace("</main>", '<input type="text"></main>'), "exactly one range"),
    (lambda h: h.replace("音は出ません", ""), "no sound"), (lambda h: h.replace("比喩のままです", "式にしました"), "no sound"), (lambda h: h.replace("<main>", "<main><script>new AudioContext()</script>", 1), "pinned|forbidden"),
])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        sb.check(S, mut(HTML))


def test_the_paper_records_the_sketch_honestly():
    for need in ("## 12. そろばんと 88(比喩と、確かめた算術)", "88 = 0x58", "1001", "8 × 9", "2^8", "比喩のまま", "`play/soroban_88.json`"):
        assert need in PAPER
