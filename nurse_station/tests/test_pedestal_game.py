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


def _load(name):
    sp = importlib.util.spec_from_file_location(name, NS / ("deck/%s.py" % name))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


g = _load("pedestal_game")
pg = _load("pedestal_page")
S = json.loads((NS / "play/pedestal_game.json").read_text(encoding="utf-8"))
HTML = (NS / "play/pedestal_game.html").read_text(encoding="utf-8")
MIXES = [[1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3], [4, 4, 4, 4], [2, 1, 3, 2], [1, 2, 3, 4], [4, 4, 1, 4]]


def test_spec_and_page_are_valid_current_and_say_it_is_simulated_with_no_money():
    assert pg.check(S, HTML) is True and S == pg.build_spec() and HTML == pg.build_html()
    assert S["statuses"] == {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}
    assert HTML.count("<select id=\"lv") == 4 and "<input" not in HTML and "setTimeout" not in HTML and "ネットには出ません" in HTML and "賭けも、お金も、ありません" in HTML


def test_the_seated_card_is_a_fixed_hash_of_the_ordered_triple_and_covers_the_deck_reasonably():
    assert g.seat([0, 1, 2]) == g.imul(0 * 256 + 1 * 16 + 2 + 1, 2654435761) % 52 == g.seat([0, 1, 2]) and g.card_name(0) == "♠A" and g.card_name(51) == "♣K" and g.card_name(13) == "♥A"
    seen = {g.seat([a, b, c]) for a in range(16) for b in range(16) for c in range(16) if len({a, b, c}) == 3}
    assert len(seen) == 52                                                                                              # every playing card can sit on some pedestal
    assert g.seat([1, 2, 3]) != g.seat([3, 2, 1])                                                                        # the order of the pedestal matters


def test_rules_hold_in_every_game_of_every_mix():
    for lv in MIXES:
        for seed in range(60):
            r = g.run(seed, lv)
            assert len(set(r["pedestal"])) == 3 and all(0 <= c < 16 for c in r["pedestal"]) and r["target"] == g.seat(r["pedestal"])
            guesses = [e for e in r["events"] if e[0] == "guess"]
            assert len({e[2] for e in guesses}) == len(guesses)                                                           # nobody answers twice
            if r["winner"] >= 0:
                assert guesses[-1][2] == r["winner"] and guesses[-1][3] == r["target"] and guesses[-1][4] is True and r["ticks"] == guesses[-1][1]
            else:
                assert r["ticks"] == g.MAX_TICKS and not any(e[4] for e in guesses)
            for e in r["events"]:
                if e[0] == "send":
                    _, t, i, to, p, card, lat, lost, wrong = e
                    assert i != to and 0 <= p < 3 and 0 <= card < 16 and 1 <= lat <= g.LEVELS[max(lv[i], lv[to])]["lat"]
                    if g.LEVELS[lv[i]]["err"] == 0:
                        assert wrong is False
                    if wrong:
                        assert card != r["pedestal"][p] or lv[i] != 1                                                  # only a sender above level 1 can be wrong


def test_at_the_start_the_four_together_always_know_all_three_positions_for_every_mix_of_levels():
    import itertools
    for lv in itertools.product((1, 2, 3, 4), repeat=4):
        told = {(i + k) % 3 for i in range(4) for k in range(g.LEVELS[lv[i]]["known"])}                                  # the positions handed out by the fixed rotation
        assert told == {0, 1, 2}
    assert all(g.LEVELS[L]["known"] >= 1 for L in g.LEVELS)


