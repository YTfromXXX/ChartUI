import base64
import collections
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


es = _load("deck/era_solitaire.py")
J = json.loads((NS / "play/era_solitaire.json").read_text(encoding="utf-8"))
HTML = (NS / "play/era_solitaire.html").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def play(piles, clicks, cell_cap=1):
    """An independent implementation of the click rules; returns the ladder height reached (14 = won) or raises on an illegal click."""
    piles = [list(p) for p in piles]
    cell, nxt = None, 0
    for c in clicks:
        if c == "c":
            assert cell is not None and cell == nxt, "the parked card is not the next note"
            cell, nxt = None, nxt + 1
        else:
            i = int(c[1:])
            assert piles[i], "empty pile"
            top = piles[i][-1]
            if top == nxt:
                piles[i].pop()
                nxt += 1
            else:
                assert cell is None and cell_cap == 1, "no room to park"
                cell = piles[i].pop()
    return nxt


def reachable_win(piles, cell_cap):
    """Breadth-first search over all states (a different method from the builder's depth-first search with memoisation); returns the least number of parks, or None."""
    start = (tuple(tuple(p) for p in piles), None, 0, 0)
    seen = {start[:3]}
    q = collections.deque([start])
    best = None
    while q:
        st, cell, nxt, parks = q.popleft()
        if nxt == 14:
            best = parks if best is None else min(best, parks)
            continue
        moves = []
        for i, p in enumerate(st):
            if p:
                if p[-1] == nxt:
                    moves.append(((st[:i] + (p[:-1],) + st[i + 1:]), cell, nxt + 1, parks))
                elif cell is None and cell_cap:
                    moves.append(((st[:i] + (p[:-1],) + st[i + 1:]), p[-1], nxt, parks + 1))
        if cell is not None and cell == nxt:
            moves.append((st, None, nxt + 1, parks))
        for m in moves:
            if m[:3] not in seen:
                seen.add(m[:3])
                q.append(m)
    return best


def test_committed_files_are_what_the_builders_produce():
    assert J == es.build() and HTML == es.html()


def test_cards_are_the_fourteen_solfege_notes_of_two_octaves():
    c = J["cards"]
    assert [x["label"] for x in c][:7] == ["ド", "レ", "ミ", "ファ", "ソ", "ラ", "シ"] and [x["name"] for x in c] == ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5", "D5", "E5", "F5", "G5", "A5", "B5"]
    assert all(x["label"].endswith("(高)") == x["high"] for x in c) and [x["high"] for x in c] == [False] * 7 + [True] * 7


def test_every_deal_is_a_permutation_solvable_with_the_spare_place_and_not_without_it():
    assert len(J["deals"]) == 5 and J["piles"] == [4, 4, 3, 3] and len({d["seed"] for d in J["deals"]}) == 5
    for d in J["deals"]:
        flat = [x for p in d["piles"] for x in p]
        assert sorted(flat) == list(range(14)) and [len(p) for p in d["piles"]] == [4, 4, 3, 3]
        assert reachable_win(d["piles"], 1) == d["parks_needed"] and 1 <= d["parks_needed"] <= 3                 # the least number of parks agrees with the builder's search
        assert reachable_win(d["piles"], 0) is None                                                               # not winnable without the spare place: it has to be used
        assert play(d["piles"], d["solution_clicks"]) == 14 and len(d["solution_clicks"]) == 14 + d["parks_needed"]


def test_the_checker_really_rejects_bad_play():
    d = J["deals"][0]
    with pytest.raises(AssertionError):
        play(d["piles"], ["c"])                                                                                    # nothing is parked
    tops = [p[-1] for p in d["piles"]]
    non_next = [i for i, t in enumerate(tops) if t != 0]
    with pytest.raises(AssertionError):
        play(d["piles"], ["p%d" % non_next[0], "p%d" % non_next[1]])                                              # the spare place is full
    assert play(d["piles"], ["p%d" % non_next[0]]) == 0


