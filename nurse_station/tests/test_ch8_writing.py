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
CH = {i["n"]: i for i in PLAN["chapter8"]}
MAIL = json.loads((NS / "play/mail_exchange.json").read_text(encoding="utf-8"))
NP = json.loads((NS / "play/narrator_positions.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))


def test_chapter_8_is_written_out_as_clicks_176_to_200_and_the_whole_deck_is_valid():
    assert dp.check(PLAN) is True
    assert list(CH) == list(range(176, 201)) and [s["detail"] for s in PLAN["sections"]] == ["detailed"] * 8
    assert sum(len(PLAN["chapter%d" % k]) for k in range(1, 9)) == 200 and all(len(i["text"] or "") <= 60 for i in CH.values())
    assert CH[176]["image"] == "ch8_title" and CH[200]["image"] == "ch8_end" and [n for n, i in CH.items() if i.get("rest_offer")] == [180, 190, 200]


def test_one_voice_choice_with_rest_none_preselected_and_variants_from_the_narrator_positions():
    c = CH[177]["input"]
    assert c["type"] == "choice" and [o["id"] for o in c["options"]] == ["older_voice", "younger_voice", "rest"] and "preselected" not in c and "選ばなくても、進みます" in CH[177]["text"]
    v = {x["id"]: x["line"] for x in NP["narration_settings"]["voices"]}
    assert CH[178]["voice_variants"] == {"older_voice": v["older_voice"], "younger_voice": v["younger_voice"]}
    assert "まだ一枚も刻めていません" in CH[178]["text"] and "年齢を決めない声" in CH[177]["note"]


def test_blue_keeps_the_most_lines_and_her_problem_is_the_empty_wall_and_the_honest_reported_card():
    from collections import Counter
    n = Counter(i["speaker"] for i in CH.values())
    assert n["blue"] == 4 and n["red"] == 2 and n["purple"] == 2 and n["luna6"] == 11 and n["obaa"] == 2 and n["mago"] == 1 and n["haha"] == 1
    assert [k for k, i in CH.items() if i["speaker"] == "blue"] == [178, 179, 195, 199] and "蛇のまま" in CH[199]["text"] and "「報告」" in CH[199]["text"]
    assert not [c for c in LEDGER["claims"] if c["status"] == "verified"]


def test_graves_of_many_countries_and_eras_are_reported_claims_unverified_and_no_form_is_ranked():
    for n, cid in ((181, "c_tomb_forms"), (182, "c_gorinto"), (183, "c_tomb_forms")):
        assert "報告あり・未確認" in CH[n]["text"] and CH[n]["claims"] == [cid]
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert by["c_gorinto"]["status"] == by["c_grave_visits"]["status"] == by["c_tomb_forms"]["status"] == "reported" and by["c_tomb_gap"]["status"] == "search-gap"
    assert all(c in STAGE["claims"] and STAGE["claims"][c]["status"] == "unchecked" for c in by if c.startswith(("c_gorinto", "c_grave", "c_tomb")))
    assert "優劣はありません" in CH[183]["text"] and CH[181]["image"] == "grave_forms" and "優劣はつけない" in CH[181]["note"]
    assert "地・水・火・風・空" in CH[182]["text"]


def test_the_family_goes_first_to_give_water_then_the_two_flower_choices_come():
    assert CH[184]["speaker"] == "luna6" and "最初にお水" in CH[184]["text"] and "(創作)" in CH[184]["text"] and CH[184]["image"] == "cedar_graves"
    assert [CH[n]["speaker"] for n in (185, 186, 187, 188)] == ["obaa", "mago", "haha", "obaa"] and "お水" in CH[185]["text"] and "お水" in CH[188]["text"] and "名前" in CH[188]["text"]
    assert "しゃがんで" in CH[187]["text"] and "苔を傷つけない" in CH[186]["text"] and CH[185]["claims"] == ["c_grave_visits"] and CH[191]["claims"] == ["c_grave_visits"]
    assert {CH[n]["backdrop"] for n in range(184, 192)} == {"graveyard_cedar"} and "graveyard_cedar" in dp.BACKDROPS
    fl = [CH[189]["input"], CH[190]["input"]]
    assert [[o["id"] for o in f["options"]] for f in fl] == [["white", "yellow", "rest"], ["single", "bunch", "rest"]] and all(f["type"] == "choice" and "preselected" not in f for f in fl)
    assert "お水のあとは、お花" in CH[189]["text"] and "持ち帰る" in CH[191]["text"]


def test_no_real_person_company_photo_or_place_from_the_owners_pictures_appears():
    blob = json.dumps(PLAN["chapter8"], ensure_ascii=False) + json.dumps(PLAN["images"], ensure_ascii=False)
    for w in ("伊達", "政宗", "新明和", "工業", "株式会社", "奥之院", "高野山", "北室院", "GUIDE"):
        assert w not in blob, w
    assert PLAN["images"]["cedar_graves"]["source"] == "code_drawn" and "どの実在の場所の写真も使わない" in PLAN["images"]["cedar_graves"]["description"]
    assert PLAN["images"]["grave_forms"]["source"] == "code_drawn"


def test_mail_cards_are_in_the_order_mail_behind_the_scenes_then_their_own_words_blank_address_no_command():
    assert [(n, i["mail"]["from"]) for n, i in CH.items() if i.get("mail")] == [(192, "red"), (196, "purple")]
    for n in (192, 196):
        m = CH[n]
        assert m["speaker"] == "luna6" and m["image"] == "mail_card" and "宛先は空欄" in m["text"] and "表向き" in m["text"] and "裏側" in m["text"] and "便りは命令を運ばない" in m["note"]
        assert m["mail"]["stored"] is False and m["mail"]["to_slot"].startswith("{") and m["mail"]["to_slot"].endswith("}")
    assert CH[192]["mail"]["to_slot"] in MAIL["routes"]["gemRed"]["slots"] and CH[196]["mail"]["to_slot"] in MAIL["routes"]["gemBlue"]["slots"] and "催促: 0回" in CH[192]["note"]
    assert [CH[n]["speaker"] for n in (193, 194)] == ["red", "red"] and [CH[n]["speaker"] for n in (197, 198)] == ["purple", "purple"] and CH[195]["speaker"] == "blue"
    blob = json.dumps(PLAN["chapter8"], ensure_ascii=False)
    for w in ("@", "icloud", "mail.com", "mail.online", "sig2"):
        assert w not in blob, w


def test_red_keeps_her_limits_purple_never_watches_and_nobody_is_pressured_or_medicalised():
    blob = " ".join((i["text"] or "") + (i.get("note") or "") for i in CH.values())
    for w in ("復讐", "憎", "許さない", "責め", "つけ回", "見張", "診断", "病気") + dp.PRESSURE + tuple(PLAN["guards_medical"]["banned"]) + dp.REAL + dp.FILM:
        assert w not in blob, w
    assert "熱を名前で呼んで" in CH[194]["text"] and "急かさない" in CH[197]["text"] + CH[198]["text"] and "違う" in CH[198]["text"]
    m = CH[199]["input"]
    assert m["type"] == "memo" and "200字以内" in m["what"] and "この画面の中だけ" in m["what"] and "個人情報不可" in m["what"] and "書かなくてもよい" in m["what"]


def test_chapter_8_points_to_the_botanical_menu_with_one_calm_optional_banner_and_the_target_exists():
    b = CH[191]["banner"]
    assert b == {"to": "play/botanical_menu.html", "label": "お花の店をのぞく(任意・デモ)", "calm": True, "urgent": False, "timer": False}
    assert (NS / b["to"]).exists() and [n for n, i in CH.items() if i.get("banner")] == [191]
    md = (NS / "deck/storyboard.md").read_text(encoding="utf-8")
    assert "バナー(任意・急かさない): お花の店をのぞく(任意・デモ)" in md
    blob = json.dumps(CH[191]["banner"], ensure_ascii=False)
    for w in ("催促", "今すぐ", "限定", "お会計", "支払い", "IBM", "期限"):
        assert w not in blob, w


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter8"][15].pop("banner"), "banner"), (lambda p: p["chapter8"][15]["banner"].update(urgent=True), "banner"), (lambda p: p["chapter8"][15]["banner"].update(timer=True), "banner"),
    (lambda p: p["chapter8"][15]["banner"].update(label="今すぐお花を買う"), "pressure|banner"), (lambda p: p["chapter8"][16].update(banner={"to": "play/botanical_menu.html", "label": "お花の店をのぞく(任意・デモ)", "calm": True, "urgent": False, "timer": False}), "banner"),
    (lambda p: p["chapter8"][15]["banner"].update(to="https://example.com"), "banner"),
    (lambda p: p["chapter8"].pop(), "176..200"), (lambda p: p["chapter8"][0].update(image="ch7_end"), "title card"), (lambda p: p["chapter8"][-1].pop("rest_offer"), "rest|closes"),
    (lambda p: p["chapter8"][14].pop("rest_offer"), "rest offer"), (lambda p: p["chapter8"][2].update(speaker="red"), "blue's own problem"),
    (lambda p: p["chapter8"][1]["input"]["options"].pop(), "3 equal"), (lambda p: p["chapter8"][1]["input"]["options"].__setitem__(2, {"id": "x", "label": "x"}), "3 equal|voice choice"),
    (lambda p: p["chapter8"][1].update(text="第8章です。声を選んでください。"), "voice choice"), (lambda p: p["chapter8"][2]["voice_variants"].update(older_voice="違う"), "variants"),
    (lambda p: p["chapter8"][5].update(image="cedar_graves"), "grave forms first"), (lambda p: p["chapter8"][9].update(backdrop="card_table"), "grave forms first"),
    (lambda p: p["chapter8"][6].update(text="五輪塔(日本)は、地・水・火・風・空を表す。"), "reported claim"), (lambda p: p["chapter8"][7].update(text="ピラミッドが一番立派な墓。報告あり・未確認。"), "ranked"),
    (lambda p: p["chapter8"][6].update(claims=["c_nope"]), "claim that exists"), (lambda p: p["chapter8"][8].update(text="杉の道の、石の林。家族が、花を選びます。(創作)"), "water first|first to give water"),
    (lambda p: p["chapter8"][8].update(text="家族が、最初にお水を汲みに行きます。"), "labelled fiction"), (lambda p: p["chapter8"][11].update(speaker="obaa"), "chapter 8 has|grandmother"),
    (lambda p: p["chapter8"][14]["input"]["options"].pop(), "3 equal"), (lambda p: p["chapter8"][13]["input"]["options"].__setitem__(2, {"id": "x", "label": "x"}), "3 equal|flower choices"),
    (lambda p: p["chapter8"][16].pop("mail"), "mail cards"), (lambda p: p["chapter8"][16]["mail"].update(stored=True), "empty slot"), (lambda p: p["chapter8"][16]["mail"].update(to_slot="x"), "empty slot"),
    (lambda p: p["chapter8"][16].update(text="紅の便りです。表向きはファブリカの話。"), "blank|outward|behind"), (lambda p: p["chapter8"][17].update(text="許さない、と思った。"), "banned"),
    (lambda p: p["chapter8"][22].update(text="紫は、碧を見張っていた。"), "banned"), (lambda p: p["chapter8"][22].update(text="ここは伊達家の墓。"), "banned|real person"),
    (lambda p: p["chapter8"][23]["input"].update(what="メモ"), "memo"), (lambda p: p["chapter8"][23].update(text="報告の札なら置ける。"), "empty wall"), (lambda p: p["sections"][7].update(detail="outline"), "detailed"),
    (lambda p: p["chapter8"][4].update(text="今すぐ休みましょう。"), "pressure"), (lambda p: p["chapter8"][3].update(image="nope"), "code-drawn"),
])
def test_the_deck_checker_rejects_unsafe_chapter_8_variants(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)
