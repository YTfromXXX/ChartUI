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
rs = _load("deck/rumour_sugoroku.py")
hd = _load("deck/hologram_duty_free.py")


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def test_all_pages_carry_the_same_code_and_link_in_a_ring():
    for f in ("play/rumour_sugoroku.html", "play/hologram_duty_free.html", "play/fairy_travel_start.html", "play/dashboard_decks.html"):
        assert sc.JS_CODE in (NS / f).read_text(encoding="utf-8"), f
    sug, mk, tr = [(NS / "play" / f).read_text(encoding="utf-8") for f in ("rumour_sugoroku.html", "hologram_duty_free.html", "fairy_travel_start.html")]
    assert 'href:"hologram_duty_free.html"' in sug and 'href:"fairy_travel_start.html"' in sug and 'href:"rumour_sugoroku.html"' in mk and 'href:"rumour_sugoroku.html"' in tr
    assert sc.LIMITS["rumour_squares"] == rs.N and sc.LIMITS["rumour_turns_max"] == len(rs.rolls())            # the code's limits are the game's own


def test_rumour_progress_round_trips_sorted_and_old_codes_read():
    s = fresh()
    s["rumour"] = {"turns": 10, "done": [3, 0, 7]}
    r = sc.decode(sc.encode(s))
    assert r["rumour"] == {"turns": 10, "done": [0, 3, 7]}                                        # stored in order
    old = fresh()
    old.pop("rumour")
    assert sc.decode(sc.encode(old))["rumour"] is None
    s2 = fresh()
    s2["bag"] = {"points": 4, "owned": ["notebook"]}
    s2["wig"] = {"id": 1, "hue": 5, "size": 100, "length": 100, "fav": []}
    s2["rumour"] = {"turns": 0, "done": []}
    assert sc.decode(sc.encode(s2)) == s2                                                        # all three optional parts together


def test_bad_progress_is_refused():
    for mut in (lambda r: r.update(turns=-1), lambda r: r.update(turns=401), lambda r: r.update(done=[1, 1]), lambda r: r.update(done=[20]), lambda r: r.update(done=[-1]), lambda r: r.update(done=list(range(21))),
                lambda r: r.update(turns=True), lambda r: r.update(done="3"), lambda r: r.pop("done"), lambda r: r.update(done=[True])):
        s = fresh()
        s["rumour"] = {"turns": 3, "done": [0]}
        mut(s["rumour"])
        with pytest.raises(Exception):
            sc.validate(s)


def test_in_a_real_browser_points_travel_between_sugoroku_market_and_travel_page():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_rumour_market_link.js"), str(NS / "play/rumour_sugoroku.html"), str(NS / "play/hologram_duty_free.html"), str(NS / "play/fairy_travel_start.html")],
                       env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["links"] == ["hologram_duty_free.html", "fairy_travel_start.html"] and o["marketLinkToSug"] == "rumour_sugoroku.html" and o["travelLink"] == "rumour_sugoroku.html"
    stamped = {0} | {rs.position(rs.SEED, k) for k in range(1, 11)}                                  # every square met was stamped, the start square first
    laps = sum(rs.rolls()[:10]) // rs.N
    assert o["status1"] == "手数 10 ／ ひとまわり %d ／ おみやげポイント %d(ゲームの 点。お金では ありません)" % (laps, len(stamped))
    c1, c2 = sc.decode(o["code1"]), sc.decode(o["code2"])
    assert c1["rumour"] == {"turns": 10, "done": sorted(stamped)} and c1["bag"] == {"points": len(stamped), "owned": []}
    assert o["marketPoints"] == "もっている ポイント: %d" % len(stamped)                                 # the sugoroku's points are the market's wallet
    cost = hd.price(next(i for i in hd.ITEMS if i[0] == "notebook"))
    assert o["marketPointsAfter"] == "もっている ポイント: %d" % (len(stamped) - cost)
    assert c2["bag"] == {"points": len(stamped) - cost, "owned": ["notebook"]} and c2["rumour"] == c1["rumour"]        # the market changed the bag and kept the progress
    assert o["status2"] == "手数 10 ／ ひとまわり %d ／ おみやげポイント %d(ゲームの 点。お金では ありません)" % (laps, len(stamped) - cost)     # a fresh page resumes
    assert o["here2"] == str(rs.position(rs.SEED, 10) + 1) and o["done2"] == len(stamped) and o["card2"].startswith("%d. " % (rs.position(rs.SEED, 10) + 1))
    p11 = rs.position(rs.SEED, 11)
    gain = 0 if p11 in stamped else 1
    assert o["status3"] == "手数 11 ／ ひとまわり %d ／ おみやげポイント %d(ゲームの 点。お金では ありません)" % (sum(rs.rolls()[:11]) // rs.N, len(stamped) - cost + gain)
    assert "こわれて" in o["brokenMsg"] and o["unchanged"] is True
    assert o["rumBefore"] == "うわさの すごろくは まだ はじめて いません。" and o["rumAfter"] == "うわさの すごろく: しらべた %d / 20(手数 10)" % len(stamped)
    assert o["bagLine"] == "もちもの: みどりいろの ノート × 1(ポイント %d)" % (len(stamped) - cost)
    assert o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_rumour_link():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("同じ財布", "すごろくの進み具合", "しらべた印"))
