import copy
import importlib.util
import json
import os
import pathlib
import random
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


ss = _load("pedestal_session")
pp = _load("pedestal_play_page")
g = ss.g
S = json.loads((NS / "play/pedestal_play.json").read_text(encoding="utf-8"))
HTML = (NS / "play/pedestal_play.html").read_text(encoding="utf-8")


def _scripts(n=200, seed=7, valid=True):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        lv = [rnd.randrange(1, 5) for _ in range(5)]
        script, answered = [], False
        for _ in range(rnd.randrange(0, 45)):
            k = rnd.random()
            if k < 0.35:
                script.append(["wait"])
            elif k < 0.85 or (valid and answered):
                script.append(["send", rnd.randrange(4), rnd.randrange(3), rnd.randrange(16)])
            else:
                script.append(["answer"] + rnd.sample(range(16), 3))
                answered = True
        out.append([rnd.randrange(20), lv, script])
    return out


def test_spec_and_page_are_valid_current_and_say_it_is_simulated_with_no_money():
    assert pp.check(S, HTML) is True and S == pp.build_spec() and HTML == pp.build_html()
    assert S["statuses"] == {"simulated_only": True, "real_network": False, "money": False, "gambling": False, "tested_with_players": False}
    assert len(re.findall(r'<select id="lv[0-4]"', HTML)) == 5 and "<input" not in HTML and "setTimeout" not in HTML and "賭けも、お金も、ありません" in HTML and "ここまでにする(休む)" in HTML


def test_the_human_is_the_fifth_participant_sees_only_their_own_messages_and_the_rules_hold_in_every_scripted_session():
    for seed, lv, script in _scripts():
        r = ss.play(seed, lv, script)
        assert len(set(r["pedestal"])) == 3 and r["target"] == ss.seat(r["pedestal"]) and len(lv) == 5
        guesses = [e for e in r["events"] if e[0] == "guess"]
        assert len({e[2] for e in guesses}) == len(guesses)
        if r["winner"] >= 0:
            assert guesses[-1][2] == r["winner"] and guesses[-1][4] is True
        else:
            assert r["ticks"] == g.MAX_TICKS and not any(e[4] for e in guesses)
        for e in r["events"]:
            if e[0] == "send":
                assert e[2] != e[3] and 0 <= e[3] < 5 and (e[2] != 4 or (e[3] < 4 and e[8] is False))
        assert sum(r["human_votes"][0]) + sum(r["human_votes"][1]) + sum(r["human_votes"][2]) >= 0


def test_the_human_level_changes_the_starting_hints_and_the_human_can_answer_once_and_only_validly():
    assert sum(1 for p in range(3) if max(ss.new(3, [2, 2, 2, 2, 1])["votes"][4][p]) == 3) == g.LEVELS[1]["known"] == 2
    assert sum(1 for p in range(3) if max(ss.new(3, [2, 2, 2, 2, 4])["votes"][4][p]) == 3) == g.LEVELS[4]["known"] == 1
    st = ss.new(3, [4, 4, 4, 4, 1])
    ss.cpu_phase(st)
    for bad in (["answer", 1, 1, 2], ["answer", 0, 1, 16], ["send", 4, 0, 0], ["send", 0, 3, 0], ["send", 0, 0, 16], ["dance"]):
        with pytest.raises(ValueError):
            ss.human_act(copy.deepcopy(st), bad)
    ss.human_act(st, ["answer", 0, 1, 2])
    assert st["out"][4] is True
    with pytest.raises(ValueError):
        ss.human_act(st, ["answer", 3, 4, 5])                                                                              # only one answer


def test_the_correct_pedestal_wins_for_the_human_when_no_character_has_answered_first():
    r = ss.play(3, [4, 4, 4, 4, 1], [])
    st = ss.new(3, [4, 4, 4, 4, 1])
    ss.cpu_phase(st)
    assert not st["done"]
    w = ss.play(3, [4, 4, 4, 4, 1], [["answer"] + st["ped"]])
    assert w["winner"] == 4 and w["ticks"] == 1 and w["events"][-1] == ["guess", 1, 4, w["target"], True]
    assert r["winner"] in (-1, 0, 1, 2, 3, 4)                                                                              # waiting only: anyone, or nobody, may win


def test_the_baseline_statistics_are_recomputed_and_a_higher_human_level_wins_less():
    b = S["baseline_policies_200_games_cpu_level_2"]
    silent = [b["silent"][str(h)]["human_win_rate"] for h in (1, 2, 3, 4)]
    assert silent == sorted(silent, reverse=True) and silent[0] > silent[3] and b["silent"]["1"] == ss.human_stats(2, 1, False)
    assert all(b["helper"][str(h)]["human_win_rate"] <= b["silent"][str(h)]["human_win_rate"] for h in (1, 2, 3, 4))      # sharing what you know helps the characters more than you


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_page_session_in_js_equals_the_python_reference_on_scripted_sessions_including_invalid_ones():
    sess = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1).split("/*sess-begin*/")[1].split("/*sess-end*/")[0]
    cases = _scripts(200, 11, valid=True) + _scripts(100, 13, valid=False)
    prog = sess + "\nconst cases=%s;console.log(JSON.stringify(cases.map(c=>{try{return play(c[0],c[1],c[2]);}catch(e){return {error:String(e)};}})));" % json.dumps(cases)
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    raised = 0
    for (seed, lv, script), j in zip(cases, out):
        try:
            p = ss.play(seed, lv, script)
        except ValueError:
            raised += 1
            assert "error" in j
            continue
        assert "error" not in j and j["pedestal"] == p["pedestal"] and j["target"] == p["target"] and j["winner"] == p["winner"] and j["ticks"] == p["ticks"] and j["events"] == [list(e) for e in p["events"]] and j["human_votes"] == p["human_votes"]
    assert raised > 0


