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


hub = _load("deck/fairy_life_hub.py")
sc = _load("deck/save_code.py")
rs = _load("deck/rumour_sugoroku.py")
ms = _load("deck/mr_stage.py")
HTML = (NS / "play/fairy_life_hub.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/fairy_life_hub.json").read_text(encoding="utf-8"))
TRAVEL_FILES = [p["file"] for p in hub.TRAVEL_PAGES]


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def full_state(stage=True):
    s = fresh()
    s["face"] = 3
    s["playlist"] = ["夜に駆ける", "Song ♪"]
    s["h0"] = "ホテル・ひばり"
    s["wig"] = {"id": 3, "hue": 100, "size": 100, "length": 100, "fav": [3]}
    s["outfit"] = {"coat": 1, "scarf": 1, "extra": 1, "hue1": 120, "hue2": 20}
    s["bag"] = {"points": 13, "owned": ["handkerchief"]}
    s["rumour"] = {"turns": 5, "done": [0, 2]}
    s["stage"] = {"tried": True, "staged": True, "looked": True} if stage else None
    return s


def test_reproducible_tight_and_nothing_is_stored_or_sent():
    assert HTML == hub.html() and J == json.loads(json.dumps(hub.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "localStorage" not in js and "sessionStorage" not in js and "fetch(" not in js and "https://" not in HTML and "<img" not in HTML


def test_every_listed_page_exists_and_the_travel_pages_read_the_address_and_link_back():
    for f in TRAVEL_FILES + [p["file"] for p in hub.OTHER_PAGES]:
        assert (NS / "play" / f).exists(), f
    assert len(TRAVEL_FILES) == 6 and len({p["file"] for p in hub.TRAVEL_PAGES + hub.OTHER_PAGES}) == 14
    for f in TRAVEL_FILES:
        h = (NS / "play" / f).read_text(encoding="utf-8")
        assert sc.JS_CODE in h and "var hc=hashCode();if(hc){importText(hc);if(history.replaceState)history.replaceState(null,\"\",location.pathname)}" in h, f    # reads the address, then removes it
        assert 'href:"fairy_life_hub.html"+' in h and "#code=" in h, f                                                       # hands the code back
    assert J["handoff"].endswith("never sent to a server") and "only a suggestion" in J["order_note"]
    assert [p["order"] for p in hub.TRAVEL_PAGES if p["order"]] == [1, 2, 3, 4]


def test_the_summary_of_a_code():
    assert hub.summary(fresh()) == {"face": None, "wig": None, "coat": None, "stage": 0, "points": None, "goods": 0, "checked": None, "songs": 0}
    s = hub.summary(full_state())
    assert s == {"face": "ハート型", "wig": "大きなリボン", "coat": "ロング コート", "stage": 6, "points": 13, "goods": 1, "checked": 2, "songs": 2}
    assert hub.summary(full_state(stage=False))["stage"] == 3 and ms.progress(full_state(stage=False)) == 3


def test_in_a_real_browser_the_entrance_hands_a_code_to_every_page_and_takes_one_back():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    full, nostage = sc.encode(sc.validate(full_state())), sc.encode(sc.validate(full_state(stage=False)))
    r = subprocess.run([node, str(NS / "tests/e2e_fairy_life_hub.js"), str(NS / "play"), full, nostage], env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["plainLinks"][:6] == TRAVEL_FILES and len(o["plainLinks"]) == 14                                   # the six travel pages come first, in the order of the page
    assert all("#" not in l for l in o["plainLinks"]) and o["hint"] == 1                                       # no code yet: plain links
    assert "よみこんだ" in o["msg"]
    assert o["now"] == ["顔型: ハート型", "ウィッグ: 大きなリボン", "ふく: ロング コート", "MR ステージ: できた 6 / 6", "すきな 曲: 2 曲", "うわさの すごろく: しらべた 2 / 20(手数 5)", "おみやげポイント: 13(もちもの 1 こ)"]
    assert len(o["links"]) == 14 and all("#code=" in l for l in o["links"][:6]) and all("#" not in l for l in o["links"][6:])      # only the six travel pages take the code
    for l in o["links"][:6]:
        assert sc.decode(l.split("#code=")[1]) == sc.validate(full_state())                                    # the link carries exactly the pasted state
    for f in TRAVEL_FILES:
        assert o["page_" + f[:-5]]["hashAfter"] == "", f                                                         # the address is cleaned at once
    assert o["page_fairy_travel_start"]["ind"] == "ハート型" and o["page_dashboard_decks"]["ind"] == "大きなリボン" and o["page_mr_stage"]["ind"] == "できた 6 / 6"
    assert "ロング コート" in o["page_outfit_picker"]["ind"] and "ハート型" in o["page_outfit_picker"]["ind"] and "大きなリボン" in o["page_outfit_picker"]["ind"]
    assert o["page_rumour_sugoroku"]["ind"] == "手数 5 ／ ひとまわり %d ／ おみやげポイント 13(ゲームの 点。お金では ありません)" % (sum(rs.rolls()[:5]) // rs.N)
    assert o["page_hologram_duty_free"]["ind"] == "もっている ポイント: 13" and o["page_hologram_duty_free"]["bag"] == "もちもの: そらいろの ハンカチ × 1"
    assert o["stageStart"] == "できた 3 / 6" and o["backHref"].startswith("fairy_life_hub.html#code=")
    back = sc.decode(o["backHref"].split("#code=")[1])
    assert back["stage"] == {"tried": True, "staged": True, "looked": True} and back["face"] == 3 and back["playlist"] == ["夜に駆ける", "Song ♪"]   # the page returned what it changed and kept the rest
    assert "MR ステージ: できた 6 / 6" in o["hubAfter"] and o["hubHash"] == ""
    assert "こわれて" in o["brokenMsg"] and o["brokenNow"] == 0                                                  # nothing was loaded: no summary line appears (the 'no code yet' hint stays)
    assert len(o["otherLinks"]) == 8 and all("#" not in l for l in o["otherLinks"])
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_entrance():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("fairy_life_hub", "入口", "#code=", "サーバーには送られない"))
