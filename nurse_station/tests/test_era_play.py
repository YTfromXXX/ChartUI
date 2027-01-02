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


ep = _load("deck/era_play.py")
J = json.loads((NS / "play/era_play.json").read_text(encoding="utf-8"))
HTML = (NS / "play/era_play.html").read_text(encoding="utf-8")
MD = (NS / "docs/era_play_script.md").read_text(encoding="utf-8")
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
BEATS = [(s["id"], i, b) for s in J["scenes"] for i, b in enumerate(s["beats"])]


def test_committed_files_are_what_the_builders_produce():
    assert J == ep.build() and HTML == ep.html() and MD == ep.markdown(ep.build())
    assert json.loads((NS / "play/art/provenance.json").read_text(encoding="utf-8")) == ep.provenance()


def test_the_script_format_is_valid_and_the_validator_really_rejects_bad_scripts():
    assert J["problems"] == [] and ep.validate(J) == [] and J["format"] == "play-script/1"
    import copy
    bad = copy.deepcopy(J); bad["scenes"][0]["beats"][1]["speaker"] = "nobody"
    assert any("unknown speaker" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); del bad["scenes"][0]["beats"][1]["emotion"]
    assert any("required" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); bad["scenes"][0]["beats"][5]["cue"] = {"banner": "nope"}
    assert any("bad cue" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); bad["characters"][1]["adult"] = False
    assert any("adult" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); bad["scenes"][1]["beats"][0]["line"] = "ここに モンローが いる"
    assert any("banned word" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); bad["characters"].append(dict(bad["characters"][0]))
    assert any("duplicate character" in p for p in ep.validate(bad))


def test_shape_of_the_play():
    assert [s["id"] for s in J["scenes"]] == ["lounge", "lake", "lace"] and len(BEATS) == 22 and [len(s["beats"]) for s in J["scenes"]] == [7, 8, 7]
    assert [c["id"] for c in J["characters"]] == ["era", "haru", "mitsu", "hai", "shekire"] and [c["role"] for c in J["characters"]][1:] == ["エンジニア", "看護師", "妖精", "灰の いとこ"]
    assert all(c["adult"] is True for c in J["characters"])
    cues = [(sid, i, b["cue"]["banner"]) for sid, i, b in BEATS if b.get("cue")]
    assert cues == [("lounge", 5, "manga_top3"), ("lake", 5, "music_top3")] and all(b["speaker"] == "era" for _, _, b in BEATS if b.get("cue"))        # the narrator brings each banner in
    assert {b["emotion"] for _, _, b in BEATS} <= {"calm", "shy", "warm", "earnest", "playful", "gentle"}
    assert J["scenes"][0]["beats"][0]["speaker"] == "era" and J["scenes"][-1]["beats"][-1]["speaker"] == "era" and "休みたいときは、いつでも 休んでね" in J["scenes"][-1]["beats"][-1]["line"]


def test_fiction_rules_no_real_person_no_titles_gentle_romance():
    spoken = "".join(b["line"] + b["stage"] for _, _, b in BEATS) + "".join(s["title"] + s["set"] for s in J["scenes"]) + "".join(c["name"] + c["role"] + c["about"] for c in J["characters"])
    for w in ep.BANNED + ep.REAL:
        assert w not in spoken, w
    assert "『" not in spoken and "』" not in spoken and not re.search(r"[A-Za-z]{4,}", re.sub(r"PC|AI", "", spoken))            # no quoted titles and no foreign names in anything the characters say or are
    assert J["ballots"]["manga_top3"]["preset_titles"] == [] and "no title list and no ranking data" in J["ballots"]["manga_top3"]["note"] and "not artists or songs" in J["ballots"]["music_top3"]["note"]
    assert "今の ランキングも しりません" in HTML and "曲名や 歌手の 名前は ありません" in HTML
    assert any("all characters are adults" in r for r in J["rules"]) and any("no real person speaks or is named" in r for r in J["rules"]) and any("no title of a film, novel or manga" in r for r in J["rules"])
    med = json.dumps(J["scenes"], ensure_ascii=False)
    assert not re.search(r"患者|診断|治療|薬|処方", med)                                                                    # no medical content in the nurse's lines