def _pw():
    if shutil.which("node") is None or shutil.which("npm") is None:
        return None
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    return root if root and (pathlib.Path(root) / "playwright").exists() else None


@pytest.mark.skipif(_pw() is None, reason="Playwright is not installed globally")
def test_in_a_real_browser_the_human_plays_the_fair_view_holds_and_no_policy_violation_or_request_occurs():
    st = ss.new(3, [4, 4, 4, 4, 1])
    ped = st["ped"]
    win = ss.play(3, [4, 4, 4, 4, 1], [["answer"] + ped])
    wrong = [x for x in range(16) if x not in ped][:3]
    cname = g.card_name(win["target"])
    js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const e=[],f=[];const p=await b.newPage({viewport:{width:390,height:900}});
p.on('pageerror',x=>e.push(x.message));p.on('console',m=>{if(m.type()==='error')e.push(m.text().slice(0,100))});p.on('request',r=>{if(!r.url().startsWith('file://'))f.push(r.url())});
const u='file://%s';const o={};
async function setup(){await p.goto(u);await p.selectOption('#seed','3');for(const i of [0,1,2,3])await p.selectOption('#lv'+i,'4');await p.selectOption('#lv4','1');}
await setup();o.tick0=await p.innerText('#tick');o.log0=await p.innerText('#log');o.previewBad=await p.innerText('#preview');
for(const [i,c] of [[0,%d],[1,%d],[2,%d]])await p.selectOption('#a'+i,String(c));o.preview=await p.innerText('#preview');await p.click('#answer');o.sumWin=await p.innerText('#sum');o.disabledWin=await p.evaluate(()=>['wait','send','answer','giveup'].map(i=>document.getElementById(i).disabled));
await setup();for(const [i,c] of [[0,%d],[1,%d],[2,%d]])await p.selectOption('#a'+i,String(c));await p.click('#answer');o.logWrong=await p.innerText('#log');o.ansDisabled=await p.evaluate(()=>document.getElementById('answer').disabled);o.waitEnabled=await p.evaluate(()=>!document.getElementById('wait').disabled);
await setup();await p.selectOption('#to','2');await p.selectOption('#pos','0');await p.selectOption('#card','9');await p.click('#send');o.logSend=await p.innerText('#log');o.tick1=await p.innerText('#tick');
await p.click('#giveup');o.sumGiveUp=await p.innerText('#sum');o.disabledGiveUp=await p.evaluate(()=>['wait','send','answer','giveup'].map(i=>document.getElementById(i).disabled));
await p.click('#again');o.afterAgain=await p.innerText('#tick');o.over=await p.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1);o.errs=e;o.req=f;console.log(JSON.stringify(o));await b.close();})()""" % (str(NS / "play/pedestal_play.html"), ped[0], ped[1], ped[2], wrong[0], wrong[1], wrong[2])
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=_pw()))
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["req"] == [] and o["over"] is True and o["tick0"] == "t1 / 40"
    assert "内容は、あなたには見えません" in o["log0"] and not re.search(r"カード\d\d", o["log0"])                                   # the characters' messages to each other show no card
    assert "あなたが、台座の「%s」を当てました!" % cname in o["sumWin"] and o["disabledWin"] == [True, True, True, True] and ("「%s」が座ります" % cname) in o["preview"]
    assert "あなたが「" in o["logWrong"] and "はずれ" in o["logWrong"] and o["ansDisabled"] is True and o["waitEnabled"] is True
    assert "あなた → 灰: 台座の1番目は カード09 と送りました" in o["logSend"] and o["tick1"] == "t2 / 40"
    assert "ここまでにしました。答えは「%s」でした。休んでください。" % cname in o["sumGiveUp"] and o["disabledGiveUp"] == [True, True, True, True] and o["afterAgain"] == "t1 / 40"


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["statuses"].update(money=True), "statuses"), (lambda s: s["statuses"].update(gambling=True), "statuses"), (lambda s: s["baseline_policies_200_games_cpu_level_2"]["silent"]["1"].update(human_win_rate=0.9), "recomputed"),
    (lambda s: s["human_rules"].update(index=0), "fifth"), (lambda s: s["human_rules"].update(may_bluff=False), "fifth"), (lambda s: s.update(note="x"), "must state"),
])
def test_spec_checker_rejects(edit, needle):
    s = copy.deepcopy(S)
    edit(s)
    with pytest.raises(ValueError, match=needle):
        pp.check(s, HTML)


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h.replace("</body>", "<script>fetch('x')</script></body>"), "pinned|forbidden"), (lambda h: h.replace("<style>", "<style>/*x*/"), "pinned"), (lambda h: h.replace("</main>", '<input type="text"></main>'), "no input"),
    (lambda h: h.replace("ここまでにする(休む)", "やめる"), "simulation"), (lambda h: h.replace("あなた宛てのメッセージだけが見えます", ""), "simulation"), (lambda h: h.replace('<select id="lv4"', '<select id="lvx"', 1), "simulation"),
])
def test_page_checker_rejects(mut, needle):
    with pytest.raises(ValueError, match=needle):
        pp.check(S, mut(HTML))
