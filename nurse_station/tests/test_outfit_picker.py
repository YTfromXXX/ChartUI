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


op = _load("deck/outfit_picker.py")
sc = _load("deck/save_code.py")
od = _load("deck/outfit_data.py")
dw = _load("deck/dashboard_decks.py")
HTML = (NS / "play/outfit_picker.html").read_text(encoding="utf-8")
J = json.loads((NS / "play/outfit_picker.json").read_text(encoding="utf-8"))


def fresh():
    return json.loads(json.dumps(sc.DEFAULT_STATE))


def ys(d):
    """Every y coordinate of an absolute SVG path (M, L, Q, C, H, V, Z), read command by command."""
    out = []
    for cmd, args in re.findall(r"([MLQCHVZ])([^MLQCHVZ]*)", d):
        nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd in "MLQC":
            out += nums[1::2]
        elif cmd == "V":
            out += nums
    return out


def test_reproducible_tight_and_nothing_is_stored_or_sent():
    assert HTML == op.html() and J == json.loads(json.dumps(op.build(), sort_keys=True))
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    sha = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert csp.startswith("default-src 'none'") and "style-src '%s'" % sha(css) in csp and "script-src '%s'" % sha(js) in csp and "connect-src" not in csp
    assert " style=" not in HTML and "innerHTML" not in js and "setTimeout" not in js and "localStorage" not in js and "fetch(" not in js and "https://" not in HTML and "<img" not in HTML


def test_every_outfit_covers_the_body_from_the_shoulders_to_the_ankles():
    assert [len(x) for x in (J["names"]["coat"], J["names"]["scarf"], J["names"]["extra"])] == [6, 4, 4] and len(J["coats"]) == 6
    for i, parts in enumerate(J["coats"]):
        main = [p for p in parts if p["k"] == "path" and p["r"] in ("c1", "c1l", "c2")]
        assert main, i
        bottoms = [max(ys(p["g"])) for p in main]
        tops = [min(ys(p["g"])) for p in main]
        assert max(bottoms) >= 300 and min(tops) <= 182, (i, od.COATS[i], max(bottoms), min(tops))        # from the shoulders (y about 180) down to the ankles (y >= 300 of 340)
        assert all(p["r"] != "skin" or p["k"] == "circle" for p in parts)                                 # skin appears only as small hands, never as a body part
    skin_area = sum(p["g"][2] ** 2 for c in J["coats"] for p in c if p["r"] == "skin")
    assert skin_area <= 6 * 2 * 49                                                                        # at most two hands of radius 7 per outfit
    for p in [q for c in J["scarves"] + J["extras"] for q in c]:
        assert p["r"] != "skin"


def test_no_undress_control_and_no_likeness_and_plain_rules():
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    ui = js + "".join(re.findall(r"<h[12]>(.*?)</h[12]>|<p[^>]*>(.*?)</p>", HTML)[0]) + json.dumps(J["names"], ensure_ascii=False)          # what a player sees and can press
    for bad in ("脱", "はだか", "裸", "下着", "水着", "露出", "セクシー", "nude", "undress", "bikini", "lingerie"):
        assert bad not in ui, bad                                                                       # (the rules text that says 'no undress control' is not a control)
    for bad in ("脱", "はだか", "裸", "下着", "水着", "露出", "セクシー", "nude", "bikini", "lingerie"):
        assert bad not in HTML and bad not in json.dumps(J, ensure_ascii=False), bad
    assert any("no undress control" in r for r in J["rules"]) and any("no likeness of anyone" in r for r in J["rules"])
    assert "ぜんぶ おおいます" in HTML and 'hasOwnProperty' not in js
    assert J["defaults_when_missing"] == "face type: egg; wig: bob in a pink hue"


