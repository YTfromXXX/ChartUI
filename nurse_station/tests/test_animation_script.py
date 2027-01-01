import copy
import importlib.util
import json
import pathlib
import xml.etree.ElementTree as ET
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, NS / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


asr, ms = load("deck/animation_script.py", "animation_script"), load("deck/muse_staff.py", "muse_staff")
A = asr.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_script_is_long_valid_and_its_storyboard_is_current():
    assert asr.check(A, STAGE) is True and len(A["shots"]) == 37 and asr.runtime(A) == 235 and asr.runtime(A) >= 200
    assert [x["id"] for x in A["acts"]] == ["prologue", "fez", "judah", "damascus", "byblos", "erhu", "muses", "wall"]
    md = (NS / "deck/gem_red_animation.md").read_text(encoding="utf-8")
    assert md == asr.storyboard(A) and "全37カット・約3分55秒" in md
    for s in A["shots"]:
        assert "| %s |" % s["id"] in md


def test_gem_red_profile_is_a_fictional_adult_with_her_sheet_limits_and_a_code_drawn_look():
    p = A["profile"]
    sheets = json.loads((NS / "play/gem_backstory.json").read_text(encoding="utf-8"))["sheets"]
    assert p["fictional"] and p["adult"] and p["gem"] == "gemRed" and p["wants"] == sheets["red"]["wants"] and p["fears"] == sheets["red"]["fears"]
    assert set(sheets["red"]["limits"]) <= set(p["limits"]) and "持ち主のイラストは使わない" in p["appearance"]["style"] and "コードで描く" in p["appearance"]["style"]
    assert {"花の冠(黄金角の点)", "三本に編んだ髪(交差する線)"} <= set(p["appearance"]["motifs"]) and len(p["travel_cards"]) == 6
    assert [c["stop"] for c in p["travel_cards"]] == ["フェズ", "ユダの地", "ダマスカス", "ビブロス", "二胡と工尺譜", "ミューズの宙づり"]
    pj = json.dumps({k: v for k, v in p.items() if k != "limits"}, ensure_ascii=False)
    for bad in asr.SEXUAL + asr.BLAME:
        assert bad not in pj, bad


def test_the_muses_are_nine_marionettes_on_five_strings_and_nothing_harmful_is_shown():
    assert [m["name"] for m in A["muses"]] == ["カリオペ", "クレイオ", "エウテルペ", "タレイア", "メルポメネ", "テルプシコラ", "エラト", "ポリュヒュムニア", "ウラニア"]
    assert all(m["kind"] == "marionette" and 1 <= m["line_position"] <= 5 and m["ornament"] for m in A["muses"])
    assert "no person is hung, shown hurt or in danger" in A["note"] and "MARIONETTES" in A["note"] and "not horror" in A["note"] and "never from the body of a person" in A["staff"]["note"]
    blob = " ".join(s["visual"] + s["action"] + " ".join(l["text"] for l in s["lines"]) for s in A["shots"])
    for bad in asr.HARM:
        assert bad not in blob, bad
    s33 = {s["id"]: s for s in A["shots"]}["s33"]
    assert "休符" in s33["lines"][0]["text"] and "宙づり" in s33["lines"][0]["text"] and "人物なし" in s33["visual"]


def test_every_factual_caption_is_reported_and_unverified_the_invention_is_labelled_and_the_wall_is_honest():
    by = {s["id"]: s for s in A["shots"]}
    facts = [l["text"] for s in A["shots"] for l in s["lines"] if l["who"] == "luna6" and l["text"].startswith("【報告あり・未確認】")]
    assert len(facts) == 13
    for key in ("創建", "陥落", "建てられ", "文字", "二胡は", "工尺譜は", "ミューズは九人", "グロテスクの語"):
        assert all("報告あり・未確認" in t for t in facts if key in t) and any(key in t for t in facts), key
    assert "想像" in by["s23"]["lines"][0]["text"] and by["s23"]["claims"] == ["c_erhu_gongche"] and "実際の旅の案内ではありません" in by["s15"]["lines"][0]["text"]
    assert "台帳の壁には、まだ一枚も刻めません。" in by["s36"]["lines"][0]["text"] and by["s37"]["rest_offer"] is True
    cl = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    used = {c for s in A["shots"] for c in s["claims"]}
    assert used <= set(cl) and not [c for c in used if cl[c]["status"] == "verified"] and cl["c_erhu_gongche"]["status"] == "unverified" and cl["c_qarawiyyin"]["status"] == "reported"
    assert "oldest continuously operating" in cl["c_qarawiyyin"]["text"] and "without independent verification" in cl["c_qarawiyyin"]["text"]


