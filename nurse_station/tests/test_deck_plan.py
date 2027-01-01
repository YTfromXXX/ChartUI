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
    assert [s["detail"] for s in PLAN["sections"]] == ["detailed"] * 8 and PLAN["deck"]["slide_per_click"] is True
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
    for n in range(151, 176):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(176, 201):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    assert "## 第8章 札を並べる: 今夜はここまで" in md and "骨子" not in md.split("## ルート表示")[0].split("## 第8章")[1]
    assert md == dp.storyboard(PLAN) + "" or md.rstrip() == dp.storyboard(PLAN).rstrip()
    for n in range(1, 26):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(26, 51):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(51, 76):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(76, 101):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(101, 126):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
    for n in range(126, 151):
        assert re.search(r"^\| %d \|" % n, md, re.M), n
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


def test_chapter_2_is_written_out_with_the_weather_demo_label_and_gap_and_pending_cards():
    ch2 = PLAN["chapter2"]
    assert [i["n"] for i in ch2] == list(range(26, 51)) and ch2[0]["kind"] == "image_only" and ch2[-1]["rest_offer"] is True
    assert [i["n"] for i in ch2 if i.get("rest_offer")] == [30, 40, 50]
    weather = [i for i in ch2 if i.get("weather")]
    assert [i["n"] for i in weather] == [27, 28, 47] and all(("デモ" in (i["text"] or "")) or "DEMO" in i["note"] for i in weather)
    assert {i["kind"] for i in ch2} == {"narration", "image_only", "animation", "input", "board", "pair_chat"}
    assert {i["game"] for i in ch2 if i["kind"] == "board"} == {"solitaire_lay", "pairs_match"}
    tl = [i for i in ch2 if i["kind"] == "pair_chat"][0]
    assert [o["id"] for o in tl["input"]["options"]] == ["mood_quiet", "mood_slow", "rest"] and "ドライバー" in tl["role"] and "ナビゲーター" in tl["role"]
    text = " ".join(i["text"] or "" for i in ch2)
    assert "開いていない出典は" in text and "空白の札" in text                              # the ledger's rules turned into scenes
    assert "曲名" in tl["input"]["what"] and "保存はしません" in text


def test_route_hud_shows_pace_and_order_never_right_or_wrong_and_the_weather_slot_is_unintegrated():
    h = PLAN["route_hud"]
    assert set(h["route"]["states"]) == {"on_course", "resting", "paused"} and "never right or wrong" in h["route"]["meaning"]
    assert {"off_route", "wrong", "best"} <= set(h["route"]["no_state_for"])
    w = h["weather"]
    assert w["slot"]["status"] == "not_integrated" and w["slot"]["verified"] is False and w["label"] == "DEMO" and "meteum.ai" in w["slot"]["named_by_owner"]
    assert "not found in a search" in w["slot"]["note"] and "no scraping" in w["slot"]["note"]
    assert "not for use while driving" in h["driving_safety"]
    assert not [i for i in PLAN["chapter1"] + PLAN["chapter2"] if "最適" in json.dumps(i, ensure_ascii=False) or "正解" in json.dumps(i, ensure_ascii=False)]


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter2"].pop(), "26..50"), (lambda p: p["chapter2"][1].update(text="天気予報です。晴れ。"), "DEMO"),
    (lambda p: p["route_hud"]["weather"]["slot"].update(status="connected"), "unintegrated"), (lambda p: p["route_hud"]["weather"].update(label="LIVE"), "unintegrated"),
    (lambda p: p["route_hud"]["route"]["states"].append("off_route"), "never right or wrong"), (lambda p: p["route_hud"].update(driving_safety="fine"), "driving safety"),
    (lambda p: p["chapter2"][4].pop("rest_offer"), "rest offer"), (lambda p: p["chapter2"][-1].pop("rest_offer"), "rest offer|closes"),
    (lambda p: p["sections"][1].update(detail="outline"), "detailed"),
])
def test_the_checker_rejects_broken_chapter_2_and_route_rules(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)


