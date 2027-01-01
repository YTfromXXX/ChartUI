import copy
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("purple_monitor", NS / "deck/purple_monitor.py")
pm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(pm)
S = json.loads((NS / "play/purple_back_monitor.json").read_text(encoding="utf-8"))
HTML = (NS / "play/purple_back_monitor.html").read_text(encoding="utf-8")


def test_spec_and_drawing_are_valid_and_the_html_is_current_and_deterministic():
    assert pm.check_spec(S, HTML) is True
    assert HTML == pm.build_html() == pm.build_html()
    assert len(HTML) < 60000


def test_the_drawing_has_24_vertebrae_five_skull_like_arch_pairs_and_eight_motifs():
    svg = pm.build_svg()
    assert svg.count('rx="') >= 24 and len(re.findall(r'class="motif m\d"', svg)) == 8
    assert svg.count("<polygon") >= 10 + 9 * 2 * 0                       # five arches x two sides = ten skull-like polygons (plus tiger stripes)
    skulls = re.findall(r'<polygon points="[^"]+" fill="#2a2350"', svg)
    assert len(skulls) == 10
    assert [m for m in re.findall(r'data-motif="(\w+)"', svg)] == pm.MOTIFS == S["layers"][3]["names"]


def test_the_loop_is_slow_flash_free_endless_and_can_be_stopped_with_reduced_motion_respected():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    assert "animation:fade 80s linear infinite" in css and "@keyframes fade{0%{opacity:0}3%{opacity:1}10%{opacity:1}13%{opacity:0}100%{opacity:0}}" in css
    slot, ramp = pm.LOOP_S * 0.125, pm.LOOP_S * 0.03
    assert slot == pm.SLOT_S == S["loop"]["slot_seconds"] and ramp >= 2 and S["loop"]["flashes_per_second"] == 0 and S["loop"]["endless"]
    assert ".paused .motif{animation-play-state:paused}" in css and "prefers-reduced-motion:reduce" in css and ".m1{opacity:1}" in css
    delays = [int(x) for x in re.findall(r"\.m\d\{animation-delay:(\d+)s\}", css)]
    assert delays == [0, 10, 20, 30, 40, 50, 60, 70]


def test_the_page_is_self_contained_pinned_by_hashes_and_the_controls_do_only_what_they_say():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    assert "toggle('paused')" in js and "textContent" in js and "1200000" in js and "目を休めてもかまいません" in js
    for bad in ("innerHTML", "fetch(", "XMLHttpRequest", "localStorage", "eval(", "document.cookie", "new Function"):
        assert bad not in js, bad
    assert "default-src 'none'" in HTML and "form-action 'none'" in HTML and "<image" not in HTML and "<canvas" not in HTML
    assert "blocking" in S["controls"] and S["controls"]["blocking"] is False and S["controls"]["soft_rest_minutes"] == 20


def test_fiction_no_gore_no_nudity_no_scan_no_reproduction_and_unity_is_design_only():
    assert "no real person's back" in S["note"] and "no scan" in S["note"] and "not a reproduction" in S["note"] and "no gore, no nudity" in S["note"]
    u = S["unity"]
    assert u["status"] == "設計のみ" and u["budget_provisional"] is True and not u["network"] and not u["camera"] and not u["stores_data"]
    i = S["inspiration"]
    assert i["reproduces"] is False and i["traces"] is False and i["images_used"] is False
    blob = json.dumps({k: v for k, v in S.items() if k not in ("note", "guards", "inspiration")}, ensure_ascii=False)
    for w in ("血", "裸", "露出", "殺", "解剖", "今すぐ", "限定", "必ず"):
        assert w not in blob, w
    prof = json.loads((NS / "play/gem_purple_profile.json").read_text(encoding="utf-8"))
    assert prof["fictional"] is True and "顔は描かない" in prof["look"]["note"]


def _ripple_js():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    return js.split("/*ripple-begin*/")[1].split("/*ripple-end*/")[0]


def _node():
    import shutil
    return shutil.which("node")


@pytest.mark.skipif(_node() is None, reason="node is not installed")
def test_the_ripple_in_the_page_equals_the_reference_function_in_python():
    import subprocess
    pu = importlib.util.module_from_spec(importlib.util.spec_from_file_location("purple_unity", NS / "deck/purple_unity.py"))
    pu.__spec__.loader.exec_module(pu)
    pts = [(d, a) for d in (0, 0.03, 0.05, 0.1, 0.2, 0.35) for a in (-0.5, 0, 0.2, 0.5, 1.0, 1.5, 2.0, 2.9, 3.0, 3.5)]
    code = _ripple_js() + "\nconst pts=%s;console.log(JSON.stringify(pts.map(p=>[ripple(p[0],p[1]),tint(p[1])])));" % json.dumps(pts)
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    for (d, a), (ro, rt) in zip(pts, json.loads(r.stdout)):
        assert abs(ro - pu.ripple_offset(d, a)) < 1e-12 and abs(rt - pu.tint(a)) < 1e-12


