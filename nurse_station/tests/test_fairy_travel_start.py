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
sp = importlib.util.spec_from_file_location("fts", NS / "deck/fairy_travel_start.py")
fts = importlib.util.module_from_spec(sp)
sp.loader.exec_module(fts)
HTML = (NS / "play/fairy_travel_start.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/fairy_travel_start.json").read_text(encoding="utf-8"))


def fresh():
    return json.loads(json.dumps(fts.DEFAULT_STATE))


def test_reproducible_tight_and_nothing_is_sent_or_stored():
    assert HTML == fts.html() and J == json.loads(json.dumps(fts.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "localStorage" not in js and "sessionStorage" not in js and "fetch(" not in js and "XMLHttpRequest" not in js and "https://" not in HTML and "<img" not in HTML


def test_six_unranked_face_outlines_and_a_honeycomb_of_seven():
    assert [f["name"] for f in fts.FACES] == ["卵型", "丸型", "面長型", "ハート型", "ベース型", "逆三角形型"] and len({f["d"] for f in fts.FACES}) == 6
    assert all(f["d"].startswith("M") and f["d"].rstrip().endswith(("Z", "z")) for f in fts.FACES)
    for bad in ("理想", "一番", "最高", "似合わない", "ダメ"):
        assert bad not in json.dumps(fts.FACES, ensure_ascii=False)                       # no type is ranked or put down
    assert "上も 下も ありません" in HTML


def test_save_code_round_trips_detects_breakage_and_rejects_bad_content():
    s = fresh()
    s.update(face=3, playlist=["夜に駆ける", "Song ♪ (live)"], h0="ホテル・ひばり")
    s["rooms"]["d0"]["day"] = "メインフロア"
    c = fts.encode(s)
    assert fts.decode(c) == s and re.fullmatch(r"[A-Za-z0-9_-]+\.[0-9a-f]{8}", c)
    assert fts.fnv("") == "811c9dc5" and fts.fnv("a") == "e40c292c"                    # the FNV-1a reference values (UTF-16 units for 'a' are the same as ASCII)
    for bad in (c[:-1] + ("1" if c[-1] == "0" else "0"), "abc", "", c.split(".")[0]):
        with pytest.raises(Exception):
            fts.decode(bad)
    for mut in (lambda o: o.update(face=6), lambda o: o.update(face=True), lambda o: o.update(playlist=["x"] * 21), lambda o: o.update(playlist=["x" * 41]), lambda o: o.update(v=2),
                lambda o: o["rooms"]["d0"].update(sec=["a"]), lambda o: o["rooms"]["d1"].update(sec=["a"] * 5), lambda o: o.update(h1=5)):
        t = fresh()
        mut(t)
        with pytest.raises(Exception):
            fts.validate(t)


def test_the_memory_card_holds_no_audio_links_or_secrets_and_hopping_is_no_quota():
    assert "no audio, no links" in J["memory_card"]["holds"] and "not a signature" in J["memory_card"]["checksum"] and "nothing is sent or stored" in J["memory_card"]["save_code"]
    assert "never a quota" in J["rooms_rule"] and "no drink is offered" in J["rooms_rule"]
    assert "books nothing and shows no price" in J["who_makes_hotel_designs"]
    assert J["data_cube"]["status"] == "planned, not built" and "no location is read" in J["data_cube"]["idea"]
    assert "closed" in J["sources_read"]["tokyo_club_map_pages"] and "no venue name" in J["sources_read"]["tokyo_club_map_pages"] and J["sources_read"]["pictures"] == "none copied or stored"
    assert not re.search(r"https?://|@|\.(png|jpe?g|webp)\b", json.dumps(J, ensure_ascii=False))
    for venue in ("WOMB", "ウーム", "LOUNGE NEO", "ラウンジネオ", "六本木", "Skyscanner"):
        assert venue not in HTML, venue                                                                 # no real venue or company name in the app


def test_in_a_real_browser_the_honeycomb_card_and_code_work_between_two_pages():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_fairy_travel_start.js"), str(NS / "play/fairy_travel_start.html")], env=env, capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["hexCount"] == 7 and o["sel"] == "ハート型" and o["faceText"] == "ハート型: ひろい おでこと やさしい あご" and "ハート型" in o["faceLabel"] and o["afterCentre"] == 0
    assert o["tripInputs"] == 8 and o["afterAdd"] == 9 and o["plist"] == 2
    st = fts.decode(o["code"])                                                                           # Python reads what the page wrote (the checksums agree)
    assert st["face"] == 3 and st["playlist"] == ["夜に駆ける", "Song ♪ (live)"] and st["h0"] == "ホテル・ひばり" and st["rooms"]["d0"]["day"] == "メインフロア" and st["rooms"]["d0"]["sec"] == ["屋上の テラス", "小さな DJ バー", ""]
    assert "よみこんだ" in o["importMsg"] and [t.split(" けす")[0] for t in o["importedList"]] == st["playlist"] and o["importedFace"] == "ハート型"    # the friend's page shows the same save
    assert o["importedInputs"][:4] == ["ホテル・ひばり", "メインフロア", "屋上の テラス", "小さな DJ バー"]
    assert "こわれて" in o["brokenMsg"] and o["brokenList"] == 0 and "こわれて" in o["junkMsg"]             # a broken or foreign code changes nothing
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_start_page():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("fairy_travel_start", "セーブコード", "閉店", "データキューブ", "署名ではない"))
