import base64
import hashlib
import os
import importlib.util
import json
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


al, pg = _load("deck/alto_clef_lesson.py"), _load("deck/alto_clef_page.py")
J = json.loads((NS / "play/alto_clef_lesson.json").read_text(encoding="utf-8"))
HTML = (NS / "play/alto_clef_lesson.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
PKG = NS / "ios/FairyLessons"


def test_committed_files_are_what_the_builders_produce():
    assert J == al.build() and HTML == pg.build()


def test_the_alto_staff_is_the_one_in_the_picture_the_owner_showed():
    lines, spaces = al.staff_names("alto")
    assert lines == ["F3", "A3", "C4", "E4", "G4"] and spaces == ["G3", "B3", "D4", "F4"] and al.c_line("alto") == 3
    assert "".join(n[0] for n in lines) == "FACEG" and "".join(n[0] for n in spaces) == "GBDF"              # the two mnemonics of the lesson
    assert [s["n"] for s in J["lesson"]["steps"]] == list(range(1, 9)) and J["lesson"]["steps"][-1]["title"] == "休み方"
    assert J["lesson"]["steps"][1]["body"].startswith("第1線は F3、第2線は A3、第3線は C4、第4線は E4、第5線は G4。間は、下から G3、B3、D4、F4")


def test_clef_arithmetic_is_independent_of_the_tables():
    # middle C is on line L of the C clef of that number (this is the DEFINITION of the C clefs, so it checks the table of bottom lines)
    for clef, line in al.C_CLEF_LINE.items():
        assert al.c_line(clef) == line and al.pitch_at(clef, 2 * (line - 1)) == al.MIDDLE_C
    assert al.c_line("treble") is None and al.c_line("bass") is None                                     # middle C is on a ledger line there
    assert al.staff_names("treble")[0] == ["E4", "G4", "B4", "D5", "F5"] and al.staff_names("bass")[0] == ["G2", "B2", "D3", "F3", "A3"]
    assert al.staff_names("baritone") == al.staff_names("bass") or al.staff_names("baritone")[0] == ["B2", "D3", "F3", "A3", "C4"]   # baritone C clef = F clef on line 3
    fclef3_bottom = 24 - 4                                                                                  # F3 on line 3 (position 4)
    assert fclef3_bottom == al.CLEFS["baritone"]
    for d in range(0, 70):
        assert al.step(al.name(d)) == d
    for bad_p in range(-4, 13):
        assert al.position_of("alto", al.pitch_at("alto", bad_p)) == bad_p
    assert al.shift_from("treble", "alto") == -6 and al.shift_from("bass", "alto") == 6 and al.shift_from("alto", "alto") == 0


def test_the_quiz_has_three_kinds_and_every_answer_is_recomputed():
    q = J["quiz"]
    assert len(q) == 17 and {x["kind"] for x in q} == {"alto_position_to_note", "alto_note_to_position", "treble_vs_alto"}
    for x in q:
        if x["kind"] == "alto_position_to_note":
            assert x["answer"] == al.name(24 + x["position"])[0] and x["full"] == al.name(24 + x["position"])
        elif x["kind"] == "alto_note_to_position":
            assert al.step(x["note"]) - 24 == x["answer_position"] and 0 <= x["answer_position"] <= 8 and x["answer_text"] == al.position_name(x["answer_position"])
        else:
            assert x["answer"] == al.name(24 + x["position"]) and al.step(al.name(30 + x["position"])) - al.step(x["answer"]) == x["steps_lower"] == 6
    assert [x["position"] for x in q if x["kind"] == "alto_position_to_note"] == list(range(9))


def test_landmarks_viola_strings_and_the_two_shortcuts_are_computed_not_typed():
    a = J["alto"]
    assert a["landmarks"] == {"middle": "C4", "top_line": "G4", "bottom_line": "F3"} and [al.position_of("alto", al.step(a["landmarks"][k])) for k in ("middle", "top_line", "bottom_line")] == [4, 8, 0]
    v = a["viola_open_strings"]
    assert [x["string"] for x in v] == ["C3", "G3", "D4", "A4"] and [x["position"] for x in v] == [-3, 1, 5, 9] and all(x["on_a_space"] for x in v)         # every open string is on a space
    assert [al.step(v[i + 1]["string"]) - al.step(v[i]["string"]) for i in range(3)] == [4, 4, 4]                                                   # tuned in fifths: 4 diatonic steps apart
    assert [x["position_name"] for x in v] == ["3 below line 1", "space 1", "space 3", "1 above line 5"]
    # the two shortcuts of step 7: treble -> letter up one and an octave down; bass -> letter down one and an octave up
    for p in range(0, 9):
        t = al.pitch_at("treble", p)
        b = al.pitch_at("bass", p)
        assert al.pitch_at("alto", p) == (b - 1) + 7
        assert al.pitch_at("alto", p) == (t - 7) + 1                                                                                                # up one letter, down an octave
    assert "近道は、補助輪" in HTML and "ヴィオラの4本の弦は、すべて「間」" in HTML and "目印から読む" in HTML


def test_position_names():
    assert [al.position_name(p) for p in (0, 1, 2, 7, 8, -2, 10)] == ["line 1", "space 1", "line 2", "space 4", "line 5", "2 below line 1", "2 above line 5"]


def test_the_lesson_is_honest_original_and_gentle():
    L = J["lesson"]
    assert "完全な音楽教育ではなく" in HTML and "まだ書いていない単元" in HTML and len(L["not_written_yet"]) == 7 and set(L["fairies"]) == set(al.FAIRIES)
    assert "Not a complete music education" in J["note"] and "No article text is copied" in J["note"] and "read once" in J["note"] and "not stored" in J["note"]
    txt = json.dumps(J, ensure_ascii=False)
    assert "tissimo" not in txt.lower() and "guido" not in txt.lower()                                      # no article text or source names copied
    assert any("no timer, no streak" in r for r in J["rules"]) and any("no real person speaks" in r for r in J["rules"])
    assert "急ぎません" in txt and "休" in txt


def test_page_csp_hashes_match_and_nothing_unsafe_is_in_the_code():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location"):
        assert bad not in js, bad
    assert " style=" not in HTML and "<img" not in HTML and "<link" not in HTML and "http://" not in HTML.replace("http://www.w3.org/2000/svg", "") and "https://" not in HTML
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1))
    assert {k: v for k, v in data.items() if k != "quiz_treble"} == J and data["quiz_treble"] == {str(p): al.name(30 + p) for p in range(9)}


