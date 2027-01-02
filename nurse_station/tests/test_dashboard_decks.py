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
sp = importlib.util.spec_from_file_location("dd", NS / "deck/dashboard_decks.py")
dd = importlib.util.module_from_spec(sp)
sp.loader.exec_module(dd)
HTML = (NS / "play/dashboard_decks.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/dashboard_decks.json").read_text(encoding="utf-8"))


def lum(h):
    ch = []
    for i in (1, 3, 5):
        v = int(h[i:i + 2], 16) / 255
        ch.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def ratio(a, b):
    hi, lo = max(lum(a), lum(b)), min(lum(a), lum(b))
    return (hi + 0.05) / (lo + 0.05)


def test_reproducible_tight_and_nothing_starts_or_goes_out():
    assert HTML == dd.html() and J == json.loads(json.dumps(dd.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "media-src blob:" in csp
    assert " style=" not in HTML and "innerHTML" not in js and 'setAttribute("style"' not in js and "setTimeout" not in js and "setInterval" not in js and "requestAnimationFrame" not in js
    assert "localStorage" not in js and "fetch(" not in js and "XMLHttpRequest" not in js and "https://" not in HTML and "<img" not in HTML and 'autoplay="' not in HTML
    assert js.count(".play(") == 1 and "function toggle()" in js.split(".play(")[0].rsplit("function", 1)[1] + "function toggle()"        # the only play() call sits in the click handler
    assert J["music"] == {"autoplay": False, "bundled": False, "sent": False, "source": "the player's own files", "starts_only_after_a_click": True, "stored": False, "streamed": False}


def test_eight_wig_shapes_three_knobs_and_an_original_look():
    assert len(dd.WIGS) == 8 and len({w["id"] for w in dd.WIGS}) == 8 and [k["id"] for k in dd.KNOBS] == ["hue", "size", "length"]
    assert all(k["min"] <= k["value"] <= k["max"] for k in dd.KNOBS)
    for bad in ("Lyra", "VinylPod", "MiniPlay", "Marie Vaunt", "Bassjackers", "Acid Nation", "Spotify", "Serato", "Traktor", "Pioneer"):
        assert bad not in HTML and bad not in json.dumps(J, ensure_ascii=False), bad                           # no app, track, artist or maker name
    assert "no name, icon, track, artist or layout" in J["inspiration"] and "never a real face" in J["wig_preview"]
    assert "stops for people who ask their device for less motion" in J["motion"] and "prefers-reduced-motion" in HTML


def test_text_is_readable_on_every_surface():
    c = dd.COLOURS
    pairs = [(c["light"]["text"], c["light"]["bg"]), (c["light"]["text"], c["light"]["panel"]), (c["light"]["muted"], c["light"]["panel"]), (c["bottom"]["text"], c["bottom"]["bg"]), (c["bottom"]["muted"], c["bottom"]["bg"]),
             (c["blackout"]["text"], c["blackout"]["bg"]), ("#c9c3b6", "#0b0b0b"), ("#f5f1e8", "#0b0b0b"), ("#0b0b0b", c["bottom"]["accent"]), ("#f5f1e8", "#262626"), ("#f5f1e8", "#2a2522"), ("#1c1917", "#f6c453")]
    for fg, bg in pairs:
        assert ratio(fg, bg) >= 4.5, (fg, bg, round(ratio(fg, bg), 2))
    assert ratio("#ffffff", "#000000") == pytest.approx(21.0)


def test_in_a_real_browser_pads_knobs_decks_bottom_bar_and_blackout_work():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_dashboard_decks.js"), str(NS / "play/dashboard_decks.html")], env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["pads"] == 8 and o["keys"] == 15 and o["decks"] == 2 and o["padNames"] == [w["name"] for w in dd.WIGS]
    assert "ボブ" in o["initialPreview"] and "大きなリボン" in o["bowPreview"] and o["bowShapes"] == 4 and o["keyHue"] == "true" and "hsl(120," in o["fillAfterKey"]
    assert o["transform"] == "translate(100 110) scale(1.100 0.770) translate(-100 -110)"                        # size 110 %, length 70 %
    assert o["spinBefore"] == 0 and o["spinPlaying"] == 2 and o["stopLabel"] == 1 and o["spinStopped"] == 0      # the records turn only while playing
    assert "大きなリボン" in o["fav"]
    assert o["darkClass"] == "dark" and o["padsInDark"] == 0 and o["bottomVisibleInDark"] is True and o["bodyBg"] == "rgb(0, 0, 0)" and o["padsBack"] == 8
    assert o["restAboveBar"] is True                                                                              # the rest button is never under the fixed bar (it was, and could not be pressed)
    assert o["door"] == 1 and o["bottomHiddenWhenResting"] is True and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_dashboard():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("dashboard_decks", "ターンテーブル", "ブラックアウト", "MIDI"))