def test_the_images_are_handled_as_decided():
    i = J["image_handling"]
    assert "NOT embedded" in i["fairy_with_scale_wings"] and "sexualised" in i["fairy_with_scale_wings"] and "sexualised" in i["forest_figure"] and "NOT embedded" in i["estate_caption_photo"] and "not reused" in i["estate_caption_photo"]
    for k in ("ocarinas_photo", "cherry_blossom_lake", "white_lace_building"):
        assert "not stored" in i[k]
    assert "scale-patterned wings and a white flower" in i["fairy_with_scale_wings"] and "鱗もよう" in json.dumps(J["characters"], ensure_ascii=False)
    for n in ("122", "123", "124", "125", "126", "127"):
        assert not list((NS / "play").glob("*%s*" % n))
    assert "<img" not in HTML


def test_ballot_rules_in_python():
    assert ep.check_manga(["a", "", ""]) == (True, "ok") and ep.check_manga([" a ", "b", "c"]) == (True, "ok") and ep.check_manga(["", " "]) == (False, "manga_empty")
    assert ep.check_manga(["x" * 30]) == (True, "ok") and ep.check_manga(["x" * 31]) == (False, "manga_long") and ep.check_manga(["Same", "same"]) == (False, "manga_dup")
    assert ep.check_music("1990年代", ["ロック", "ジャズ", ""]) == (True, "ok") and ep.check_music("", ["ロック"]) == (False, "music_decade") and ep.check_music("1990", ["ロック"]) == (False, "music_decade")
    assert ep.check_music("2000年代", []) == (False, "music_empty") and ep.check_music("2000年代", ["ロック", "ロック"]) == (False, "music_dup") and ep.check_music("2000年代", ["存在しない"]) == (False, "music_empty")
    assert set(ep.MESSAGES) >= {"manga_empty", "manga_long", "manga_dup", "music_decade", "music_dup", "music_empty", "ok"}
    assert len(ep.DECADES) == 7 and ep.DECADES[0] == "1960年代" and ep.DECADES[-1] == "2020年代" and len(ep.GENRES) == 12 and len(set(ep.GENRES)) == 12


def test_page_csp_and_code_hygiene():
    css = re.search(r"<style>(.*?)</style>", HTML, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    h = lambda s: "sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    csp = re.search(r'Content-Security-Policy" content="(.*?)"', HTML).group(1)
    assert "default-src 'none'" in csp and "style-src '%s'" % h(css) in csp and "script-src '%s'" % h(js) in csp and "connect-src" not in csp
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "setTimeout", "setInterval", "localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "WebSocket", "navigator.", "location", "FileReader", "clipboard"):
        assert bad not in js, bad
    assert " style=" not in HTML and "<link" not in HTML and "https://" not in HTML
    assert json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S).group(1)) == J


