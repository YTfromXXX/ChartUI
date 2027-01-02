import copy
import importlib.util
import itertools
import json
import os
import pathlib
import re
import shutil
import subprocess
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(name):
    sp = importlib.util.spec_from_file_location(name, NS / ("deck/%s.py" % name))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


ps = _load("pedestal_soroban_page")
pp = ps.pp
ss, g = ps.ss, ps.g
S = json.loads((NS / "play/pedestal_soroban.json").read_text(encoding="utf-8"))
HTML = (NS / "play/pedestal_soroban.html").read_text(encoding="utf-8")
PLAY = (NS / "play/pedestal_play.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
STATES = [{"u": u, "l": l} for u in range(3) for l in range(6)]


def test_spec_and_page_are_valid_current_and_say_it_is_simulated_with_no_money():
    assert ps.check(S, HTML) is True and S == ps.build_spec() and HTML == ps.build_html()
    assert S["statuses"] == {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}
    assert "<input" not in HTML and "setTimeout" not in HTML and "<select id=\"a0\"" not in HTML and "Enter か Space" in HTML


def test_the_game_logic_block_is_identical_to_the_pedestal_play_page_so_the_earlier_parity_still_holds():
    blk = lambda h: re.search(r"<script>(.*?)</script>", h, re.S).group(1).split("/*sess-begin*/")[1].split("/*sess-end*/")[0]
    assert blk(HTML) == blk(PLAY)
    assert S["game_logic_unchanged"]["session_block_identical_to"] == "play/pedestal_play.html"


def test_a_rod_has_eighteen_states_for_sixteen_values_and_every_value_is_reachable_by_clicks_and_steps():
    assert len(STATES) == 18 == S["controller"]["states"] and {ps.val_of(r) for r in STATES} == set(range(16)) and S["controller"]["duplicate_values"] == [5, 10]
    for d in range(16):
        r = ps.rod_of(d)
        assert ps.val_of(r) == d and 0 <= r["u"] <= 2 and 0 <= r["l"] <= 5 and S["controller"]["canonical"][str(d)] == [r["u"], r["l"]]
    for start in range(16):                                                                                            # from any value, repeated plus reaches 15 and repeated minus reaches 0
        r = ps.rod_of(start)
        for _ in range(20):
            r = ps.step_rod(r, 1)
        assert ps.val_of(r) == 15
        for _ in range(20):
            r = ps.step_rod(r, -1)
        assert ps.val_of(r) == 0


def test_clicking_a_bead_moves_it_with_its_neighbours_and_never_leaves_the_allowed_states():
    for r in STATES:
        for kind, n in (("h", 2), ("e", 5)):
            for i in range(n):
                out = ps.click_bead(r, kind, i)
                assert out in STATES
                cur = r["u"] if kind == "h" else r["l"]
                new = out["u"] if kind == "h" else out["l"]
                assert new == (i if i < cur else i + 1)                                                               # in -> out with those beyond; out -> in with those between
                assert (out["l"] if kind == "h" else out["u"]) == (r["l"] if kind == "h" else r["u"])                # the other deck is untouched
    assert ps.click_bead({"u": 0, "l": 0}, "e", 2) == {"u": 0, "l": 3} and ps.click_bead({"u": 0, "l": 3}, "e", 2) == {"u": 0, "l": 2} and ps.click_bead({"u": 0, "l": 0}, "h", 1) == {"u": 2, "l": 0}


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_controller_in_the_page_equals_the_python_reference_for_every_state_and_click():
    jsx = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1).split("/*ctl-begin*/")[1].split("/*ctl-end*/")[0]
    prog = jsx + """
const S=%s;const out={rodOf:Array.from({length:16},(_,d)=>rodOf(d)),val:S.map(valOf),click:[],step:[]};
for(const r of S){for(const [k,n] of [['h',2],['e',5]])for(let i=0;i<n;i++)out.click.push(clickBead(r,k,i));for(const d of [-1,1])out.step.push(stepRod(r,d));}
console.log(JSON.stringify(out));""" % json.dumps(STATES)
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    js = json.loads(r.stdout)
    assert js["rodOf"] == [ps.rod_of(d) for d in range(16)] and js["val"] == [ps.val_of(x) for x in STATES]
    assert js["click"] == [ps.click_bead(x, k, i) for x in STATES for k, n in (("h", 2), ("e", 5)) for i in range(n)] and js["step"] == [ps.step_rod(x, d) for x in STATES for d in (-1, 1)]


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_beads_keys_and_steps_set_the_cards_and_the_true_pedestal_wins_with_no_violation_or_request():
    st = ss.new(3, [4, 4, 4, 4, 1])
    ped = st["ped"]
    win = ss.play(3, [4, 4, 4, 4, 1], [["answer"] + ped])
    cname = g.card_name(win["target"])
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const e=[],f=[];const p=await b.newPage({viewport:{width:390,height:900}});
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://'))f.push(r.url())});
const u='file://%s';const o={};const val=async(id)=>p.innerText('#val-'+id);
await p.goto(u);await p.selectOption('#seed','3');for(const i of [0,1,2,3])await p.selectOption('#lv'+i,'4');await p.selectOption('#lv4','1');
o.init=[await val('a0'),await val('a1'),await val('a2'),await val('s')];
await p.click('#rod-s circle[data-kind="e"][data-idx="2"]');o.earth3=await val('s');await p.click('#rod-s circle[data-kind="e"][data-idx="2"]');o.earth2=await val('s');
await p.click('#rod-s circle[data-kind="h"][data-idx="1"]');o.heaven2=await val('s');
await p.focus('#rod-s circle[data-kind="h"][data-idx="0"]');await p.keyboard.press('Enter');o.keyH0=await val('s');await p.keyboard.press('Space');o.keyH0b=await val('s');o.kept=await p.evaluate(()=>document.activeElement.getAttribute('data-idx')+document.activeElement.getAttribute('data-kind'));
for(let i=0;i<20;i++)await p.click('#up-s');o.max=await val('s');for(let i=0;i<20;i++)await p.click('#dn-s');o.min=await val('s');
o.dnDisabledAtEnds=await p.evaluate(()=>[document.getElementById('dn-s').disabled,document.getElementById('up-s').disabled]);
await p.click('#up-s');await p.click('#up-s');await p.click('#up-s');await p.click('#up-s');await p.click('#up-s');await p.click('#up-s');await p.click('#up-s');await p.selectOption('#to','2');await p.selectOption('#pos','1');await p.click('#send');o.logSend=await p.innerText('#log');
const want=%s;for(let k=0;k<3;k++){const id='a'+k;for(let t=0;t<16;t++){const cur=parseInt((await val(id)).replace('カード',''),10);if(cur===want[k])break;await p.click((cur<want[k]?'#up-':'#dn-')+id);}}
o.ans=[await val('a0'),await val('a1'),await val('a2')];o.preview=await p.innerText('#preview');await p.click('#answer');o.sum=await p.innerText('#sum');
o.disabled=await p.evaluate(()=>['wait','send','answer','giveup','up-a0','dn-s'].map(i=>document.getElementById(i).disabled));
o.over=await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1);o.errs=e;o.req=f;console.log(JSON.stringify(o));await b.close();})()""" % (str(NS / "play/pedestal_soroban.html"), json.dumps(ped))
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["req"] == [] and o["over"] is True and o["init"] == ["カード00", "カード01", "カード02", "カード00"]
    assert (o["earth3"], o["earth2"], o["heaven2"]) == ("カード03", "カード02", "カード12")                               # click in, click out, then two heaven beads in (10) plus two lower beads
    assert o["keyH0"] == "カード02" and o["keyH0b"] == "カード07" and o["kept"] == "0h"                                   # Enter sends the inner bead out (12 -> 2), Space brings it in (7); focus stays on the bead
    assert o["max"] == "カード15" and o["min"] == "カード00"
    assert "あなた → 灰: 台座の2番目は カード07 と送りました" in o["logSend"]
    assert o["ans"] == ["カード%02d" % c for c in ped] and ("「%s」が座ります" % cname) in o["preview"] and "あなたが、台座の「%s」を当てました!" % cname in o["sum"] and o["disabled"] == [True] * 6


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["statuses"].update(money=True), "recomputed"), (lambda s: s["controller"].update(states=16), "recomputed"), (lambda s: s["controller"]["canonical"].update({"7": [0, 7]}), "recomputed"),
    (lambda s: s.update(note="x"), "must state"), (lambda s: s["game_logic_unchanged"].update(reference="x"), "recomputed"),
])
def test_spec_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        ps.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>fetch('x')</script></body>"), "pinned|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace("</main>", '<input type="text"></main>'), "no input"),
    (lambda h: h.replace('id="up-a1"', 'id="up-zz"'), "missing control"), (lambda h: h.replace("賭けも、お金も、ありません", ""), "simulation"), (lambda h: h.replace("Enter か Space", "Enter"), "simulation"),
    (lambda h: h.replace("function humanAct(st,a){", "function humanAct(st,a){var z=0;"), "identical|pinned"),
])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        ps.check(S, mut(HTML))


def test_the_paper_records_the_controller():
    for need in ("そろばんの操作盤", "`play/pedestal_soroban.html`", "軸の 1 本が、16 通りのカード 1 枚", "18 通り"):
        assert need in PAPER
