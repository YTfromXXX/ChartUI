import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("deck_plan", NS / "deck/deck_plan.py")
dp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(dp)
PLAN = dp.load()
API = json.loads((NS / "play/ch7_api_plan.json").read_text(encoding="utf-8"))
CH = {i["n"]: i for i in PLAN["chapter7"]}


def test_chapter_7_is_written_out_as_clicks_151_to_175_and_the_deck_is_valid():
    assert dp.check(PLAN) is True
    assert list(CH) == list(range(151, 176)) and PLAN["sections"][6]["detail"] == "detailed" and PLAN["sections"][7]["detail"] == "detailed"
    assert all(1 <= len(i["text"]) <= 60 for i in CH.values()) and {i["backdrop"] for i in CH.values()} == {"red_port"}
    assert CH[151]["kind"] == "narration" and "第7章 いたわり: 赤い港の姿" in CH[151]["note"]


def test_each_click_carries_the_api_and_speaker_of_the_api_plan_and_says_it_is_an_assumption():
    assert [(c["n"], c["speaker"], c["api"]) for c in API["clicks"]] == [(i["n"], i["speaker"], i["api"]) for i in CH.values()]
    from collections import Counter
    assert Counter(i["speaker"] for i in CH.values()) == {"luna6": 5, "red": 4, "blue": 4, "green": 4, "yellow": 4, "purple": 4}
    assert all("想定" in i["text"] for i in CH.values())
    for c in API["clicks"]:
        assert PLAN["characters"][c["speaker"]]
    llm = [i for i in CH.values() if i["speaker"] == "luna6"]
    assert [i["n"] for i in llm] == [151, 157, 163, 169, 175] and all("鍵" in CH[n]["text"] for n in (151, 157, 163, 169))


def test_the_nurse_interview_has_four_rounds_and_answers_are_never_saved():
    rounds = [n for n, i in CH.items() if i["input"]["type"] == "reflect"]
    assert rounds == [155, 160, 165, 170]
    for k, n in enumerate(rounds):
        w = CH[n]["input"]["what"]
        assert "ナース SUPERGENESIS-xlv の問診 %d/4" % (k + 1) in w and "答えは保存しない" in w
    spec = json.loads((NS / "play/ch7_prewriting.json").read_text(encoding="utf-8"))
    assert spec["rounds"] == 4 and "never saved" in spec["note"]


def test_choices_are_three_equal_options_with_rest_none_preselected_and_the_memo_is_optional_and_local():
    for n in (157, 163, 169):
        inp = CH[n]["input"]
        assert inp["type"] == "choice" and [o["id"] for o in inp["options"]] == ["red", "blue", "rest"] and "preselected" not in inp
    m = CH[172]["input"]
    assert m["type"] == "memo" and "200字以内" in m["what"] and "この画面の中だけ" in m["what"] and "個人情報不可" in m["what"] and "書かなくてもよい" in m["what"]


def test_rest_offers_at_160_170_and_175_and_the_last_line_says_to_rest():
    assert [n for n, i in CH.items() if i.get("rest_offer")] == [160, 170, 175] and "休んでください" in CH[175]["text"] and CH[175]["image"] == "ch7_end"


def test_chapter_7_never_asks_for_a_key_never_trades_and_has_no_pressure_medical_or_real_person_wording():
    blob = " ".join(i["text"] + i.get("note", "") for i in CH.values())
    for w in ("鍵を入力", "キーを入力", "購入", "売る", "買う", "投資", "@") + dp.PRESSURE + tuple(PLAN["guards_medical"]["banned"]) + dp.REAL + dp.FILM:
        assert w not in blob, w
    assert "読むだけ" in CH[154]["text"] and "取引はしません" in CH[166]["text"] and "財布はありません" in CH[172]["text"] and "鍵は、ここに入れません" in CH[157]["text"]


def test_visuals_are_code_drawn_flash_free_and_cut_under_reduced_motion():
    for i in CH.values():
        if i.get("image"):
            assert PLAN["images"][i["image"]]["source"] == "code_drawn"
        if i.get("animation"):
            a = PLAN["animations"][i["animation"]]
            assert a["flashes"] == 0 and a["reducedMotion"] == "cut" and a["durationMs"] <= 800
    assert {i["animation"] for i in CH.values() if i.get("animation")} == {"red_port_lights", "lamp_dim"}
    assert {"red_port", "harbour_ward", "ch7_end"} <= {i["image"] for i in CH.values() if i.get("image")}


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter7"].pop(), "151..175"), (lambda p: p["chapter7"][3].update(api="nope"), "API and the speaker"), (lambda p: p["chapter7"][3].update(speaker="red"), "API and the speaker"),
    (lambda p: p["chapter7"][3].update(text="読むだけです。"), "想定"), (lambda p: p["chapter7"][0].update(note="題"), "title card"), (lambda p: p["chapter7"][4]["input"].update(what="問診"), "interview rounds"),
    (lambda p: p["chapter7"][4]["input"].update(what=p["chapter7"][4]["input"]["what"].replace("答えは保存しない", "")), "interview rounds"),
    (lambda p: p["chapter7"][6]["input"]["options"].pop(), "3 equal"), (lambda p: p["chapter7"][9].pop("rest_offer"), "rest offer"), (lambda p: p["chapter7"][3].update(text="鍵を入力してください(想定)"), "never asks for a key"),
    (lambda p: p["chapter7"][3].update(text="今すぐ読んでください(想定)"), "pressure"), (lambda p: p["chapter7"][3].update(animation="nope"), "animation must be known"),
    (lambda p: p["chapter7"][3].update(image="nope"), "code-drawn"), (lambda p: p["chapter7"][3].update(backdrop="archive_hall"), "red port"), (lambda p: p["sections"][6].update(detail="outline"), "detailed"),
    (lambda p: p["chapter7"][3].update(text="x" * 61), "1-60"),
])
def test_the_deck_checker_rejects_unsafe_chapter_7_variants(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)
