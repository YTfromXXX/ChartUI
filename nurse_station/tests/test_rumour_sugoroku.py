import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
from urllib.parse import quote

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("rs", NS / "deck/rumour_sugoroku.py")
rs = importlib.util.module_from_spec(sp)
sp.loader.exec_module(rs)
HTML = (NS / "play/rumour_sugoroku.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/rumour_sugoroku.json").read_text(encoding="utf-8"))
MD = (NS / "docs/rumour_sugoroku_brief.md").read_text(encoding="utf-8")


def test_reproducible_tight_and_nothing_is_stored():
    assert HTML == rs.html() and J == json.loads(json.dumps(rs.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "setInterval" not in js and "requestAnimationFrame" not in js and "localStorage" not in js and "fetch(" not in js and "XMLHttpRequest" not in js
    assert ".play(" not in js and 'autoplay="' not in HTML and "<img" not in HTML


def test_twenty_invented_rumours_each_with_a_real_keyword_to_check():
    assert rs.N == 20 == len(J["rumours"]) and len({r["title"] for r in J["rumours"]}) == 20 and len({r["keyword"] for r in J["rumours"]}) == 20
    assert all("という うわさ" in r["text"] for r in J["rumours"])                                 # every rumour is phrased as hearsay
    blob = json.dumps(J["rumours"], ensure_ascii=False)
    for bad in ("実在", "事件", "死", "殺", "自殺", "事故", "病院", "学校名", "県", "市", "警察"):
        assert bad not in blob.replace("学校の怪談", "").replace("学校の 数", ""), bad            # no real place, event or victim; nothing grim or defaming
    assert "(そうさく)" in HTML and "どの うわさも そうさく" in HTML


def test_wikipedia_is_a_plain_link_with_no_commission_and_the_word_goes_only_on_click():
    w = J["wikipedia"]
    assert w["base"] == "https://ja.wikipedia.org/w/index.php?search=" and w["sent_when"] == "only when the player clicks the link" and w["commission"] is None
    assert rs.wikipedia_url("逃げ水") == w["base"] + quote("逃げ水", safe="")
    assert "https://ja.wikipedia.org" not in re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)      # the address lives in the data, the link is built on the page
    assert 'rel:"noopener noreferrer"' in HTML and "手数料の しくみは ありません" in HTML and "おした ときだけ" in HTML
    assert re.findall(r"https?://[^\"' ]+", HTML.replace(w["base"], "").replace("http://www.w3.org/2000/svg", "")) == []            # the only other address is the SVG namespace name


def test_the_brief_is_fiction_only_and_keeps_points_out_of_money():
    b = J["brief"]
    assert "no real friend, spouse or career is traced" in b["story_fiction"]["not_done"] and "no existing franchise's names or characters" in b["story_fiction"]["not_done"]
    assert "no affiliate system and no commission" in " ".join(b["pillars"]) and J["points"]["meaning"] == "in-game souvenir points, not money"
    assert any("faceless" in r for r in b["rules"]) and any("starts only after a click" in r for r in b["rules"])
    assert "a living author's reported residences are not recorded" in b["source_note"] and "unverified" in b["source_note"]
    for bad in ("エヴァ", "Evangelion", "ゲンドウ", "碇", "乱魔", "Pynchon", "ピンチョン", "Manhattan", "マンハッタン", "クンデラ"):
        assert bad not in HTML and bad not in MD and bad not in json.dumps(J, ensure_ascii=False), bad       # no franchise name, no real author, no residence
    assert "実在の ご友人、奥様、経歴は、たどらない" in MD


def test_the_shader_is_a_still_frame_with_a_fallback():
    assert "gl_FragColor" in rs.FRAG and "uniform float t" in rs.FRAG and "smoothstep" in rs.FRAG
    assert J["shader"]["kind"].startswith("a still fragment shader (no animation loop)") and "fallback" in J["shader"]


def test_in_a_real_browser_the_cabin_the_ring_the_link_and_the_loop_work():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_rumour_sugoroku.js"), str(NS / "play/rumour_sugoroku.html")], env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["canvas"] == 1 and "かおの ない" in o["caLabel"] and o["ring"] == 20 and o["first"] == 1
    assert o["wikiHref"] == rs.wikipedia_url("逃げ水") and o["wikiRel"] == "noopener noreferrer" and o["wikiTarget"] == "_blank"
    (centre1, corner1), (centre2, corner2) = o["px1"], o["px2"]
    assert corner1[:3] != centre1[:3] and centre1[3] == 255                                      # the window shows a sky inside a dark frame (a drawn shader)
    assert centre1[:3] != centre2[:3]                                                            # the time slider changes the sky
    visited, stamps = [], set()
    for k in range(1, 41):
        pos = rs.position(rs.SEED, k)
        visited.append("%d. %s" % (pos + 1, rs.RUMOURS[pos][0]))
        if (k - 1) % 2 == 0:
            stamps.add(pos)
    assert o["steps"] == visited                                                                 # the page walks the same ring as Python
    total = sum(rs.rolls()[:40])
    assert o["status"] == "手数 40 ／ ひとまわり %d ／ おみやげポイント %d(ゲームの 点。お金では ありません)" % (total // rs.N, len(stamps)) and o["here"] == 1 and o["done"] == len(stamps)
    assert o.get("alreadyStamped", 0) >= 1                                                       # the loop really came round: some squares were met again and could not be stamped twice
    assert o["audioSrc"].startswith("blob:") and o["audioPaused"] is True
    assert not [m for m in o["errs"] if "WebGL" in m]                                                 # forty redraws reuse one GPU context (a new one each time ran out)
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_rumour_sugoroku():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("rumour_sugoroku", "うわさの旅すごろく", "アフィリエイト", "実在のご友人", "シェーダー"))
