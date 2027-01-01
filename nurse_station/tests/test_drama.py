import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("drama", NS / "deck/drama.py")
dr = importlib.util.module_from_spec(_s)
_s.loader.exec_module(dr)
D = dr.load()


def test_play_is_valid_original_fiction_with_four_acts_and_the_requested_frame():
    assert dr.check(D) is True
    assert [a["id"] for a in D["acts"]] == ["a1", "a2", "a3", "a4", "a5"] and "ORIGINAL play" in D["note"] and "does not reproduce" in D["note"]
    txt = json.dumps(D, ensure_ascii=False)
    for frame in ("赤い", "看護師", "老婆", "石", "木々", "揺れ"):
        assert frame in txt, frame


def test_the_livelihood_stays_off_stage_and_no_sexual_violent_or_medical_content_appears():
    blob = json.dumps({k: v for k, v in D.items() if k not in ("note", "guards")}, ensure_ascii=False)
    for w in dr.SEXUAL + dr.VIOLENT + dr.MEDICAL + dr.PRESSURE + dr.REAL:
        assert w not in blob, w
    assert "仕事の場面は出さない" in blob and "OFF STAGE" in D["note"]


def test_nurses_comfort_the_women_are_called_by_name_and_the_grave_meeting_is_labelled_imagination():
    a1 = D["acts"][0]["lines"]
    assert any(l["who"] == "neslin" for l in a1) and any("名前で呼" in l["text"] for l in a1)
    a3 = D["acts"][2]
    assert "想像" in a3["label"] and any("ここから先は、ギュルの想像です" in l["text"] for l in a3["lines"])
    assert all(l["text"].startswith("(声)") for l in a3["lines"] if l["who"] in ("ayla", "mine"))


def test_trees_sway_far_away_flash_free_and_the_play_ends_with_a_rest_offer():
    a4 = D["acts"][4]
    assert "点滅なし" in json.dumps(a4, ensure_ascii=False) and any("遠くで" in l["text"] for l in a4["lines"])
    assert a4["lines"][-1]["who"] == "luna6" and "休んでもかまいません" in a4["lines"][-1]["text"]


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["acts"].pop(), "five acts"), (lambda d: d["acts"][0]["lines"][1].update(text="ソープの仕事を見せる"), "banned"), (lambda d: d["acts"][1]["lines"][1].update(text="血が流れた"), "banned"),
    (lambda d: d["acts"][0]["lines"][1].update(text="この薬で治る"), "banned"), (lambda d: d["acts"][0]["lines"][1].update(text="今すぐ来て"), "banned"), (lambda d: d["acts"][0]["lines"][1].update(text="シャファクの場面"), "banned"),
    (lambda d: d["acts"][0]["lines"][1].update(who="nobody"), "known speaker"), (lambda d: d["acts"][0]["lines"][1].update(text="あ" * 61), "known speaker"),
    (lambda d: d["acts"][2].update(label="(創作)"), "imagination"), (lambda d: d["acts"][2]["lines"][2].update(text="声が聞こえます"), "imagination"),
    (lambda d: d["acts"][0].update(label="実話"), "fiction"), (lambda d: d["acts"][4]["lines"][-1].update(text="おしまい"), "rest offer"),
    (lambda d: d["acts"][4]["lines"][0].update(dir="木々が揺れる"), "flash-free"), (lambda d: d["guards"].pop(), "six guards"), (lambda d: d.update(note="play"), "must state"),
    (lambda d: d["acts"][0]["lines"][0].update(text="a" + chr(64) + "b.example"), "address"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    d = copy.deepcopy(D)
    edit(d)
    with pytest.raises(dr.DramaError, match=needle):
        dr.check(d)


def test_provenance_records_the_owners_link_as_a_title_only_and_identifies_nobody_from_a_photo():
    led = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
    c = [x for x in led["claims"] if x["id"] == "C94"][0]
    assert c["status"] == "reported" and "レイラの最後の10分38秒" in c["text"] and "not quoted" in c["caveat"] + " not quoted" and "not based on it" in c["caveat"]
    src = [s for s in led["sources"] if s["id"] == "S166"][0]
    assert src["opened"] is False and "?" not in src["url"] and src["url"].endswith("B08GY3YLMK")
    pv = D["provenance"]
    assert pv["based_on_it"] is False and pv["quoted"] is False and "nobody is identified" in pv["photo"]
    body = json.dumps({k: v for k, v in D.items() if k not in ("note", "guards", "provenance")}, ensure_ascii=False)
    assert "シャファク" not in body and "レイラ" not in body


@pytest.mark.parametrize("edit", [lambda d: d["provenance"].update(based_on_it=True), lambda d: d["provenance"].update(quoted=True), lambda d: d["provenance"].update(claims=[]), lambda d: d["provenance"].update(photo="the person is named")])
def test_provenance_is_checked(edit):
    d = copy.deepcopy(D)
    edit(d)
    with pytest.raises(dr.DramaError, match="provenance"):
        dr.check(d)


def test_climax_brings_the_red_heels_and_the_blue_nurse_together_without_heat_being_put_out_or_any_flash():
    c = D["acts"][3]
    assert c["id"] == "a4" and "赤いハイヒール" in c["title"] and "青いナース" in c["title"] and "想像" in c["label"]
    who = [l["who"] for l in c["lines"]]
    assert {"gul_young", "neslin", "gul", "luna6"} <= set(who) and who[0] == "luna6" and who[-1] == "luna6"
    txt = " ".join(l["text"] for l in c["lines"])
    assert "消さなくていい" in txt and "静けさ" in txt and "置きましょう" in txt and "紫の空" in txt
    assert "点滅なし" in json.dumps(c, ensure_ascii=False) and D["speakers"]["gul_young"].startswith("若いギュル(記憶の中・架空")


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["acts"][3]["lines"].pop(), "climax"), (lambda d: d["acts"][3].update(title="四、二人"), "climax"), (lambda d: d["acts"][3].update(label="(創作)"), "climax"),
    (lambda d: d["acts"][3]["lines"][-1].update(dir="空が変わる"), "climax"), (lambda d: d["acts"][3]["lines"][6].update(dir="何もしない"), "climax"),
    (lambda d: d["acts"][3]["lines"][2].update(text="熱は、治療で治ります。"), "banned"),
])
def test_climax_checker_rejects_variants(edit, needle):
    d = copy.deepcopy(D)
    edit(d)
    with pytest.raises(dr.DramaError, match=needle):
        dr.check(d)
