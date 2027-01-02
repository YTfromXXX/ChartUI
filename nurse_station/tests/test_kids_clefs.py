import base64
import hashlib
import importlib.util
import json
import math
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


kp = _load("deck/kids_clefs_page.py")
J = json.loads((NS / "play/kids_clefs_and_circles.json").read_text(encoding="utf-8"))
HTML = (NS / "play/kids_clefs_and_circles.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
G = J["geometry"]
dist = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])


def line_distance(pt, a, b):
    (x0, y0), (x1, y1), (x2, y2) = pt, a, b
    return abs((y2 - y1) * x0 - (x2 - x1) * y0 + x2 * y1 - y2 * x1) / dist(a, b)


def test_committed_files_are_what_the_builders_produce():
    assert J == kp.build() and HTML == kp.html()


def test_the_figure_is_checked_from_the_definitions_not_from_the_builders_formulas():
    A, B, C, O, I, P, Q = (G[k] for k in ("A", "B", "C", "O", "I", "P", "Q"))
    for v in (A, B, C, P, Q):
        assert abs(dist(O, v) - 1.0) < 1e-9                                                     # the big circle: all on the circle of radius R = 1
    r = G["r"]
    for a, b in ((A, B), (B, C), (C, A)):
        assert abs(line_distance(I, a, b) - r) < 1e-9                                           # the small circle touches all three sides
    assert r > 0 and G["d"] == pytest.approx(dist(O, I), abs=1e-9) and G["d"] < 1 - r            # the small circle lies inside the big one
    assert abs((P[0] - O[0]) * (Q[1] - O[1]) - (P[1] - O[1]) * (Q[0] - O[0])) < 1e-9 and abs(line_distance(I, P, Q)) < 1e-9     # P, O, Q, I on one line
    assert P[0] * Q[0] + P[1] * Q[1] == pytest.approx(-1.0, abs=1e-9)                              # P and Q are opposite ends of a diameter
    assert abs(G["d"] ** 2 - (1 - 2 * r)) < 1e-9 and abs(G["d_squared"] - G["R2_minus_2Rr"]) < 1e-9     # Euler: d^2 = R^2 - 2Rr


def test_euler_also_holds_for_other_triangles_so_the_statement_is_not_a_coincidence():
    import random
    rnd = random.Random(7)
    for _ in range(200):
        ang = sorted(rnd.uniform(0, 360) for _ in range(3))
        if min(ang[1] - ang[0], ang[2] - ang[1], 360 - ang[2] + ang[0]) < 20:
            continue
        P3 = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in ang]
        a, b, c = dist(P3[1], P3[2]), dist(P3[2], P3[0]), dist(P3[0], P3[1])
        I = tuple((a * P3[0][i] + b * P3[1][i] + c * P3[2][i]) / (a + b + c) for i in (0, 1))
        s = (a + b + c) / 2
        area = abs((P3[1][0] - P3[0][0]) * (P3[2][1] - P3[0][1]) - (P3[2][0] - P3[0][0]) * (P3[1][1] - P3[0][1])) / 2
        r = area / s
        assert abs(math.hypot(*I) ** 2 - (1 - 2 * r)) < 1e-9


