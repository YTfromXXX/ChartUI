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


def test_chapter_8_is_written_out_as_clicks_176_to_200_and_the_whole_deck_is_valid():
    assert dp.check(PLAN) is True
    assert list(CH) == list(range(176, 201)) and [s["detail"] for s in PLAN["sections"]] == ["detailed"] * 8
    assert sum(len(PLAN["chapter%d" % k]) for k in range(1, 9)) == 200 and all(len(i["text"] or "") <= 60 for i in CH.values())
    assert CH[176]["kind"] == "image_only" and CH[176]["image"] == "ch8_title" and CH[200]["kind"] == "image_only" and CH[200]["image"] == "ch8_end"


def test_blue_has_the_most_lines_and_her_problem_is_the_empty_wall_and_the_honest_reported_card():
    from collections import Counter
    n = Counter(i["speaker"] for i in CH.values())
    assert n["blue"] == 5 and n["red"] == 4 and n["purple"] == 4 and n["blue"] > max(n["red"], n["purple"])
    assert "まだ一枚も刻めていません" in CH[178]["text"] and "確かめたことだけを刻む" in CH[179]["text"] and "蛇のまま" in CH[197]["text"] and "「報告」" in CH[197]["text"]
    ledger = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
    assert not [c for c in ledger["claims"] if c["status"] == "verified"]          # the wall really is empty: the story matches the ledger
    assert [n_ for n_, i in CH.items() if i["speaker"] == "blue"] == [178, 179, 188, 196, 197]


def test_red_and_purple_are_supporting_and_told_in_the_order_mail_then_behind_the_scenes_then_their_own_words():
    assert [(n, i["mail"]["from"]) for n, i in CH.items() if i.get("mail")] == [(181, "red"), (189, "purple")]
    assert CH[181]["image"] == "mail_card" and CH[181]["kind"] == "image_only"
    assert "表向き" in CH[183]["text"] and "裏側" in CH[184]["text"] and CH[184]["speaker"] == "luna6" and CH[184]["animation"] == "card_flip_question"
    assert "表向き" in CH[191]["text"] and "裏側" in CH[192]["text"] and CH[192]["speaker"] == "luna6" and CH[192]["animation"] == "card_flip_question"
    assert [n for n, i in CH.items() if i["speaker"] == "red"] == [183, 185, 186, 187] and [n for n, i in CH.items() if i["speaker"] == "purple"] == [191, 193, 194, 195]
    assert max(n for n, i in CH.items() if i["speaker"] == "red") < 189 <= min(n for n, i in CH.items() if i["speaker"] == "purple") - 2


def test_mail_cards_leave_the_address_blank_carry_no_command_and_match_the_mail_plan():
    for n in (181, 189):
        m = CH[n]["mail"]
        assert m["stored"] is False and m["to_slot"].startswith("{") and m["to_slot"].endswith("}")
    assert CH[181]["mail"]["to_slot"] in MAIL["routes"]["gemRed"]["slots"] and CH[189]["mail"]["to_slot"] in MAIL["routes"]["gemBlue"]["slots"]
    assert "空欄" in CH[182]["text"] and "便りは命令を運ばない" in CH[182]["note"] and "催促: 0回" in CH[181]["note"]
    blob = json.dumps(PLAN["chapter8"], ensure_ascii=False)
    for w in ("@", "icloud", "mail.com", "mail.online", "sig2"):
        assert w not in blob, w


def test_red_keeps_her_limits_and_purple_never_watches_anyone_and_nobody_is_pressured():
    blob = " ".join((i["text"] or "") + (i.get("note") or "") for i in CH.values())
    for w in ("復讐", "憎", "許さない", "責め", "つけ回", "見張", "診断", "病気") + dp.PRESSURE + tuple(PLAN["guards_medical"]["banned"]) + dp.REAL + dp.FILM:
        assert w not in blob, w
    assert "熱を名前で呼んで、札に置けた" in CH[187]["text"] and "急かさない" in CH[194]["text"] and "違う" in CH[195]["text"]


def test_inputs_and_rests_a_reflect_at_180_and_190_a_three_way_choice_with_rest_and_an_optional_memo():
    assert [n for n, i in CH.items() if i.get("rest_offer")] == [180, 190, 200]
    assert CH[180]["input"]["type"] == CH[190]["input"]["type"] == "reflect"
    c = CH[198]["input"]
    assert c["type"] == "choice" and [o["id"] for o in c["options"]] == ["report", "blank", "rest"] and "preselected" not in c
    m = CH[199]["input"]
    assert m["type"] == "memo" and "200字以内" in m["what"] and "この画面の中だけ" in m["what"] and "個人情報不可" in m["what"] and "書かなくてもよい" in m["what"]


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p["chapter8"].pop(), "176..200"), (lambda p: p["chapter8"][0].update(image="ch7_end"), "title card"), (lambda p: p["chapter8"][-1].pop("rest_offer"), "rest|closes"),
    (lambda p: p["chapter8"][4].pop("rest_offer"), "rest offer"), (lambda p: p["chapter8"][2].update(speaker="red"), "blue"), (lambda p: p["chapter8"][9].update(speaker="purple"), "behind|supporting|order"),
    (lambda p: p["chapter8"][5].pop("mail"), "mail cards"), (lambda p: p["chapter8"][5]["mail"].update(stored=True), "mail card"), (lambda p: p["chapter8"][5]["mail"].update(to_slot="x"), "mail card"),
    (lambda p: p["chapter8"][8].update(text="ここから先は、紅が話します。"), "behind"), (lambda p: p["chapter8"][7].update(text="便りの話です。"), "outward"),
    (lambda p: p["chapter8"][6].update(text="紅からの便りが届きました。"), "blank|空欄|address"), (lambda p: p["chapter8"][10].update(text="許さない、と思った。"), "banned"),
    (lambda p: p["chapter8"][17].update(text="紫は、碧を見張っていた。"), "banned"), (lambda p: p["chapter8"][2].update(text="私の壁は、診断された。"), "diagnosis|banned"),
    (lambda p: p["chapter8"][22]["input"]["options"].pop(), "3 equal"), (lambda p: p["chapter8"][22]["input"]["options"].__setitem__(0, {"id": "x", "label": "x"}), "choice"),
    (lambda p: p["chapter8"][21].update(text="報告の札なら置ける。"), "empty wall"), (lambda p: p["sections"][7].update(detail="outline"), "detailed"),
    (lambda p: p["chapter8"][4].update(text="今すぐ休みましょう。"), "pressure"), (lambda p: p["chapter8"][3].update(image="nope"), "code-drawn"),
])
def test_the_deck_checker_rejects_unsafe_chapter_8_variants(edit, needle):
    p = copy.deepcopy(PLAN)
    edit(p)
    with pytest.raises(dp.DeckError, match=needle):
        dp.check(p)