def test_chapter_3_is_written_out_with_bellini_as_a_reported_subject_and_fictional_speakers():
    ch3 = PLAN["chapter3"]
    assert [i["n"] for i in ch3] == list(range(51, 76)) and ch3[0]["kind"] == "image_only" and [i["n"] for i in ch3 if i.get("rest_offer")] == [60, 70, 75]
    assert {i["kind"] for i in ch3} == {"narration", "image_only", "animation", "input", "board", "pair_chat"}
    assert {i["speaker"] for i in ch3} >= {"orso", "giusto", "bianca", "guest", "blue", "luna6"}
    for i in ch3:
        text = i["text"] or ""
        if any(r in text for r in dp.REAL):
            assert i["speaker"] == "luna6" and "報告あり" in text                                  # real names only in the narrator's reported captions
    assert [i["n"] for i in ch3 if "ベッリーニ" in (i["text"] or "")] == [56, 67] and "ティツィアーノ" in ch3[16]["text"]
    assert all(c in PLAN["characters"] for c in ("orso", "giusto", "bianca")) and "架空" in PLAN["characters"]["orso"]
    assert {"hands_pass", "print_run", "lineage_lines"} <= set(PLAN["animations"]) and all(PLAN["animations"][a]["durationMs"] <= 800 for a in ("hands_pass", "print_run", "lineage_lines"))


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter3"].pop(), "51..75"), (lambda p: p["chapter3"][1].update(text="ベッリーニが語る"), "outside a reported caption"),
    (lambda p: p["chapter3"][6].update(text="ベッリーニの話だ"), "outside a reported caption"), (lambda p: p["chapter3"][5].update(text="ベッリーニは多くの弟子を育てた。"), "outside a reported caption"),
    (lambda p: p["chapter3"][9].pop("rest_offer"), "rest offer"), (lambda p: p["chapter3"][-1].pop("rest_offer"), "rest offer|closes"),
    (lambda p: p["chapter3"][2].update(animation="nope"), "animation must be known"), (lambda p: p["sections"][2].update(detail="outline"), "detailed"),
])
def test_the_checker_rejects_broken_chapter_3(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)


def test_chapter_4_is_the_long_first_half_conversation_with_four_speaking_cats_and_a_fictional_friar():
    ch4 = PLAN["chapter4"]
    assert [i["n"] for i in ch4] == list(range(76, 101)) and ch4[0]["kind"] == "image_only" and [i["n"] for i in ch4 if i.get("rest_offer")] == [80, 90, 100]
    speakers = [i["speaker"] for i in ch4 if i["kind"] == "narration"]
    assert {"snow", "leo", "petra", "yona", "rucio", "luna6"} <= set(speakers) and len([s for s in speakers if s != "luna6"]) >= 12
    assert "創作" in ch4[1]["text"] and all("架空" in PLAN["characters"][c] for c in ("rucio", "snow", "leo", "petra", "yona"))
    stage = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
    claims = {c for i in ch4 for c in i.get("claims", [])}
    assert claims <= set(stage["claims"]) and {"c_seneca_astra", "c_seneca_time", "c_mark_relics", "c_aaron_rod", "c_tarot_origin", "c_mark_features", "c_virgil_astra", "c_pacioli"} <= claims
    assert [i["text"] for i in ch4 if i["n"] == 84] == ["Non est ad astra mollis e terris via."]
    assert {i["kind"] for i in ch4} == {"narration", "image_only", "animation", "board", "pair_chat"} and ch4[-1]["n"] == 100 and PLAN["deck"]["clicks"] == 200