def test_the_page_touch_code_moves_lines_only_ignores_quick_or_paused_touches_and_stores_and_sends_nothing():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    assert "svg.querySelectorAll('.col > *, .arc > *, .motif > *')" in js and "box.classList.contains('paused'))return" in js and "now-last<MI)return" in js
    assert "prefers-reduced-motion: reduce" in js and "tintEl.setAttribute('opacity'" in js and "isFinite(tx)" in js and "Math.min(1,Math.max(0," in js
    for bad in ("localStorage", "sessionStorage", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "innerHTML", "document.cookie", "indexedDB"):
        assert bad not in js, bad
    svg = pm.build_svg()
    assert svg.count('<g class="col">') == 1 and svg.count('<g class="arc">') == 1 and 'id="tint"' in svg and 'pointer-events="none"' in svg
    assert S["touch"]["same_as"] == "play/purple_unity_spec.json#touch" and S["touch"]["browser_preview"] is True


def _pw():
    import shutil
    import subprocess
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_a_touch_ripples_the_lines_not_the_silhouette_and_reduced_motion_uses_only_the_tint():
    import os
    import subprocess
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
async function run(reduced){const ctx=await b.newContext({viewport:{width:360,height:640},reducedMotion:reduced?'reduce':'no-preference'});const p=await ctx.newPage();const e=[];p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text())});
await p.goto('file://%s');const box=await p.locator('svg').boundingBox();
const cnt=()=>p.evaluate(()=>[...document.querySelectorAll('.col > *, .arc > *, .motif > *')].filter(x=>/translate/.test(x.getAttribute('transform')||'')).length);
await p.mouse.click(box.x+box.width*0.5,box.y+box.height*0.3);await p.waitForTimeout(800);
const moved=await cnt();const sil=await p.evaluate(()=>document.querySelector('svg > path').getAttribute('transform'));const tint=await p.evaluate(()=>+document.getElementById('tint').getAttribute('opacity'));
await p.waitForTimeout(3300);const after=await cnt();const tint2=await p.evaluate(()=>+document.getElementById('tint').getAttribute('opacity'));
await p.click('#pause');await p.mouse.click(box.x+box.width*0.5,box.y+box.height*0.5);await p.waitForTimeout(300);const paused=await cnt();
console.log(JSON.stringify({e,moved,sil,tint,after,tint2,paused}));await ctx.close();}
await run(false);await run(true);await b.close();})()""" % str(NS / "play/purple_back_monitor.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    a, b = [json.loads(x) for x in r.stdout.strip().splitlines()]
    assert a["e"] == [] and a["moved"] > 300 and a["sil"] is None and a["tint"] == 0 and a["after"] == 0 and a["tint2"] == 0 and a["paused"] == 0
    assert b["e"] == [] and b["moved"] == 0 and 0 < b["tint"] <= 0.1 and b["after"] == 0 and b["tint2"] == 0 and b["paused"] == 0


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["touch"].update(same_as="x"), "touch"), (lambda s: s["touch"].update(browser_preview=False), "touch"), (lambda s: s["touch"].update(note="肌が動く"), "touch"),
    (lambda s: s["layers"].pop(), "four layers"), (lambda s: s["layers"][1].update(count=12), "layer counts"), (lambda s: s["layers"][3]["names"].pop(), "layer counts"),
    (lambda s: s["loop"].update(flashes_per_second=3), "flash-free"), (lambda s: s["loop"].update(crossfade_seconds=0.2), "flash-free"), (lambda s: s["loop"].update(endless=False), "flash-free"),
    (lambda s: s["controls"].update(pause=False), "pause"), (lambda s: s["controls"].update(blocking=True), "pause"), (lambda s: s["controls"].update(soft_rest_minutes=0), "pause"),
    (lambda s: s["unity"].update(network=True), "unity"), (lambda s: s["unity"].update(camera=True), "unity"), (lambda s: s["unity"].update(status="完成"), "unity"), (lambda s: s["unity"].update(budget_provisional=False), "unity"),
    (lambda s: s["inspiration"].update(reproduces=True), "reproduces"), (lambda s: s["inspiration"].update(images_used=True), "reproduces"), (lambda s: s["guards"].pop(), "six guards"),
    (lambda s: s["layers"][0].update(what="血まみれの背中"), "banned"), (lambda s: s.update(note="monitor"), "must state"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pm.check_spec(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("prefers-reduced-motion", "x"), "reduced-motion"), (lambda h: h.replace('id="pause"', 'id="p"'), "pause button"), (lambda h: h.replace("</script>", "fetch('x')</script>"), "pins|forbidden"),
    (lambda h: h.replace("<style>", "<style>/*x*/"), "pins"), (lambda h: h.replace('class="motif m8"', 'class="motif"'), "eight motifs"), (lambda h: h.replace("</figure>", '<image href="x"/></figure>'), "forbidden"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pm.check_spec(S, mut(HTML))