def test_difficulty_is_per_character_and_a_higher_level_takes_longer_and_never_wins_more_often():
    u = [S["uniform_level_stats_200_games"][str(L)] for L in (1, 2, 3, 4)]
    assert [x["mean_ticks"] for x in u] == sorted({x["mean_ticks"] for x in u}) and all(a["win_rate"] >= b["win_rate"] for a, b in zip(u, u[1:]))
    assert g.stats([1, 1, 1, 1])["mean_ticks"] < g.stats([4, 4, 4, 4])["mean_ticks"]
    assert g.run(3, [1, 1, 1, 1]) != g.run(3, [4, 4, 4, 1]) and S["difficulty_per_character"] is True and len(S["characters"]) == 4


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_page_simulation_in_js_equals_the_python_reference_in_every_game():
    sim = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1).split("/*sim-begin*/")[1].split("/*sim-end*/")[0]
    prog = sim + "\nconst mixes=%s;const out={};for(const m of mixes){const a=[];for(let s=0;s<80;s++)a.push(run(s,m));out[m.join(',')]=a;}console.log(JSON.stringify(out));" % json.dumps(MIXES)
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    js = json.loads(r.stdout)
    n = 0
    for k, games in js.items():
        lv = [int(x) for x in k.split(",")]
        for seed, j in enumerate(games):
            p = g.run(seed, lv)
            assert j["pedestal"] == p["pedestal"] and j["target"] == p["target"] and j["winner"] == p["winner"] and j["ticks"] == p["ticks"] and j["events"] == [list(e) for e in p["events"]]
            n += 1
    assert n == 560


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_steps_play_out_match_the_reference_and_no_policy_violation_or_request():
    exp = g.run(5, [4, 4, 4, 4])
    exp_sum = (g.CHARS[exp["winner"]] + "が、台座の「" + g.card_name(exp["target"]) + "」を当てました。") if exp["winner"] >= 0 else ("誰も当てられませんでした(引き分け)。答えは「" + g.card_name(exp["target"]) + "」でした。")
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const e=[],f=[];const p=await b.newPage({viewport:{width:390,height:900}});
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://'))f.push(r.url())});
await p.goto('file://%s');const o={};o.t0=await p.innerText('#tick');o.sum0=await p.innerText('#sum');await p.click('#step');o.t1=await p.innerText('#tick');o.logs1=await p.evaluate(()=>document.querySelectorAll('#log li').length);
await p.click('#all');o.sumDefault=await p.innerText('#sum');o.disabled=await p.evaluate(()=>[document.getElementById('step').disabled,document.getElementById('all').disabled]);
for(const i of [0,1,2,3])await p.selectOption('#lv'+i,'4');await p.selectOption('#seed','5');o.tReset=await p.innerText('#tick');await p.click('#all');o.sum5=await p.innerText('#sum');
await p.click('#again');o.afterAgain=await p.innerText('#tick');o.over=await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1);o.errs=e;o.req=f;console.log(JSON.stringify(o));await b.close();})()""" % str(NS / "play/pedestal_game.html")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    d = g.run(0, [2, 1, 3, 2])
    assert o["errs"] == [] and o["req"] == [] and o["over"] is True
    assert o["t0"] == "t0 / %d" % d["ticks"] and o["sum0"] == "" and o["t1"] == "t1 / %d" % d["ticks"] and o["logs1"] == len([e for e in d["events"] if e[1] <= 1])
    assert g.CHARS[d["winner"]] in o["sumDefault"] and g.card_name(d["target"]) in o["sumDefault"] and o["disabled"] == [True, True]
    assert o["tReset"] == "t0 / %d" % exp["ticks"] and exp_sum in o["sum5"] and o["afterAgain"] == "t0 / %d" % exp["ticks"]


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["statuses"].update(money=True), "statuses"), (lambda s: s["statuses"].update(gambling=True), "statuses"), (lambda s: s["uniform_level_stats_200_games"]["1"].update(win_rate=0.5), "recomputed"),
    (lambda s: s.update(difficulty_per_character=False), "recomputed|per character"), (lambda s: s.update(note="x"), "must state"), (lambda s: s["characters"].append("誰か"), "recomputed|per character"),
])
def test_spec_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pg.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>fetch('x')</script></body>"), "pinned|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace("</main>", '<input type="text"></main>'), "no input"),
    (lambda h: h.replace("賭けも、お金も、ありません", ""), "simulation"), (lambda h: h.replace("ネットには出ません", ""), "simulation"), (lambda h: h.replace('<select id="lv3"', '<select id="lvx"', 1), "simulation"),
])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pg.check(S, mut(HTML))