def test_tarot_and_scripture_lines_are_labelled_and_the_cat_choice_is_neutral():
    ch4 = {i["n"]: i for i in PLAN["chapter4"]}
    for n in (83, 88, 91, 92, 96, 98):
        assert ch4[n]["speaker"] == "luna6" and "報告あり・未確認" in ch4[n]["text"]
    assert "連想" in ch4[97]["text"] and "連想は主張ではありません" in ch4[98]["text"] and "未確認" in ch4[93]["text"]
    choice = ch4[94]["input"]
    assert [o["id"] for o in choice["options"]] == ["cat_snow", "cat_leo", "rest"] and "preselected" not in choice and "語りの順番にだけ" in choice["what"]


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter4"].pop(), "76..100"), (lambda p: p["chapter4"][4].pop("rest_offer"), "rest offer"), (lambda p: p["chapter4"][-1].pop("rest_offer"), "rest offer|closes"),
    (lambda p: p["chapter4"][3].update(text="ヴェロネーゼが語る"), "outside a reported caption"), (lambda p: p["chapter4"][3].update(text="今すぐ並べないと後悔します"), "pressure"),
    (lambda p: p["chapter4"][18]["input"]["options"].pop(), "3 equal"), (lambda p: p["sections"][3].update(detail="outline"), "detailed"), (lambda p: p["chapter4"][10].update(animation="nope"), "animation must be known"),
])
def test_the_checker_rejects_broken_chapter_4(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)


def test_chapter_5_is_the_meeting_of_red_and_blue_consistent_with_their_sheets():
    ch5 = PLAN["chapter5"]
    assert [i["n"] for i in ch5] == list(range(101, 126)) and ch5[0]["kind"] == "image_only" and [i["n"] for i in ch5 if i.get("rest_offer")] == [110, 120, 125]
    assert {i["kind"] for i in ch5} == {"narration", "image_only", "animation", "input", "board", "pair_chat"}
    assert {i["speaker"] for i in ch5} == {"none", "luna6", "blue", "red"}
    sheets = json.loads((NS / "play/gem_backstory.json").read_text(encoding="utf-8"))["sheets"]
    red = " ".join(i["text"] for i in ch5 if i["speaker"] == "red")
    blue = " ".join(i["text"] for i in ch5 if i["speaker"] == "blue")
    for bad in ("復讐", "許さない", "憎", "殺", "罰を"):                       # red's limits: no revenge, no blaming a person or a profession
        assert bad not in red, bad
    assert "責めたいのは、人ではなくて、聞かれなかったこと" in red and "責める札は、ここには置かない" in red and "想像" in red
    for bad in ("知らなかったから仕方", "悪くない", "関係ない"):              # blue's limits: no excuses
        assert bad not in blue, bad
    assert "償いを免れる理由" in blue and set(sheets) == {"red", "blue"} and "復讐を語らない" in sheets["red"]["limits"] and "言い訳を語らない" in sheets["blue"]["limits"]


def test_chapter_5_cinema_is_a_mood_only_and_foreshadows_the_consent_scene_without_naming_anyone():
    ch5 = {i["n"]: i for i in PLAN["chapter5"]}
    img = PLAN["images"]["seaside_cinema"]
    assert img["source"] == "code_drawn" and "雰囲気だけ" in img["description"] and "実在の作品の場面ではない" in img["description"]
    assert ch5[120]["claims"] == ["c_hanaoka_anesthesia"] and "報告あり・未確認" in ch5[120]["text"] and "江戸の外科医" in ch5[120]["text"]
    blob = json.dumps(PLAN["chapter5"], ensure_ascii=False)
    for bad in dp.REAL + dp.FILM:
        assert bad not in blob, bad
    assert PLAN["animations"]["dusk_light"]["flashes"] == 0 and PLAN["animations"]["two_cards_meet"]["durationMs"] <= 800
    choice = ch5[111]["input"]
    assert [o["id"] for o in choice["options"]] == ["near", "far", "rest"] and "preselected" not in choice and "語りの間の取り方にだけ" in choice["what"]
    stage = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
    assert all(c in stage["claims"] for i in PLAN["chapter5"] for c in i.get("claims", []))


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter5"].pop(), "101..125"), (lambda p: p["chapter5"][9].pop("rest_offer"), "rest offer"), (lambda p: p["chapter5"][-1].pop("rest_offer"), "rest offer|closes"),
    (lambda p: p["chapter5"][19].update(text="華岡青洲の話を聞きます。"), "outside a reported caption"), (lambda p: p["chapter5"][5].update(text="今すぐ会わないと後悔します"), "pressure"),
    (lambda p: p["chapter5"][10]["input"]["options"].pop(), "3 equal"), (lambda p: p["sections"][4].update(detail="outline"), "detailed"), (lambda p: p["chapter5"][4].update(animation="nope"), "animation must be known"),
])
def test_the_checker_rejects_broken_chapter_5(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)