def test_production_limits_flash_free_short_shots_code_drawn_not_for_driving():
    pr = A["production"]
    assert pr["flash"] is False and pr["reduced_motion"] == "cut" and pr["max_shot_seconds"] == 8 and pr["images"] == "code_drawn" and pr["not_for_driving"] is True and pr["stop"] == "休む"
    assert all(3 <= s["seconds"] <= 8 and s["flash"] is False for s in A["shots"]) and all(len(l["text"]) <= 60 for s in A["shots"] for l in s["lines"])
    assert "点滅なし" in " ".join(s["action"] + s["visual"] for s in A["shots"])


def test_the_muse_staff_svg_is_current_valid_and_has_nine_marionettes():
    text = (NS / "play/muse_staff.svg").read_text(encoding="utf-8")
    assert text == ms.render_svg()
    root = ET.fromstring(text)
    assert root.tag.endswith("svg") and text.count('class="muse"') == 9 and text.count("<line x1=\"20\"") == 5
    for bad in ("<script", "href", "url(", "<image", "onload", "<foreignObject"):
        assert bad not in text, bad
    assert [m for m, _ in ms.ORDER] == [m["id"] for m in A["muses"]] and [p for _, p in ms.ORDER] == [m["line_position"] for m in A["muses"]]


@pytest.mark.parametrize("edit,needle", [
    (lambda a: a["profile"].update(adult=False), "fictional adult"), (lambda a: a["profile"]["limits"].pop(0), "limits"), (lambda a: a["profile"]["appearance"].update(style="写実"), "artwork"),
    (lambda a: a["muses"][0].update(kind="person"), "marionettes"), (lambda a: a["muses"].pop(), "nine Muses"), (lambda a: a["shots"][0].update(flash=True), "no flash"),
    (lambda a: a["shots"][1].update(seconds=12), "3 to 8 seconds"), (lambda a: a["shots"][4]["lines"][0].update(text="【報告あり・未確認】" + "あ" * 60), "bad line"),
    (lambda a: a["shots"][28].update(action="人形が首を吊られる"), "harmful"), (lambda a: a["shots"][12]["lines"][0].update(text="血が流れた"), "banned"),
    (lambda a: a["shots"][2]["lines"][0].update(text="フェズのモスクは857年の創建です。"), "reported|real name"), (lambda a: a["shots"][3]["lines"][0].update(who="red", text="ファーティマは創建者です。"), "real name"),
    (lambda a: a["shots"][5]["lines"][0].update(who="red", text="許さない"), "banned"), (lambda a: a["shots"][22]["lines"][0].update(text="二胡が工尺譜を奏でる。"), "imagination"),
    (lambda a: a["shots"][32]["lines"][0].update(text="吊るされた男は、終わりの札。"), "rest"), (lambda a: a["shots"][35]["lines"][0].update(text="壁には十枚刻めました。"), "honestly"),
    (lambda a: a["shots"][-1].pop("rest_offer"), "rest camp"), (lambda a: a["production"].update(not_for_driving=False), "production limits"), (lambda a: a.update(note="x"), "must state"),
    (lambda a: a["shots"][0].update(claims=["nope"]), "cites a claim"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    a = copy.deepcopy(A)
    edit(a)
    with pytest.raises(asr.ScriptError, match=needle):
        asr.check(a, STAGE)
