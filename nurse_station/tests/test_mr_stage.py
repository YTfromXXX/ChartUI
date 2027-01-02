import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


ms = _load("deck/mr_stage.py")
sc = _load("deck/save_code.py")
fd = _load("deck/figure_draw.py")
dw = _load("deck/dashboard_decks.py")
ft = _load("deck/fairy_travel_start.py")
HTML = (NS / "play/mr_stage.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/mr_stage.json").read_text(encoding="utf-8"))


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def test_reproducible_tight_and_nothing_is_sent_or_stored():
    assert HTML == ms.html() and J == json.loads(json.dumps(ms.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "setInterval" not in js and "requestAnimationFrame" not in js and "localStorage" not in js and "fetch(" not in js and "https://" not in HTML and "<img" not in HTML


def test_the_figure_drawing_is_one_shared_source_and_pages_carry_the_same_save_code():
    for f in ("play/mr_stage.html", "play/outfit_picker.html"):
        h = (NS / f).read_text(encoding="utf-8")
        assert fd.JS_FIGURE in h and sc.JS_CODE in h, f
    for f in ("play/fairy_travel_start.html", "play/dashboard_decks.html", "play/hologram_duty_free.html", "play/rumour_sugoroku.html"):
        assert sc.JS_CODE in (NS / f).read_text(encoding="utf-8"), f


def test_the_progress_rule_no_timer_no_ranking_and_rest_is_a_step():
    rules = " ".join(J["rules"])
    assert "no ranking of people" in rules and "no timer, no streak and no reminder" in rules and "rest is always offered" in rules and "not built" in rules
    assert J["steps"][-1] == "やすんで ふりかえる" and len(J["steps"]) == 6 and J["models_on_stage"] == 5
    assert "ぜんぶ やらなくて いいよ" in HTML and "くらべる ものでは ありません" in HTML
    for bad in ("ランキング", "ハイスコア", "連続", "ストリーク", "毎日", "期限", "あと", "急い"):
        assert bad not in re.findall(r'"steps":\[.*?\]', HTML)[0] and bad not in J["applause"], bad
    assert "not saved" in J["applause"]


def test_progress_and_the_stage_flags_in_the_shared_code():
    s = fresh()
    assert ms.progress(s) == 0
    s["face"] = 2
    s["wig"] = {"id": 3, "hue": 5, "size": 100, "length": 100, "fav": []}
    s["outfit"] = {"coat": 0, "scarf": 0, "extra": 0, "hue1": 1, "hue2": 2}
    assert ms.progress(s) == 3
    s["stage"] = {"tried": True, "staged": False, "looked": False}
    assert ms.progress(s) == 4 and sc.decode(sc.encode(s)) == s
    s["stage"] = {"tried": True, "staged": True, "looked": True}
    assert ms.progress(s) == 6
    old = fresh()
    old.pop("stage")
    assert sc.decode(sc.encode(old))["stage"] is None                                        # a code from before this page
    for mut in (lambda g: g.update(tried=1), lambda g: g.update(staged="yes"), lambda g: g.pop("looked"), lambda g: g.update(looked=None)):
        t = fresh()
        t["stage"] = {"tried": True, "staged": True, "looked": True}
        mut(t["stage"])
        with pytest.raises(Exception):
            sc.validate(t)


def test_the_stage_line_up_keeps_the_players_wig_in_the_middle_at_first():
    assert len(dw.WIGS) == 8
    for wid in range(8):
        assert ms.centre_wig(wid, 0) == wid and ms.centre_wig(wid, 1) == (wid + 1) % 8 and ms.centre_wig(wid, -1) == (wid - 1) % 8
    assert ms.centre_wig(7, 1) == 0 and ms.centre_wig(0, -1) == 7                           # it wraps round


def test_in_a_real_browser_the_room_the_stage_and_the_progress_work_and_travel_between_pages():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    s = fresh()
    s["face"] = 3
    s["wig"] = {"id": 3, "hue": 100, "size": 100, "length": 100, "fav": []}
    s["outfit"] = {"coat": 1, "scarf": 1, "extra": 1, "hue1": 120, "hue2": 20}
    s["playlist"] = ["夜に駆ける"]
    code = sc.encode(s)
    r = subprocess.run([node, str(NS / "tests/e2e_mr_stage.js"), str(NS / "play/mr_stage.html"), str(NS / "play/fairy_travel_start.html"), code], env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["links"] == ["outfit_picker.html", "dashboard_decks.html", "fairy_life_hub.html", "fairy_travel_start.html"]      # the pages to redo a choice, then the way back (entrance, then the travel page)
    assert o["count0"] == "できた 0 / 6" and "ワンピース" in o["defaultRoom"] and "卵型" in o["defaultRoom"] and o["minis0"] == 0
    assert "よみこんだ" in o["importMsg"] and o["count1"] == "できた 3 / 6" and "ロング コート" in o["room1"] and "ハート型" in o["room1"] and "大きなリボン" in o["room1"] and o["faceD"] == ft.FACES[3]["d"]
    assert [x[:1] for x in o["steps1"]] == ["✓", "✓", "✓", "○", "○", "○"] and [x[2:] for x in o["steps1"]] == J["steps"]                # three done, three not yet, in the order of the list
    assert [("mood%d" % i) in o["mood%d" % i] for i in range(3)] == [True, True, True]
    assert o["count2"] == "できた 4 / 6" and o["stageBefore"] == 0 and o["minis"] == 5 and o["count3"] == "できた 5 / 6"
    names = [w["name"] for w in dw.WIGS]
    assert o["mid0"] == "まんなかの ウィッグ: " + names[3]                                          # the player's wig is in the middle first
    assert o["mid1"] == "まんなかの ウィッグ: " + names[4] and o["mid2"] == "まんなかの ウィッグ: " + names[2]
    assert [l.split("ウィッグ ")[1] for l in o["miniLabels"]] == [names[j] for j in range(5)]                                # after +1 then -2 the line-up starts at wig 0, so the middle model is wig 2
    assert o["dupIds"] == 0                                                                           # ids appear only on the one large figure
    assert o["applause"] == "はくしゅ 3 かい" and o["count4"] == "できた 6 / 6" and "6 こ できたね" in o["summary"] and "じゅうぶん" in o["summary"]
    c2 = sc.decode(o["code2"])
    assert c2["stage"] == {"tried": True, "staged": True, "looked": True} and c2["face"] == 3 and c2["wig"]["id"] == 3 and c2["outfit"]["coat"] == 1 and c2["playlist"] == ["夜に駆ける"]   # everything kept, three flags added
    assert "こわれて" in o["brokenMsg"] and o["countAfterBroken"] == "できた 6 / 6"
    assert o["resumed"] == "できた 6 / 6" and o["resumedStageHidden"] == 5
    assert o["travelBefore"] == "MR ステージ: できた 0 / 6" and o["travelLink"] == "mr_stage.html" and o["travelAfter"] == "MR ステージ: できた 6 / 6"
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_mr_stage():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("mr_stage", "MR の部屋", "できた N / 6", "ふりかえる", "figure_draw"))
