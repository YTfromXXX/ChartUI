import base64
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, NS / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


dh = _load("deck/door_hanger.py")
# page -> (builder module, rest button text, back button text)
PAGES = {
    "alto_clef_lesson.html": ("deck/alto_clef_page.py", "休む", "戻る"),
    "treble_bass_lesson.html": ("deck/treble_bass_page.py", "休む", "戻る"),
    "era_solitaire.html": ("deck/era_solitaire.py", "休む", "戻る"),
    "era_play.html": ("deck/era_play.py", "休む", "戻る"),
    "kids_clefs_and_circles.html": ("deck/kids_clefs_page.py", "やすむ", "もどる"),
    "tarot_back_gallery.html": ("deck/tarot_back.py", "休む", "戻る"),
}
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
SVGNS = "{http://www.w3.org/2000/svg}"


def html(name):
    return (NS / "play" / name).read_text(encoding="utf-8")


def test_the_drawing_is_well_formed_original_and_has_no_person():
    root = ET.fromstring(dh.DEFS_SVG)
    assert "%(" not in dh.SYMBOL and dh.SYMBOL.count('id="door-hanger"') == 1                              # every placeholder was replaced (an earlier version left the door black)
    tnodes = [e for e in root.iter() if e.tag == "text"]                                                  # the fragment has no namespace (it lives inside an HTML page)
    texts = ["".join(t.itertext()) for t in tnodes]
    assert texts == ["やすみ中", "そっと", "しておいてね", "z z z"]
    sizes = [float(t.attrib["font-size"]) for t in tnodes]
    assert min(sizes) >= 24 and sizes[:3] == [38, 30, 26]
    assert not [e for e in root.iter() if e.tag.endswith(("image", "foreignObject", "script"))] and "href" not in dh.SYMBOL and "http" not in dh.SYMBOL.replace("http://www.w3.org/2000/svg", "")
    assert dh.SYMBOL.count("<circle") == 2 and 'fill-rule="evenodd"' in dh.SYMBOL                           # the plate and the knob; the tag has a hole the knob shows through
    for bad in ("fairy", "妖精", "face", "body", "skin", "Monroe", "Mintvell"):
        assert bad not in dh.SYMBOL


def test_the_hole_of_the_tag_is_centred_on_the_knob_and_the_text_clears_it():
    m = re.search(r'd="(M42,70[^"]*)"', dh.SYMBOL)
    assert m and "M154,112 a42,42 0 1 0 84,0" in m.group(1)                                               # the hole: centre (196, 112), radius 42
    knob = re.search(r'<circle cx="196" cy="112" r="34"', dh.SYMBOL)
    assert knob                                                                                            # the knob sits in the middle of the hole (radius 34 < 42)
    ys = [int(y) for y in re.findall(r'<text x="\d+" y="(\d+)"', dh.SYMBOL)]
    assert ys[0] - 38 > 112 + 42 - 20 and ys == sorted(ys) and ys[-1] <= 320                              # the first line starts below the hole; all lines are on the tag (it ends at y = 320)
    width = {"やすみ中": 4 * 38, "そっと": 3 * 30, "しておいてね": 6 * 26}
    assert all(w <= 164 for w in width.values())                                                           # each line is narrower than the tag


def test_every_page_has_the_sign_in_its_defs_style_and_script_and_is_reproducible():
    for name, (builder, rest, back) in PAGES.items():
        h = html(name)
        b = _load(builder)
        assert h == (b.html() if hasattr(b, "html") else b.build()), name                                  # the committed page is what its builder produces
        assert h.count('<symbol id="door-hanger"') == 1 and ".door{display:block" in h and h.count("function doorHanger()") == 1 and "doorHanger()" in h.split("function doorHanger()")[1], name
        css = re.search(r"<style>(.*?)</style>", h, re.S).group(1)
        js = re.search(r"<script>(.*?)</script>", h, re.S).group(1)
        sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
        csp = re.search(r'Content-Security-Policy" content="(.*?)"', h).group(1)
        assert "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp, name             # the hashes cover the new style and script
        assert " style=" not in h and "innerHTML" not in js and "<img" not in h and "https://" not in h, name
        assert js.count("doorHanger()") == 2 and "insertBefore(doorHanger()" in js or "appendChild(doorHanger())" in js, name


def test_the_sign_is_drawn_above_the_rest_message_never_in_place_of_it():
    for name in PAGES:
        js = re.search(r"<script>(.*?)</script>", html(name), re.S).group(1)
        start = js.index("if(resting){")
        branch = js[start:js.index("return", start)]                                                        # the whole rest branch of render()
        assert "doorHanger()" in branch, name
        assert "やすんでいるよ" in branch or "休んでいます" in branch or "E.rest" in branch, name               # the message is still written
        if "insertBefore(doorHanger()" in branch:
            assert branch.index("insertBefore(doorHanger()") > branch.index('el("div"'), name               # the sign goes in front of the message inside the panel
        else:
            assert branch.index("doorHanger()") < branch.index("やすんでいるよ"), name                       # the children's page: the sign is added first, then the message


def test_in_a_real_browser_every_rest_panel_shows_the_sign_and_going_back_removes_it():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    spec = [{"file": str(NS / "play" / n), "rest": r, "back": b} for n, (_, r, b) in PAGES.items()]
    r = subprocess.run([node, str(NS / "tests/e2e_door_hanger.js"), json.dumps(spec)], env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert [o["file"] for o in out] == list(PAGES)
    for o in out:
        assert o["before"] == 0 and o["during"] == 1 and o["after"] == 0, o["file"]                       # only while resting
        assert o["label"] == dh.LABEL and o["href"] == "#door-hanger"
        assert o["box"]["width"] >= 120 and o["box"]["height"] >= 160 and o["box"]["width"] <= 200          # a readable size that still fits a phone
        assert "やすんでいるよ" in o["message"] or "休んでいます" in o["message"]
        assert o["errs"] == [] and o["externalRequests"] == [], o["file"]
        assert o["styleAttrsWhileResting"] == 0


def test_paper_records_the_door_hanger():
    for need in ("door_hanger", "ドアノブに掛ける札", "休むパネル", "真っ黒"):
        assert need in PAPER