def test_chapter_6_the_guest_compares_ways_of_drawing_the_body_and_writing_sound_without_ranking_or_claiming_effects():
    ch6 = PLAN["chapter6"]
    assert [i["n"] for i in ch6] == list(range(126, 151)) and ch6[0]["kind"] == "image_only" and [i["n"] for i in ch6 if i.get("rest_offer")] == [130, 140, 150]
    assert {i["kind"] for i in ch6} == {"narration", "image_only", "animation", "input", "board", "pair_chat"} and {i["speaker"] for i in ch6} >= {"guest", "luna6", "red", "blue", "none"}
    text = " ".join(i["text"] or "" for i in ch6)
    assert "どの見方が正しいかは、決めません" in text and "地図は、描かなかった場所を、持つ" in text and "欠点ではなく、地図の性格" in text
    for bad in PLAN["guards_medical"]["banned"] + ["優れ", "劣っ", "本物の医学", "迷信"]:
        assert bad not in text, bad
    assert "never claims an effect" in PLAN["guards_medical"]["rule"] and "no tradition is ranked" in PLAN["guards_medical"]["note"]


def test_chapter_6_reported_captions_carry_the_ledger_claims_and_the_memo_is_local_and_optional():
    ch6 = {i["n"]: i for i in PLAN["chapter6"]}
    cited = {133: "c_neijing", 135: "c_canon_avicenna", 139: "c_staff_notation", 141: "c_guidonian_hand", 143: "c_gongche", 144: "c_hamparsum", 145: "c_hamparsum"}
    stage = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
    for n, c in cited.items():
        assert ch6[n]["speaker"] == "luna6" and "報告あり・未確認" in ch6[n]["text"] and ch6[n]["claims"] == [c] and c in stage["claims"]
    memo = ch6[148]["input"]
    assert memo["type"] == "memo" and "200字以内" in memo["what"] and "個人情報不可" in memo["what"] and "書かなくてもよい" in memo["what"]
    choice = ch6[147]["input"]
    assert [o["id"] for o in choice["options"]] == ["map_east", "map_west", "rest"] and "preselected" not in choice and "語りの順番にだけ" in choice["what"]
    assert "未調査" in ch6[127]["text"] and ch6[127]["claims"] == ["c_constantinople_istanbul"] and PLAN["animations"]["frame_overlay"]["flashes"] == 0


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter6"].pop(), "126..150"), (lambda p: p["chapter6"][4].pop("rest_offer"), "rest offer"), (lambda p: p["chapter6"][-1].pop("rest_offer"), "rest offer|closes"),
    (lambda p: p["chapter6"][5].update(text="この見方は、病気が治ります。"), "effect, treatment or diagnosis"), (lambda p: p["chapter6"][5].update(text="この療法には、効果があります。"), "effect, treatment or diagnosis|real person"),
    (lambda p: p["chapter6"][6].update(text="診断の図は、正確です。"), "effect, treatment or diagnosis"), (lambda p: p["chapter6"][3].update(animation="nope"), "animation must be known"),
    (lambda p: p["sections"][5].update(detail="outline"), "detailed"), (lambda p: p["chapter6"][21]["input"]["options"].pop(), "3 equal"),
    (lambda p: p["chapter6"][7].update(text="ヴェロネーゼが語る"), "outside a reported caption"),
])
def test_the_checker_rejects_broken_chapter_6_and_medical_claims(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)
