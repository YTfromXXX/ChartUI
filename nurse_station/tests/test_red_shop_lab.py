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
_s = importlib.util.spec_from_file_location("red_shop_lab", NS / "deck/red_shop_lab.py")
rl = importlib.util.module_from_spec(_s)
_s.loader.exec_module(rl)
S = json.loads((NS / "play/red_shop_lab.json").read_text(encoding="utf-8"))
HTML = (NS / "play/red_shop_lab.html").read_text(encoding="utf-8")
QUERIES = ["「空条徐倫」のようなお団子ヘアーに改造して", "POP PASS(AIウィッグ衣装付き)で、ツインお団子の赤いウィッグ", "流れるような青と水色の髪、大きく", "ツノのように高く立ち上がる緑、お団子を後ろに二つ", "お団子を耳のあたりに", "てっぺんにお団子を一つ、小さく",
           "団子ヘアで赤", "こんにちは", "", "あ" * 61, "ピンク、オレンジ、紫の順で", "『名前』風の髪を片側に流して、控えめに", "ふつうの髪", "ひとつ結びのお団子を後ろに、大きく立ち上がる赤"]


def test_spec_and_page_are_valid_current_deterministic_and_the_style_is_pinned_with_no_inline_style_attribute():
    assert rl.check(S, HTML) is True and HTML == rl.build_html(S) == rl.build_html(S) and len(HTML) < 45000
    assert 'style="' not in HTML and "style:" not in rl.JS and "default-src 'none'" in HTML and "form-action 'none'" in HTML
    assert len(re.findall(r'<input[^>]*type="text"', HTML)) == 1 and 'maxlength="60"' in HTML and "保存も送信もしません" in HTML


def test_the_persona_name_is_only_a_label_and_nothing_of_its_look_is_used():
    r = rl.parse("「空条徐倫」のようなお団子ヘアーに改造して")
    assert r == {"ok": True, "label": "空条徐倫", "changes": {"bun_count": 1, "bun_pos": "top"}, "ask": [], "likeness_used": False}
    r2 = rl.parse("「空条徐倫」のように")
    assert r2["ok"] is False and r2["label"] == "空条徐倫" and r2["changes"] == {} and "名前の見た目は、使いません" in r2["ask"][0] and r2["likeness_used"] is False
    assert S["search_rules"]["persona_name_is"] == "a label only" and S["search_rules"]["likeness_used"] is False and S["search_rules"]["character_assets_used"] is False
    assert all(rl.parse(q)["likeness_used"] is False for q in QUERIES)


def test_parser_reads_shape_bun_colour_and_size_and_unknown_terms_are_skipped():
    p = rl.parse
    assert p("POP PASS(AIウィッグ衣装付き)で、ツインお団子の赤いウィッグ")["changes"] == {"bun_count": 2, "bun_pos": "side", "hue1": 355}
    assert p("流れるような青と水色の髪、大きく")["changes"] == {"shape": 3, "hue1": 215, "hue3": 190, "size": 115}
    assert p("ツノのように高く立ち上がる緑、お団子を後ろに二つ")["changes"] == {"shape": 1, "bun_count": 2, "bun_pos": "back", "hue1": 140}
    assert p("お団子を耳のあたりに")["changes"] == {"bun_count": 1, "bun_pos": "side"} and p("てっぺんにお団子を一つ、小さく")["changes"] == {"bun_count": 1, "bun_pos": "top", "size": 85}
    assert p("ピンク、オレンジ、紫の順で")["changes"] == {"hue1": 335, "hue3": 25} and p("こんにちは")["ok"] is False and p("")["ask"] == ["ことばを入れてください"] and p("あ" * 61)["ask"] == ["60字までにしてください"]
    assert "POP PASS は、意味を決めず、読み飛ばす" == S["search_rules"]["unknown_term"] and p("POP PASS")["ok"] is False
    assert p("ＰＯＰ　お団子")["changes"] == {"bun_count": 1, "bun_pos": "top"}                       # full-width text is normalised


