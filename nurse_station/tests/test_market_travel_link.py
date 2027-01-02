import importlib.util
import json
import os
import pathlib
import shutil
import subprocess

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


sc = _load("deck/save_code.py")
hd = _load("deck/hologram_duty_free.py")


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def test_the_bag_ids_are_exactly_the_markets_goods_and_the_pages_carry_the_same_code():
    assert sc.ITEM_IDS == [i[0] for i in hd.ITEMS]                                           # the shared code knows the same twelve goods as the market
    for f in ("play/fairy_travel_start.html", "play/hologram_duty_free.html", "play/dashboard_decks.html"):
        assert sc.JS_CODE in (NS / f).read_text(encoding="utf-8")
    t, m = (NS / "play/fairy_travel_start.html").read_text(encoding="utf-8"), (NS / "play/hologram_duty_free.html").read_text(encoding="utf-8")
    assert 'href:"hologram_duty_free.html"' in t and 'href:"fairy_travel_start.html"' in m


def test_bag_round_trips_and_old_codes_still_read():
    s = fresh()
    s["bag"] = {"points": 13, "owned": ["handkerchief", "handkerchief", "glass"]}
    s["wig"] = {"id": 2, "hue": 10, "size": 100, "length": 100, "fav": []}
    assert sc.decode(sc.encode(s)) == s
    old = fresh()
    old.pop("bag")
    assert sc.decode(sc.encode(old))["bag"] is None
    older = fresh()
    older.pop("bag")
    older.pop("wig")                                                                          # a code from before the dashboard link
    r = sc.decode(sc.encode(older))
    assert r["bag"] is None and r["wig"] is None


def test_bad_bags_are_refused():
    for mut in (lambda b: b.update(points=-1), lambda b: b.update(points=1000), lambda b: b.update(points=True), lambda b: b.update(points="3"), lambda b: b.update(owned=["nope"]),
                lambda b: b.update(owned=["dice"] * 37), lambda b: b.update(owned="dice"), lambda b: b.pop("owned"), lambda b: b.update(owned=[1])):
        s = fresh()
        s["bag"] = {"points": 5, "owned": ["dice"]}
        mut(s["bag"])
        with pytest.raises(Exception):
            sc.validate(s)
    s = fresh()
    s["bag"] = {"points": 0, "owned": ["dice"] * 36}
    assert sc.validate(s)["bag"]["owned"] == ["dice"] * 36                                      # 36 is allowed, 37 is not


def test_in_a_real_browser_goods_go_market_to_travel_page_and_back():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_market_travel_link.js"), str(NS / "play/fairy_travel_start.html"), str(NS / "play/hologram_duty_free.html")], env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["travelLink"] == "hologram_duty_free.html" and o["marketLink"] == "fairy_travel_start.html"
    assert o["bagBefore"] == "もちものは まだ ありません(めんぜい ラウンジで かえます)。"
    c1, c2 = sc.decode(o["code1"]), sc.decode(o["code2"])
    assert c1["bag"] is None and c1["face"] == 3 and c1["playlist"] == ["夜に駆ける"]
    assert "よみこんだ" in o["importMsg"] and o["pointsAfterImport"] == "もっている ポイント: 30"            # no bag in the code: the market keeps its own start
    spent = hd.total({"handkerchief": 2, "glass": 1})
    assert c2["bag"] == {"points": 30 - spent, "owned": ["handkerchief", "handkerchief", "glass"]}       # the market added only the bag
    assert c2["face"] == 3 and c2["playlist"] == ["夜に駆ける"]                                             # and kept everything the travel page had
    assert "こわれて" in o["brokenMsg"] and o["pointsAfterBroken"] == o["pointsBefore"]
    assert o["bagAfter"] == "もちもの: そらいろの ハンカチ × 2、あおい ガラスの たま × 1(ポイント %d)" % (30 - spent)
    assert [x.split(" けす")[0] for x in o["songs"]] == ["夜に駆ける"] and o["face"] == "ハート型"
    assert o["m2Points"] == "もっている ポイント: %d" % (30 - spent) and o["m2Bag"] == "もちもの: そらいろの ハンカチ × 2、あおい ガラスの たま × 1"
    assert o["navTo"] == "hologram_duty_free.html" and o["navBack"] == "fairy_travel_start.html"
    assert o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_market_link():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("もちもの", "市場と旅行記", "ポイントと品"))