def test_page_in_a_real_browser_no_errors_no_requests_and_the_rest_button_works():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    script = NS / "tests/e2e_alto_clef.js"
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    probe = subprocess.run([node, "-e", "require('playwright')"], env=dict(os.environ, NODE_PATH=npm), capture_output=True, text=True)
    if probe.returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(script), str(NS / "play/alto_clef_lesson.html")], env=dict(os.environ, NODE_PATH=npm), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["fairyButtons"] == 4 and o["errs"] == [] and o["externalRequests"] == [] and o["styleAttrs"] == 0
    assert o["fb1"] == "そのとおり! 答えは F(F3) です。" and o["fb2"].startswith("ちがうけれど、だいじょうぶ。") and "休んでいます" in o["rest"] and o["backToQ"] == "問 2 / 17"
    assert o["answeredByShow"] == 16 and "おしまい" in o["end"]


def test_the_swift_library_is_plain_and_reads_the_python_json():
    src = "\n".join(p.read_text(encoding="utf-8") for p in (PKG / "Sources/FairyLessons").glob("*.swift"))
    tst = (PKG / "Tests/FairyLessonsTests/FairyLessonsTests.swift").read_text(encoding="utf-8")
    assert sorted(p.name for p in (PKG / "Sources/FairyLessons").glob("*.swift")) == ["StaffMath.swift"]
    assert not re.search(r"URLSession|http://|https://|UIKit|SwiftUI|WKWebView|@main|getenv|Keychain|Crypto", src) and ".package(" not in (PKG / "Package.swift").read_text()
    assert "play/alto_clef_lesson.json" in tst and "XCTAssertEqual(l.quiz.count, 17)" in tst and not (PKG / ".build").exists() and (PKG / ".gitignore").read_text().startswith(".build/")
    for c, b in al.CLEFS.items():                                                                            # the Swift table of bottom lines is the Python table
        key = {"mezzo-soprano": "mezzoSoprano"}.get(c, c)
        assert re.search(r"case \.%s: return %d\b" % (key, b), src), c


def test_the_paper_records_the_lesson_the_swift_part_and_the_blocked_source():
    for need in ("alto_clef_lesson", "FairyLessons", "アルト譜表", "tissimo.co", "完全な音楽教育", "書き下ろし"):
        assert need in PAPER