def test_apply_keeps_the_size_in_range_and_never_changes_what_the_query_did_not_say():
    st = dict(rl.DEFAULT_WIG)
    assert rl.apply(st, {"size": 115})["size"] == 115 and rl.apply(st, {"size": 500})["size"] == 130 and rl.apply(st, {"size": 1})["size"] == 70
    assert rl.apply(st, {"hue1": 215}) == {**st, "hue1": 215} and st == rl.DEFAULT_WIG


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_parser_in_the_page_equals_the_python_reference_on_every_query():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    code = js.split("/*parse-begin*/")[1].split("/*parse-end*/")[0]
    prog = code + "\nconst qs=%s;console.log(JSON.stringify(qs.map(q=>parse(q))));" % json.dumps(QUERIES, ensure_ascii=False)
    out = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [rl.parse(q) for q in QUERIES]
    prog2 = code + "\nconsole.log(JSON.stringify([apply(%s,{size:500}),apply(%s,{size:1}),apply(%s,{hue1:215})]));" % tuple([json.dumps(rl.DEFAULT_WIG)] * 3)
    out2 = subprocess.run(["node", "-e", prog2], capture_output=True, text=True, timeout=60)
    assert json.loads(out2.stdout) == [rl.apply(rl.DEFAULT_WIG, {"size": 500}), rl.apply(rl.DEFAULT_WIG, {"size": 1}), rl.apply(rl.DEFAULT_WIG, {"hue1": 215})]


def test_the_shop_interior_and_the_wig_are_code_drawn_faceless_with_two_base_forms_from_cards_1_and_3_read_in_words():
    assert S["interior"]["drawn_by"] == "code" and S["interior"]["people_shown"] is False and S["interior"]["photos_used"] is False and "<image" not in HTML and "<img" not in HTML and "data:image" not in HTML
    assert S["gemRed_wig"]["shape"] == 1 and {k: S["gemRed_wig"][k] for k in rl.DEFAULT_WIG} == rl.DEFAULT_WIG
    a, b = S["shapes"]
    assert (a["id"], a["direction"], b["id"], b["direction"]) == (1, "上へ", 3, "横へ") and a["source_picture_stored"] is False and b["copied"] is False and a["read_by"] == "Claude, in words"
    assert "third-party contest pictures" in S["note"] and "nothing teaches how to reproduce any of those works" in S["note"]
    assert not list((NS / "play").glob("*.webp")) and not list((NS / "play").glob("*.jpg")) and not [q for q in (NS / "play").glob("*.png") if q.name not in ("shop_window_art.png", "gemred_portrait.png")]
    for w in ("Regina", "レジーナ", "性的"):
        assert w not in HTML and w not in json.dumps({k: v for k, v in S.items() if k not in ("note", "guards")}, ensure_ascii=False)


