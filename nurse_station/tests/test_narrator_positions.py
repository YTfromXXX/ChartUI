import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("narrator_positions", NS / "deck/narrator_positions.py")
npz = importlib.util.module_from_spec(_s)
_s.loader.exec_module(npz)
P = npz.load()
DECK = json.loads((NS / "deck/deck_plan.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))


def test_design_is_valid_fictional_adult_only_and_built_on_blues_problem():
    assert npz.check(P) is True
    assert P["adult_only"] is True and "invented ADULT" in P["note"] and "not facts about any real man, woman or age group" in P["note"]
    b = {i["n"]: i for i in DECK["chapter8"]}
    assert "まだ一枚も刻めていません" in b[178]["text"] and "確かめたことだけを刻む" in b[179]["text"]
    assert "台帳の壁は、まだ一枚も刻めていない" in P["narration_settings"]["source"]
    v = {x["id"]: x for x in P["narration_settings"]["voices"]}
    assert set(v) == {"older_voice", "younger_voice", "undecided_voice"} and all("壁" in x["line"] and "確かめる" in x["line"] or "確かめて" in x["line"] for x in v.values())


def test_the_two_requested_pairs_are_joined_by_two_symmetric_pairs_in_the_same_tone():
    ids = [x["id"] for x in P["pairs"]]
    assert ids == ["older_man_younger_woman", "older_woman_younger_woman", "older_man_younger_man", "older_woman_younger_man"]
    assert [x["requested"] for x in P["pairs"]] == [True, True, False, False]
    assert len({frozenset(x) for x in P["pairs"]}) == 1
    for col in ("value_seed", "caricature"):
        ln = [len(x[col]) for x in P["pairs"]]
        assert max(ln) <= 1.6 * min(ln), col
    assert {(x["older"]["gender"], x["younger"]["gender"]) for x in P["pairs"]} == {("男性", "女性"), ("女性", "女性"), ("男性", "男性"), ("女性", "男性")}
    assert all(x["older"]["adult"] and x["younger"]["adult"] and x["older"]["stated_age_band"] == "40代(仮)" and x["younger"]["stated_age_band"] == "20代(仮)" for x in P["pairs"])


def test_jealousy_starts_from_the_age_difference_is_named_not_acted_on_and_gender_only_changes_the_words():
    for x in P["pairs"]:
        assert x["jealousy_seed"]["origin"] == "age" and "年齢の差" in x["jealousy_seed"]["note"] and "性別は" in x["jealousy_seed"]["note"]
        assert x["snake_stance"]["acts_on_it"] is False and x["snake_stance"]["steps"] == ["熱を感じる", "名前を呼ぶ", "蛇のまま置く(0)", "確かめた日に、木へ(1)"]
        assert "社会が貼る期待" in x["value_seed"] and "実在の人々の性質ではない" in x["value_seed"]
        assert "貼られて" in x["caricature"]
    assert set(P["snake_stance"]["not"]) == {"追いかける", "探る", "責める", "仕返しする"} and "蛇=0、木=1" in P["snake_stance"]["meaning"]
    theory = json.loads((NS / "play/gem_red_theory.json").read_text(encoding="utf-8"))
    tb = json.dumps(theory, ensure_ascii=False).lower()
    assert "snake" in tb and "tree" in tb and "verified" in tb                                        # the same snake 0 / tree 1 idea


def test_the_satire_laughs_at_the_arrangement_not_at_people_and_uses_only_original_word_pictures():
    cc = P["caricature_commentary"]
    assert "仕組み" in cc["stance"] and "悪者にしない" in cc["stance"] and cc["claim_status"] == "設定(事実の主張ではない)" and "休んでもかまいません" in cc["format"][-1]
    assert "実在の人物も作品も使わない" in cc["format"][0] and "no real person or artwork" in P["note"] and "laughs at an arrangement" in P["note"]
    blob = json.dumps({k: v for k, v in P.items() if k not in ("note", "guards")}, ensure_ascii=False)
    body = json.dumps({k: v for k, v in P.items() if k not in ("note", "guards", "snake_stance")}, ensure_ascii=False)
    for w in npz.BANNED:
        assert w not in body, w
    assert "@" not in blob


@pytest.mark.parametrize("edit,needle", [
    (lambda p: p.update(adult_only=False), "adults only"), (lambda p: p["pairs"].pop(), "four pairs"), (lambda p: p["pairs"][0].update(requested=False), "four pairs"),
    (lambda p: p["pairs"][2].pop("caricature"), "same fields"), (lambda p: p["pairs"][0]["younger"].update(adult=False), "adult"), (lambda p: p["pairs"][0]["younger"].update(stated_age_band="10代"), "adult"),
    (lambda p: p["pairs"][1]["jealousy_seed"].update(origin="gender"), "age difference"), (lambda p: p["pairs"][1]["snake_stance"].update(acts_on_it=True), "never acts"),
    (lambda p: p["pairs"][1].update(value_seed="男は強いもの、女は弱いもの"), "banned|expectations"), (lambda p: p["pairs"][0].update(value_seed="年上の男性は、こういう性質です。"), "expectations"),
    (lambda p: p["pairs"][3].update(caricature="二本の木の絵"), "labels stuck"), (lambda p: p["pairs"][0].update(caricature=p["pairs"][0]["caricature"] * 3), "equal tone"),
    (lambda p: p["pairs"][2]["snake_stance"].update(line="見張って、仕返しする"), "banned"), (lambda p: p["pairs"][0].update(caricature="少女と年上の人の絵。札が貼られて"), "banned"),
    (lambda p: p["narration_settings"]["voices"].pop(), "three voices"), (lambda p: p["narration_settings"].update(rule="選んでください"), "no preselection"),
    (lambda p: p["snake_stance"]["not"].pop(), "refuses"), (lambda p: p["caricature_commentary"].update(stance="悪者を笑う"), "arrangement"), (lambda p: p["guards"].pop(), "seven guards"),
    (lambda p: p.update(note="design"), "must state"), (lambda p: p["pairs"][0].update(caricature="a" + chr(64) + "b.example 札が貼られて" + "x" * 40), "address|equal tone"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    p = copy.deepcopy(P)
    edit(p)
    with pytest.raises(npz.PositionsError, match=needle):
        npz.check(p)
