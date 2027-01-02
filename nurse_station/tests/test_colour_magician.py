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
sp = importlib.util.spec_from_file_location("cm", NS / "deck/colour_magician.py")
cm = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cm)
HTML = (NS / "play/colour_magician.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/colour_magician.json").read_text(encoding="utf-8"))
NAME = {k: n for k, n, _ in cm.COLOURS}


def test_reproducible_tight_and_all_ages_safe():
    assert HTML == cm.html() and J == json.loads(json.dumps(cm.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and csp.startswith("default-src 'none'")
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "localStorage" not in js and "fetch(" not in js and "https://" not in HTML and "<img" not in HTML
    for bad in ("18 さい", "18歳", "18+", "成人", "Mintvell", "mintvell", "shampoo", "シャンプー", "ミントベル"):
        assert bad not in HTML, bad                                        # no company or product name, no adult wording on the all-ages page


def test_the_background_is_original_and_has_no_text_or_logo():
    bg = cm.background()
    assert "<text" not in bg and "<image" not in bg and "href" not in bg and "font" not in bg
    assert bg.count("<circle") > 40 and bg.count("<path") >= 5 and bg.count("<rect") == 7                    # glasses, marbles, bottle shapes (no label), shadows
    assert bg == cm.background()                                                                              # deterministic
    assert J["background"] == {"text_inside": False, "logo": False, "person": False, "seed": 20270103, "size": [400, 600]}
    assert "NOT stored or used" in J["borrowed_idea"]


def test_mixing_is_a_teaching_model_with_sensible_results():
    h = {k: v for k, _, v in cm.COLOURS}
    rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    assert cm.mix(h["blue"], h["yellow"]) == "#%02x%02x%02x" % tuple(round((a * b) ** 0.5) for a, b in zip(rgb(h["blue"]), rgb(h["yellow"])))
    g = rgb(cm.mix(h["blue"], h["yellow"]))
    assert g[1] > g[0] and g[1] > g[2]                                                                        # blue + yellow is green
    o = rgb(cm.mix(h["pink"], h["yellow"]))
    assert o[0] > o[1] > o[2]                                                                                 # pink + yellow is orange
    pu = rgb(cm.mix(h["pink"], h["blue"]))
    assert pu[2] > pu[0] and pu[2] > pu[1]                                                                    # a blue-violet
    assert len(J["pairs"]) == 6 and all(p["hex"] == cm.mix(h[p["a"]], h[p["b"]]) for p in J["pairs"]) and all(sum(rgb(p["hex"])) > 200 for p in J["pairs"])   # nothing collapses to black
    assert cm.mix(h["pink"], h["pink"]) == h["pink"]


def test_in_a_real_browser_mixing_and_quiz_match_python():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    a, b = cm.quiz_pair(cm.SEED)
    wrong = [p for p in cm.PAIRS if p != (a, b)][0]
    r = subprocess.run([node, str(NS / "tests/e2e_colour_magician.js"), str(NS / "play/colour_magician.html"), "", "%s + %s" % (NAME[a], NAME[b]), "%s + %s" % (NAME[wrong[0]], NAME[wrong[1]])], env=env, capture_output=True, text=True, timeout=200)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    byp = {(p["a"], p["b"]): p for p in J["pairs"]}
    assert o["mix"] == ["もも と あお → %s (%s)" % (byp[("pink", "blue")]["name"], byp[("pink", "blue")]["hex"]),
                        "あお と きいろ → %s (%s)" % (byp[("blue", "yellow")]["name"], byp[("blue", "yellow")]["hex"]),
                        "きいろ と みどり → %s (%s)" % (byp[("green", "yellow")]["name"], byp[("green", "yellow")]["hex"])]
    assert o["quizButtons"] == 6 and "ちがった" in o["wrongMsg"] and "あたり" in o["rightMsg"] and o["next"] == 1                # no score, no penalty
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_colour_magician():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("colour_magician", "いろの まじゅつし", "ブランド名", "幾何平均"))