def test_the_mark_dots_sit_on_the_lines_and_on_the_curve():
    m = J["mark"]
    assert m["lines_x"] == [90, 145, 200, 255, 310] and len(m["crossings"]) == 5 and all(c for c in m["crossings"]) and m["note_names"] == ["ド", "レ", "ミ", "ファ", "ソ"]
    segs = es.SEGS + es.CONTINUATION
    pts = [es.bez(s, i / 400) for s in segs for i in range(401)]
    for x, c in zip(m["lines_x"], m["crossings"]):
        assert c["x"] == x and 10 <= c["y"] <= 150
        assert min(math.hypot(px - x, py - c["y"]) for px, py in pts) < 0.6                                          # the dot is on the curve
    assert es.SEGS[-1][3] == es.CONTINUATION[0][0] == (374, 134)                                                   # the continuation starts where the sketch ends
    assert m["original_path"].startswith("M 35 72") and m["hearts"] == 2 and m["wordmark"] == "SonnetBrowser"


def test_era_speaks_gently_and_the_page_keeps_its_promises():
    e = J["era"]
    assert len(e["steps"]) == 14 and e["steps"][0].startswith("ド") and e["steps"][7].startswith("高いド") and "%s" in e["not_next"] and "できたね" in e["win"]
    assert "おくらないし、とっておかないよ" in e["photo"] and "休" in HTML and "ひとつ もどす" in HTML and "どの くばりも、あきばしょを つかえば かてるよ" in HTML
    for bad in ("早く", "急いで", "のこり", "じかん", "スコア", "れんぞく"):
        assert bad not in json.dumps(e, ensure_ascii=False)
    assert any("no timer, no score against anyone, no streak" in r for r in J["rules"]) and any("no real person speaks" in r for r in J["rules"])


def test_the_photo_slot_is_local_and_the_second_image_is_not_used():
    p = J["photo_slot"]
    assert p["sent"] is False and p["stored"] is False and p["in_repository"] is False and p["max_bytes"] == 20000000 and "content review" in p["in_app_build"]
    i = J["image_handling"]
    assert "NOT stored" in i["second_image"] and "NOT embedded" in i["second_image"] and "sexualised" in i["second_image"] and "not stored" in i["first_image"]
    assert any("no sexualised image is embedded anywhere" in r for r in J["rules"])
    assert not list((NS / "play").glob("*120*")) and not list((NS / "play").glob("*121*")) and "<img" not in HTML and "base64," not in HTML


def test_page_csp_and_code_hygiene():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp and "img-src blob: data:" in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location", "FileReader"):
        assert bad not in js, bad
    assert " style=" not in HTML and "<link" not in HTML and "https://" not in HTML and "http://" not in HTML.replace("http://www.w3.org/2000/svg", "")
    assert json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1)) == J


def test_page_in_a_real_browser_wins_every_deal_and_the_photo_slot_works():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_era_solitaire.js"), str(NS / "play/era_solitaire.html"), str(NS / "play/era_solitaire.json")], env=env, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["errs"] == [] and o["externalRequests"] == []
    assert o["start"].startswith("わたしは ERA") and o["park"] == J["era"]["park"] and o["full"].startswith("あきばしょは いま いっぱい") and o["undo"] == J["era"]["undo"]
    assert o["wins"] == [J["era"]["win"]] * 5 and o["ladderDone"] == 14 and "やすんでいるよ" in o["rest"]
    assert o["bg"].startswith('url("blob:') and o["pmsg"] == J["era"]["photo"] and o["bgAfter"] == "none" and o["notImage"] == "がぞうの ファイルを えらんでね。" and o["bgStill"] == "none"


def test_paper_records_the_era_game_the_mark_and_the_unused_image():
    for need in ("era_solitaire", "ソルフェージュ・ソリティア", "あきばしょ", "背景の写真", "性的に強調", "SonnetBrowser"):
        assert need in PAPER
