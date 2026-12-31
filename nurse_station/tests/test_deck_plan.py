import copy
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("deck_plan", NS / "deck/deck_plan.py")
dp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dp)
PLAN = dp.load()


def test_plan_is_200_clicks_in_8_chapters_with_chapter_1_written_out():
    assert dp.check(PLAN) is True and sum(s["clicks"] for s in PLAN["sections"]) == 200 and len(PLAN["chapter1"]) == 25
    assert [s["detail"] for s in PLAN["sections"]] == ["detailed"] + ["outline"] * 7 and PLAN["deck"]["slide_per_click"] is True
    assert [s["act"] for s in PLAN["sections"]] == ["ki", "ki", "sho", "sho", "ten", "ten", "ketsu", "ketsu"]


def test_chapter_1_starts_with_blue_s_story_and_uses_each_kind_of_scene():
    items = PLAN["chapter1"]
    kinds = {i["kind"] for i in items}
    assert kinds == {"narration", "image_only", "animation", "input", "board", "pair_chat"}
    assert items[0]["kind"] == "image_only" and items[0]["image"] == "logo_solitaire200" and (NS / "solitaire200/logo.svg").exists()
    assert {i["speaker"] for i in items} == {"none", "luna6", "blue"} and any(i["speaker"] == "blue" and i["kind"] == "narration" for i in items)
    assert [i["n"] for i in items if i.get("rest_offer")] == [10, 20, 25]


def test_inputs_are_declared_and_nothing_collects_personal_data():
    for it in PLAN["chapter1"]:
        assert it["input"]["type"] in PLAN["input_types"]
    assert {i["input"]["type"] for i in PLAN["chapter1"]} == {"click", "reflect", "choice", "board_click"}
    assert PLAN["input_types"]["reflect"].startswith("考えるだけ") and "個人情報不可" in PLAN["input_types"]["memo"]
    choice = [i for i in PLAN["chapter1"] if i["input"]["type"] == "choice"][0]["input"]
    assert [o["id"] for o in choice["options"]] == ["listen", "reflect", "rest"] and "preselected" not in choice
    assert "ペアドライバー" in PLAN["note"] and "assumption" in PLAN["note"]


def test_images_are_code_drawn_and_animations_are_short_flash_free_and_cut_for_reduced_motion():
    assert all(v["source"] == "code_drawn" for v in PLAN["images"].values())
    for a in PLAN["animations"].values():
        assert a["durationMs"] <= 800 and a["flashes"] == 0 and a["reducedMotion"] == "cut"
    used = {i["animation"] for i in PLAN["chapter1"] if i["kind"] == "animation"}
    assert used == {"card_fan_in", "card_flip_question", "ink_ripple"} and used <= set(PLAN["animations"])


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["sections"].pop(), "8 sections"), (lambda p: p["sections"][1].update(clicks=24), "8 sections"), (lambda p: p["deck"].update(clicks=100), "200 clicks"),
    (lambda p: p["chapter1"].pop(), "1..25"), (lambda p: p["chapter1"][2].update(text="x" * 61), "1-60"), (lambda p: p["chapter1"][2].update(text="<b>x</b>"), "1-60"),
    (lambda p: p["chapter1"][2].update(speaker="nobody"), "bad kind"), (lambda p: p["chapter1"][1].update(text="hello"), "carry no text"),
    (lambda p: p["images"]["window_lights"].update(source="owner_supplied"), "code-drawn"), (lambda p: p["animations"]["ink_ripple"].update(durationMs=2000), "<=800"),
    (lambda p: p["animations"]["ink_ripple"].update(flashes=3), "flash-free"), (lambda p: p["animations"]["ink_ripple"].update(reducedMotion="fade"), "flash-free"),
    (lambda p: p["chapter1"][16]["input"]["options"].pop(), "3 equal"), (lambda p: p["chapter1"][16]["input"]["options"].__setitem__(2, {"id": "other", "label": "x"}), "includes rest"),
    (lambda p: p["chapter1"][16]["input"].update(preselected="listen"), "preselected"), (lambda p: p["chapter1"][9].pop("rest_offer"), "rest offer"),
    (lambda p: p["chapter1"][2].update(text="今すぐ進まないと後悔します"), "pressure"), (lambda p: p["chapter1"][2].update(text="ウォーホルが語る"), "real person"),
    (lambda p: p["chapter1"][12].update(game="nope"), "unknown mini game"), (lambda p: p["chapter1"][2].update(backdrop="photo"), "bad kind"),
    (lambda p: p.update(note="plan"), "must state"), (lambda p: p["sections"][3].update(act="ten"), "ki, sho"), (lambda p: p["chapter1"][0].update(kind="narration"), "bad kind|spoken line|title card"),
])
def test_the_checker_rejects_unsafe_or_broken_plans(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)


def test_storyboard_markdown_is_current_and_covers_every_click_and_chapter():
    md = (NS / "deck/storyboard.md").read_text(encoding="utf-8")
    assert md == dp.storyboard(PLAN) + "" or md.rstrip() == dp.storyboard(PLAN).rstrip()
    for n in range(1, 26):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for ch in range(2, 9):
        assert "| ch%d |" % ch in md
    assert "休む案内を出す" in md and "マジックムーブ" in md


def test_index_lists_only_paths_that_exist():
    idx = (NS / "INDEX.md").read_text(encoding="utf-8")
    paths = re.findall(r"^- `([^`]+)`", idx, re.M)
    paths = [p for p in paths if "/" in p or "." in p]
    assert len(paths) >= 20
    relocated = {"github/nurse_station.yml": NS.parent / ".github/workflows/nurse_station.yml"}          # the export moves the CI file
    missing = [p for p in paths if not (NS / p).exists() and not (p in relocated and relocated[p].exists()) and not p.startswith(("python ", "nurse_station/"))]
    assert missing == []
    assert "移動していません" in idx and "生成物" in idx