def test_page_in_a_real_browser():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    env = dict(os.environ, NODE_PATH=npm)
    if subprocess.run([node, "-e", "require('playwright')"], env=env, capture_output=True, text=True).returncode != 0:
        pytest.skip("playwright is not available")
    r = subprocess.run([node, str(NS / "tests/e2e_era_play.js"), str(NS / "play/era_play.html")], env=env, capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    M = J["messages"]
    assert o["errs"] == [] and o["externalRequests"] == []
    assert o["bannersAt"] == ["6 / 22", "13 / 22"] and o["lastButton"] == 1 and o["restart"] == "1 / 22"                      # banners only at the two cues
    assert o["speakers"][0].startswith("ERA") and o["speakers"][1].startswith("ハル") and o["speakers"][2].startswith("ミツ") and o["speakers"][8].startswith("灰") and o["speakers"][9].startswith("シェキレ")
    assert o["scenes"] == ["夜明けの 休憩室", "桜の 湖の 夜明け", "白い レースの 建物の 前"]
    assert (o["mangaEmpty"], o["mangaLong"], o["mangaDup"], o["mangaOk"]) == (M["manga_empty"], M["manga_long"], M["manga_dup"], M["ok"])
    assert "すきな 漫画 TOP3" in o["mangaBanner"] and "1い  テスト作品A" in o["mangaBanner"] and "2い  テスト作品B" in o["mangaBanner"] and "Same" not in o["mangaBanner"] and o["bannerGone"] == 0 and o["bannerOffCue"] == 0 and o["inputsEmpty"] is True
    assert o["keptAfterLong"] == "あ" * 31 and o["keptAfterDup"] == ["Same", "same"] and o["keptDecade"] == "1990年代" and o["keptGenres"] == ["ロック", "ロック"]      # what was typed or chosen is kept after an error
    assert o["at13"] == "13 / 22" and (o["musicDecade"], o["musicEmpty"], o["musicDup"], o["musicOk"]) == (M["music_decade"], M["music_empty"], M["music_dup"], M["ok"])
    assert "1990年代" in o["musicBanner"] and "1い  ロック" in o["musicBanner"] and "2い  ジャズ" in o["musicBanner"] and "3い  クラシック" in o["musicBanner"]
    assert "やすんでいるよ" in o["rest"] and o["bg"].startswith('url("blob:') and o["notImage"] == "がぞうの ファイルを えらんでね。" and o["scene"] == "pastel"
    want = {a: len('url("data:image/webp;base64,%s")' % base64.b64encode((NS / f).read_bytes()).decode("ascii")) for a, f in ep.ART.items()}
    assert o["bgLens"] == [want["art1"], want["art2"], want["art1"]]                                              # lounge, lake, lace: the owner's drawings are the backgrounds
    assert o["bgAfter"].startswith('url("data:image/webp;base64,') and o["bgAfterLen"] == want["art2"] and o["bgStillLen"] == want["art2"]     # 'remove' and a refused file bring back the scene's drawing, never a blank


def test_the_owners_two_drawings_are_adopted_as_backgrounds_with_a_provenance_record():
    import copy
    pr = json.loads((NS / "play/art/provenance.json").read_text(encoding="utf-8"))
    assert [a["id"] for a in pr["assets"]] == ["art1", "art2"] and J["backgrounds"] == {"lounge": "art1", "lake": "art2", "lace": "art1"} == pr["backgrounds"]
    for a in pr["assets"]:
        b = (NS / a["file"]).read_bytes()
        assert hashlib.sha256(b).hexdigest() == a["sha256"] and len(b) == a["bytes"] and (a["width"], a["height"]) == (768, 1024) and b[:4] == b"RIFF" and b[8:12] == b"WEBP" and a["animated"] is False
    assert {a["id"] for a in J["art"]} == {"art1", "art2"} and pr["contains_people"] is False and pr["contains_text"] is False
    assert "cannot be checked from here" in pr["note"] and "nobody else's rights were checked" in pr["note"] and "removed" in pr["note"] and "not re-encoded" in pr["note"]
    art = json.loads(re.search(r'<script type="application/json" id="art">(.*?)</script>', HTML, re.S).group(1))
    assert set(art) == {"art1", "art2"}
    for a in pr["assets"]:
        assert art[a["id"]].startswith("data:image/webp;base64,") and base64.b64decode(art[a["id"]].split("base64,", 1)[1]) == (NS / a["file"]).read_bytes()      # the page holds the owner's bytes unchanged
    code = re.search(r"<script>(.*?)</script>", HTML, re.S).group(1)
    assert "base64," not in code and len(HTML) < 700_000
    assert "背景の絵は、オーナーが以前 iPad で描いた作品です(オーナーの希望で採用)" in HTML and "img-src blob: data:" in HTML
    assert "ADOPTED as the scene backgrounds, as asked" in J["image_handling"]["owner_ipad_art"]
    bad = copy.deepcopy(J); bad["backgrounds"]["lake"] = "art9"
    assert any("background" in p for p in ep.validate(bad))
    bad = copy.deepcopy(J); del bad["backgrounds"]["lace"]
    assert any("background" in p for p in ep.validate(bad))


def test_paper_records_the_play_the_ballots_and_the_unused_images():
    for need in ("era_play", "投票用紙バナー", "漫画のタイトル", "台本", "性的に強調", "PC と AI"):
        assert need in PAPER
