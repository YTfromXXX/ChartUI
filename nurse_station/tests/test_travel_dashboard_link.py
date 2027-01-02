import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("sc", NS / "deck/save_code.py")
sc = importlib.util.module_from_spec(sp)
sp.loader.exec_module(sc)
TRAVEL = (NS / "play/fairy_travel_start.html").read_text(encoding="utf-8")
DASH = (NS / "play/dashboard_decks.html").read_text(encoding="utf-8")


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def test_both_pages_carry_the_same_shared_code_and_link_to_each_other():
    for h in (TRAVEL, DASH):
        assert sc.JS_CODE in h                                                                 # one source for the save code in both pages
    assert 'href:"dashboard_decks.html"' in TRAVEL and 'href:"fairy_travel_start.html"' in DASH
    assert "https://" not in TRAVEL and "https://" not in DASH


def test_wig_choice_round_trips_and_old_codes_still_read():
    s = fresh()
    s["wig"] = {"id": 4, "hue": 168, "size": 90, "length": 100, "fav": [4, 1]}
    assert sc.decode(sc.encode(s)) == s
    old = fresh()
    old.pop("wig")
    assert sc.decode(sc.encode(old))["wig"] is None and sc.decode(sc.encode(old))["playlist"] == []              # a code made before the link
    assert sc.fnv("") == "811c9dc5"


def test_bad_wig_values_are_refused():
    for mut in (lambda w: w.update(id=8), lambda w: w.update(id=-1), lambda w: w.update(hue=360), lambda w: w.update(size=79), lambda w: w.update(length=141), lambda w: w.update(fav=[1, 1]),
                lambda w: w.update(fav=list(range(8)) + [0]), lambda w: w.update(fav=[9]), lambda w: w.update(id=True), lambda w: w.update(hue="5"), lambda w: w.pop("fav")):
        s = fresh()
        s["wig"] = {"id": 1, "hue": 10, "size": 100, "length": 100, "fav": []}
        mut(s["wig"])
        with pytest.raises(Exception):
            sc.validate(s)


def test_in_a_real_browser_a_save_goes_travel_page_to_dashboard_and_back():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_travel_dashboard_link.js"), str(NS / "play/fairy_travel_start.html"), str(NS / "play/dashboard_decks.html")], env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["travelLink"] == "dashboard_decks.html" and o["dashLink"] == "fairy_travel_start.html"
    c1, c2 = sc.decode(o["code1"]), sc.decode(o["code2"])
    assert c1["wig"] is None and c1["face"] == 3 and c1["h0"] == "ホテル・ひばり" and c1["playlist"] == ["夜に駆ける"]
    assert "よみこんだ" in o["dashImportMsg"]
    assert c2["face"] == 3 and c2["h0"] == "ホテル・ひばり" and c2["playlist"] == ["夜に駆ける"]                   # the dashboard kept everything the travel page had
    assert c2["wig"] == {"id": 4, "hue": 168, "size": 90, "length": 100, "fav": [4]}                              # and added only the wig
    assert "こわれて" in o["brokenMsg"] and o["previewUnchanged"] is True
    assert o["wigLine"] == "ウィッグ: 花かざり(ダッシュボードで えらんだ)" and o["face"] == "ハート型" and [x.split(" けす")[0] for x in o["songs"]] == ["夜に駆ける"]
    assert o["navTo"] == "dashboard_decks.html" and o["navBack"] == "fairy_travel_start.html"
    assert o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_link():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("save_code", "共通のセーブコード", "旧コード", "行き来"))