def test_four_clefs_in_the_same_words_as_the_lesson_and_middle_c_in_four_places():
    cl = {c["clef"]: c for c in J["clefs"]}
    assert cl["treble"]["lines"] == ["E4", "G4", "B4", "D5", "F5"] and cl["bass"]["lines"] == ["G2", "B2", "D3", "F3", "A3"]
    assert cl["alto"]["lines"] == ["F3", "A3", "C4", "E4", "G4"] and cl["alto"]["spaces"] == ["G3", "B3", "D4", "F4"]
    assert cl["tenor"]["lines"] == ["D3", "F3", "A3", "C4", "E4"] and cl["tenor"]["spaces"] == ["E3", "G3", "B3", "D4"]
    assert {k: v["middle_c_position"] for k, v in cl.items()} == {"treble": -2, "bass": 10, "alto": 4, "tenor": 6}
    assert cl["alto"]["lines"][2] == "C4" and cl["tenor"]["lines"][3] == "C4"                                   # middle C sits on line 3 (alto) and line 4 (tenor)
    assert [cl[c]["middle_c_where"] for c in ("treble", "bass", "alto", "tenor")] == ["ごせんの した、かせん1ほんめ", "ごせんの うえ、かせん1ほんめ", "だい3せん", "だい4せん"]
    assert J["shifts_in_steps"] == {"alto_vs_treble": -6, "alto_vs_bass": 6, "tenor_vs_treble": -8, "tenor_vs_bass": 4}
    assert J["same_note_four_places"]["point"].startswith("the clef changes where the note is WRITTEN")


def test_solfege_and_the_japanese_letter_names():
    assert [(x["do_re_mi"], x["japanese_letter"], x["english_letter"]) for x in J["solfege"]] == [("ド", "ハ", "C"), ("レ", "ニ", "D"), ("ミ", "ホ", "E"), ("ファ", "ヘ", "F"), ("ソ", "ト", "G"), ("ラ", "イ", "A"), ("シ", "ロ", "B")]


def test_the_alto_clef_is_not_a_number_nor_egyptian_and_the_old_numbers_are_separate_facts():
    a = J["alto_clef_is"]
    assert a["not_a_number"] is True and a["not_egyptian_writing"] is True and "decorated" in a["what"] and "by chance" in a["looks_like"]
    o = J["old_numbers_separate_facts"]
    assert o["relation_to_clefs"].startswith("none") and "ancestors" in o["brahmi"] and "said to be" in o["brahmi"]                  # hedged, not asserted as proven
    for need in ("すうじでも、エジプトの もじでも ないんだ", "アルファベットの「C」を かざって", "どちらも おんがくの きごうとは かんけいが ないよ", "ごせんぞと いわれているよ", "「かせん」"):
        assert need in HTML
    assert "not the treble clef with a small 8" in J["tenor_note"] and "べつの ものだよ" in HTML


def test_the_page_is_gentle_separate_from_the_app_and_has_no_detail_about_any_child():
    assert J["rules"][-1] == "a separate page, not part of the 18+ app" and any("no photo, no name and no detail of any child" in r for r in J["rules"])
    assert "妹" not in HTML and "妹" not in json.dumps(J, ensure_ascii=False)
    assert "つかれたら やすんでね" in HTML and "わからなくても だいじょうぶ" in HTML and "こたえを みる" in HTML and "やすむ" in HTML
    assert "おいしゃさん・ほうりつ・おかねの アドバイスでは ありません" in HTML
    assert not list((NS / "play").glob("*118*")) and not list((NS / "play").glob("*119*"))


def test_page_csp_and_code_hygiene():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location"):
        assert bad not in js, bad
    assert " style=" not in HTML and "<img" not in HTML and "<link" not in HTML and "https://" not in HTML and "http://" not in HTML.replace("http://www.w3.org/2000/svg", "")
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1))
    assert data == J


def test_page_in_a_real_browser():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_kids_clefs.js"), str(NS / "play/kids_clefs_and_circles.html")], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[0])
    assert o["errs"] == [] and o["externalRequests"] == [] and o["styleAttrs"] == 0 and o["svgs"] == 7 and o["cards"] == 21 and len(o["h2"]) == 6
    assert o["a1"] == "こたえ:だい3せん。みて だいじょうぶ。" and o["a2"] == "こたえ:だい4せん。みて だいじょうぶ。" and "やすんでいるよ" in o["rest"] and "テノールきごう" in o["back"]
    assert "0.012881" in o["text"]


def test_paper_records_the_children_page():
    for need in ("kids_clefs_and_circles", "テノール記号", "ブラフミー", "エジプト", "オイラー", "アプリとは別", "加線"):
        assert need in PAPER