def test_outfit_round_trips_in_the_shared_code_and_bad_values_are_refused():
    s = fresh()
    s["outfit"] = {"coat": 5, "scarf": 3, "extra": 3, "hue1": 359, "hue2": 0}
    s["face"] = 3
    s["wig"] = {"id": 3, "hue": 5, "size": 100, "length": 100, "fav": []}
    s["bag"] = {"points": 2, "owned": ["dice"]}
    s["rumour"] = {"turns": 3, "done": [1]}
    assert sc.decode(sc.encode(s)) == s                                                                   # all five optional parts together
    old = fresh()
    old.pop("outfit")
    assert sc.decode(sc.encode(old))["outfit"] is None
    for mut in (lambda o: o.update(coat=6), lambda o: o.update(scarf=4), lambda o: o.update(extra=-1), lambda o: o.update(hue1=360), lambda o: o.update(hue2=-1), lambda o: o.update(coat=True), lambda o: o.update(coat="1"), lambda o: o.pop("scarf")):
        t = fresh()
        t["outfit"] = {"coat": 1, "scarf": 1, "extra": 1, "hue1": 10, "hue2": 10}
        mut(t["outfit"])
        with pytest.raises(Exception):
            sc.validate(t)


def test_wigs_have_a_back_layer_and_a_front_layer_so_the_face_is_never_hidden():
    by = {w["id"]: w for w in dw.WIGS}
    for wid in ("bob", "long", "wave", "fluffy"):
        assert by[wid]["back"] == 1, wid                                                                    # the big shape goes behind the face
    for wid in ("bob", "long", "wave"):
        assert len(by[wid]["parts"]) == 2                                                                   # and a fringe goes in front
    assert sum(1 for w in dw.WIGS if w.get("back", 0) == 0) == 4                                           # the caps and ornaments are front-only


def test_in_a_real_browser_an_outfit_travels_dashboard_travel_page_outfit_page_and_back():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_outfit_picker.js"), str(NS / "play/outfit_picker.html"), str(NS / "play/fairy_travel_start.html"), str(NS / "play/dashboard_decks.html")], env=env, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["outfitLink"] == "outfit_picker.html" and o["pageLinks"] == ["dashboard_decks.html", "fairy_travel_start.html"]
    assert o["travelOutfitBefore"] == "ふくは まだ えらんで いません。"
    assert "ワンピース" in o["defaultLabel"] and "卵型" in o["defaultLabel"] and "ボブ" in o["defaultLabel"]                  # with no code: egg face, bob wig
    assert "よみこんだ" in o["importMsg"] and "ハート型" in o["label1"] and "大きなリボン" in o["label1"]                       # the face type and the wig came from the codes
    import importlib
    ft = _load("deck/fairy_travel_start.py")
    assert o["faceD"] == ft.FACES[3]["d"] and o["wigBack"] == 0 and o["wigFront"] == 4                              # the bow wig has no back layer: all 4 parts are in front
    assert o["bodyParts1"] > 0 and o["coatFill"] == "hsl(120,60%,60%)" and o["scarfParts"] == 2 and o["extraParts"] == 5 and "ロング コート" in o["label2"]
    assert o["coatCounts"] == [len(c) for c in J["coats"]]                                                  # every outfit draws exactly its parts
    c2 = sc.decode(o["code2"])
    assert c2["outfit"] == {"coat": 1, "scarf": 1, "extra": 1, "hue1": 120, "hue2": 20} and c2["face"] == 3 and c2["wig"]["id"] == 3 and c2["wig"]["hue"] == 120        # the outfit page kept the face and the wig
    assert "こわれて" in o["brokenMsg"] and o["labelAfterBroken"] == o["label2"]
    assert o["travelOutfitAfter"] == "ふく: ロング コート / マフラー: ながい マフラー / かざり: 花かんむり" and o["travelWig"].startswith("ウィッグ: 大きなリボン") and o["travelFace"] == "ハート型"
    assert o["door"] == 1 and o["styleAttrs"] == 0 and o["errs"] == [] and o["externalRequests"] == []


def test_paper_records_the_outfit_page():
    paper = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
    assert all(k in paper for k in ("outfit_picker", "服の選択画面", "かたから足首", "前髪", "層"))