def test_color_rules_directions_1_and_3_and_the_curriculum_is_20_hours_part_of_the_stylist_course_and_certifies_nothing():
    cr = S["color_rules"]
    assert (cr["direction_1"], cr["direction_3"], cr["max_colours"], cr["hue_range"]) == ("根もとから毛先へ", "左から右へ", 3, [0, 360])
    cur = S["curriculum"]
    assert cur["hours_total"] == 20 == sum(l["hours"] for l in cur["lessons"]) and [l["hours"] for l in cur["lessons"]] == [2, 3, 3, 3, 3, 2, 2, 2] and len(cur["lessons"]) == 8
    assert cur["parent_course"] == "stylist_test_course" and cur["qualification"] is False and cur["real_hair_chemistry"] is False and "20時間・仮・資格ではありません" in HTML
    plan = json.loads((NS / "play/sonnet_ios_plan.json").read_text(encoding="utf-8"))
    assert {c["id"]: c["hours"] for c in plan["courses"]["items"]}["stylist_test_course"] == 20
    assert "ペルソナ型の検索" in cur["lessons"][5]["practice"] or "検索" in cur["lessons"][5]["practice"]


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_the_scene_draws_the_search_changes_the_wig_and_no_policy_violation_or_request_occurs():
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:520,height:1500}});const e=[],f=[];
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://')&&!r.url().startsWith('data:'))f.push(r.url())});
await p.goto('file://%s');const st=()=>p.evaluate(()=>{const g=document.querySelector('#wig g');return {shape:g.dataset.shape,buns:g.dataset.buns,pos:g.dataset.pos,h1:g.dataset.hue1,h3:g.dataset.hue3,n:g.children.length,grad:document.querySelector('#g1 stop').getAttribute('stop-color'),tf:g.getAttribute('transform')};});
const out={};out.a=await st();await p.fill('#q','「空条徐倫」のようなお団子ヘアーに改造して、青と水色');await p.click('#go');out.say=await p.innerText('#say');out.b=await st();
await p.check('input[name=shape][value="3"]');out.c=await st();await p.check('input[name=bun][value="2"]');await p.selectOption('#pos','side');out.d=await st();
await p.fill('#q','こんにちは');await p.click('#go');out.ask=await p.innerText('#say');await p.click('#reset');out.e=await st();out.q=await p.inputValue('#q');
await p.fill('#q','「名前」のように、大きく');await p.click('#go');out.f=await st();out.errs=e;out.req=f;console.log(JSON.stringify(out));await b.close();})()""" % str(NS / "play/red_shop_lab.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["req"] == []                                     # the strict policy rejects any inline style: none occurs
    assert o["a"]["shape"] == "1" and o["a"]["buns"] == "0" and o["a"]["h1"] == "355" and "hsl(355" in o["a"]["grad"] and o["a"]["n"] > 5 and "translate(240 158) scale(1)" == o["a"]["tf"]
    assert "呼び名としてだけ使います" in o["say"] and (o["b"]["buns"], o["b"]["pos"], o["b"]["h1"], o["b"]["h3"]) == ("1", "top", "215", "190") and o["b"]["shape"] == "1"
    assert o["c"]["shape"] == "3" and (o["d"]["buns"], o["d"]["pos"]) == ("2", "side") and "名前の見た目は、使いません" in o["ask"]
    assert (o["e"]["shape"], o["e"]["buns"], o["e"]["h1"]) == ("1", "0", "355") and o["q"] == "" and "scale(1.15)" in o["f"]["tf"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["gemRed_wig"].update(shape=3), "default state"), (lambda s: s["shapes"].pop(), "two shapes"), (lambda s: s["shapes"][0].update(source_picture_stored=True), "two shapes"), (lambda s: s["shapes"][1].update(copied=True), "two shapes"),
    (lambda s: s["shapes"][0].update(direction="横へ"), "two shapes"), (lambda s: s["color_rules"].update(max_colours=5), "colour directions"), (lambda s: s["curriculum"].update(hours_total=38), "eight lessons"),
    (lambda s: s["curriculum"]["lessons"][0].update(hours=5), "eight lessons"), (lambda s: s["curriculum"].update(qualification=True), "eight lessons"), (lambda s: s["curriculum"].update(real_hair_chemistry=True), "eight lessons"),
    (lambda s: s["curriculum"]["lessons"][1].update(goal="あ" * 61), "short goals"), (lambda s: s["search_rules"].update(likeness_used=True), "labels only"), (lambda s: s["search_rules"].update(character_assets_used=True), "labels only"),
    (lambda s: s["search_rules"].update(stored=True), "labels only"), (lambda s: s["search_rules"]["gem_roles"].pop("purple"), "five gem roles"), (lambda s: s["search_rules"].update(unknown_term="POP PASS は特典"), "five gem roles"),
    (lambda s: s["examples"].update({QUERIES[0]: {"ok": True}}), "examples match"), (lambda s: s["guards"].pop(), "eight guards"), (lambda s: s.update(note="lab"), "must state"),
    (lambda s: s["interior"].update(note="レジーナの写真"), "banned"),
])
def test_spec_checker_rejects_unsafe_variants(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        rl.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace('maxlength="60"', 'maxlength="600"'), "one short text box"), (lambda h: h.replace("</fieldset>\n<p id=\"say\"", '<input type="text"></fieldset>\n<p id="say"'), "one short text box"),
    (lambda h: h.replace("</script>", "fetch('x')</script>"), "pins|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pins"), (lambda h: h.replace("保存も送信もしません", ""), "pins|stores nothing"),
    (lambda h: h.replace("</body>", '<a href="https://example.com">x</a></body>'), "forbidden|pins"),
])
def test_page_checker_rejects_unsafe_variants(mut, needle):
    with pytest.raises(ValueError, match=needle):
        rl.check(S, mut(HTML))
