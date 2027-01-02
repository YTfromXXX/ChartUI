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


tb, pg, al = _load("deck/treble_bass_lesson.py"), _load("deck/treble_bass_page.py"), _load("deck/alto_clef_lesson.py")
J = json.loads((NS / "play/treble_bass_lesson.json").read_text(encoding="utf-8"))
HTML = (NS / "play/treble_bass_lesson.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_committed_files_are_what_the_builders_produce():
    assert J == tb.build() and HTML == pg.build()


def test_the_clefs_are_fixed_by_their_definitions():
    # the treble (G) clef wraps line 2 = G4; the bass (F) clef has its dots around line 4 = F3. Checked from these definitions, not from the table of bottom lines.
    assert al.CLEFS["treble"] == al.step("G4") - 2 and al.CLEFS["bass"] == al.step("F3") - 6
    t, b = J["clefs"]["treble"], J["clefs"]["bass"]
    assert t["landmark"] == {"note": "G4", "position": 2, "position_name": "line 2"} and b["landmark"] == {"note": "F3", "position": 6, "position_name": "line 4"}
    assert t["lines"] == ["E4", "G4", "B4", "D5", "F5"] and t["spaces"] == ["F4", "A4", "C5", "E5"] and "".join(n[0] for n in t["spaces"]) == "FACE"
    assert b["lines"] == ["G2", "B2", "D3", "F3", "A3"] and b["spaces"] == ["A2", "C3", "E3", "G3"]
    assert t["lines"][1] == "G4" and b["lines"][3] == "F3"


def test_middle_c_and_the_grand_staff():
    g = J["grand_staff"]
    assert (g["treble_position"], g["bass_position"]) == (-2, 10) and J["clefs"]["treble"]["middle_c_where"] == "2 below line 1" and J["clefs"]["bass"]["middle_c_where"] == "2 above line 5"
    assert al.pitch_at("treble", -2) == al.MIDDLE_C == al.pitch_at("bass", 10)                       # the same note, one ledger line out from each staff
    assert "the two staves meet there" in g["point"]
    assert J["bass_vs_treble_steps_lower"] == 12 and [al.name(al.pitch_at("treble", p)) for p in (0, 4, 8)] == ["E4", "B4", "F5"] and [al.name(al.pitch_at("bass", p)) for p in (0, 4, 8)] == ["G2", "D3", "A3"]
    # "two octaves lower, two letters higher": E -> G, B -> D, F -> A and the octave number drops by two
    for p in range(9):
        tn, bn = al.name(al.pitch_at("treble", p)), al.name(al.pitch_at("bass", p))
        assert (al.LETTERS.index(bn[0]) - al.LETTERS.index(tn[0])) % 7 == 2 and al.step(tn) - al.step(bn) == 12


def test_ledger_examples_in_the_lesson_are_right():
    assert [al.name(al.pitch_at("treble", p)) for p in (9, 10)] == ["G5", "A5"] and [al.name(al.pitch_at("bass", p)) for p in (-1, -2)] == ["F2", "E2"]
    body = J["lesson"]["steps"][5]["body"]
    assert "G5" in body and "A5" in body and "F2" in body and "E2" in body and "F5" in body and "G2" in body


def test_the_quiz_is_recomputed_and_complete():
    q = J["quiz"]
    assert len(q) == 27 and {x["kind"] for x in q} == {"position_to_note", "note_to_position", "treble_vs_bass"}
    for x in q:
        if x["kind"] == "position_to_note":
            assert x["answer"] == al.name(al.CLEFS[x["clef"]] + x["position"])[0] and x["full"] == al.name(al.CLEFS[x["clef"]] + x["position"])
        elif x["kind"] == "note_to_position":
            assert al.step(x["note"]) - al.CLEFS[x["clef"]] == x["answer_position"] and x["answer_text"] == al.position_name(x["answer_position"])
        else:
            assert x["treble"] == al.name(30 + x["position"]) and x["answer"] == al.name(18 + x["position"]) and x["steps_lower"] == 12
    assert [(x["clef"], x["position"]) for x in q if x["kind"] == "position_to_note"] == [(c, p) for c in ("treble", "bass") for p in range(9)]
    assert {x["answer_position"] for x in q if x["kind"] == "note_to_position"} >= {-2, 10}               # the two ledger-line questions


def test_the_lesson_is_honest_gentle_and_original():
    txt = json.dumps(J, ensure_ascii=False)
    assert "Not a complete music education" in J["note"] and "完全な音楽教育ではなく" in HTML and "記号の形は、かんたんに描いたものです" in HTML
    assert any("no timer, no streak" in r for r in J["rules"]) and any("no real person speaks" in r for r in J["rules"]) and "急ぎません" in txt
    assert "tissimo" not in txt.lower() and "妹" not in txt
    assert [s["n"] for s in J["lesson"]["steps"]] == list(range(1, 8)) and J["lesson"]["steps"][-1]["title"] == "休み方" and set(J["lesson"]["fairies"]) == set(al.FAIRIES)


def test_page_csp_and_code_hygiene():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location"):
        assert bad not in js, bad
    assert " style=" not in HTML and "<img" not in HTML and "<link" not in HTML and "https://" not in HTML and "http://" not in HTML.replace("http://www.w3.org/2000/svg", "")
    assert json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1)) == J


def test_page_in_a_real_browser():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_treble_bass.js"), str(NS / "play/treble_bass_lesson.html")], env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["errs"] == [] and o["externalRequests"] == [] and o["styleAttrs"] == 0 and o["fairyButtons"] == 4
    assert o["fb1"] == "そのとおり! 答えは E(E4) です。" and o["fb2"].startswith("ちがうけれど、だいじょうぶ。") and "休んでいます" in o["rest"] and o["back"] == "問 2 / 27"
    assert o["shown"] == 26 and "おしまい" in o["end"]


def test_paper_records_the_treble_bass_unit():
    for need in ("treble_bass_lesson", "ト音記号とヘ音記号", "大譜表", "12 つ下", "FACE"):
        assert need in PAPER
