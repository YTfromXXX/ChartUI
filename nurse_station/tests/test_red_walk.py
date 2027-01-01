import copy
import importlib.util
import itertools
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("red_walk", NS / "deck/red_walk.py")
rw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rw)
W = rw.load()
CP = rw.load("play/cinema_plan.json")
EDU = json.loads((NS / "play/gem_red_education.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))
SHEETS = json.loads((NS / "play/gem_backstory.json").read_text(encoding="utf-8"))["sheets"]
OPTIONAL = ["tea_house", "alley", "ferry", "cellar"]


def test_walk_is_valid_and_any_order_of_the_optional_places_ends_on_the_roof_without_forcing_anything():
    assert rw.check_walk(W) is True
    for r in range(0, 5):
        for order in itertools.permutations(OPTIONAL, r):
            out, state = rw.walk(W, list(order))
            ids = [p for p, _ in out]
            assert ids[0] == "market" and len(set(ids)) == len(ids)
            if len(order) + 1 >= W["min_places_before_roof"]:
                assert state == "ended" and ids[-1] == "roof" and ids[:-1] == ["market"] + list(order)
            else:
                assert state == "keep_walking" and "roof" not in ids


def test_a_rest_is_always_allowed_and_a_bad_order_is_refused():
    out, state = rw.walk(W, ["tea_house", "alley"], rest_after=1)
    assert state == "rested" and [p for p, _ in out] == ["market"]
    out, state = rw.walk(W, ["tea_house", "alley"], rest_after=2)
    assert state == "rested" and [p for p, _ in out] == ["market", "tea_house"]
    for bad in (["roof"], ["tea_house", "tea_house"], ["nowhere"]):
        with pytest.raises(rw.WalkError):
            rw.walk(W, bad)
    with pytest.raises(rw.WalkError):
        rw.walk(W, ["tea_house"], rival="robot")


def test_jealousy_is_named_not_acted_on_and_the_three_wordings_are_equal_in_tone():
    lines = {v: rw.walk(W, ["tea_house", "alley"], rival=v)[0][1][1] for v in W["rival_variants"]}
    texts = {v: [t for _, t in l] for v, l in lines.items()}
    assert len({len(t) for t in texts.values()}) == 1 and all("追いかけない" in " ".join(t) and "名前を呼べる" in " ".join(t) for t in texts.values())
    for v, t in texts.items():
        assert W["rival_variants"][v] in t[1]                                        # the rival's wording is in the second line
        assert all("{rival}" not in x for x in t)
    diff = [[a == b for a, b in zip(texts["unspecified"], texts[v])] for v in ("he", "she")]
    assert all(d == [True, False] + [True] * (len(d) - 2) for d in diff)                                     # only that line differs
    tea = W["places"]["tea_house"]
    assert tea["jealousy"] is True and any("熱" in l["text"] for l in tea["lines"])
    blob = json.dumps(W["places"], ensure_ascii=False)
    for bad in rw.HARM + rw.BANNED_FAITH + rw.SEXUAL:
        assert bad not in blob, bad


def test_the_grotesque_is_only_bright_ornament_and_never_attached_to_a_faith():
    for pid, p in W["places"].items():
        text = " ".join(l["text"] for l in p["lines"])
        assert ("グロテスク" in text) == (pid == "alley")
    al = " ".join(l["text"] for l in W["places"]["alley"]["lines"])
    assert "明るい" in al and "埋まっていた色" in al and "never attached to any religion" in W["note"]
    assert any("no religion is attached" in g for g in W["guards"])


def test_her_limits_from_the_backstory_sheet_hold_in_the_walk_and_the_education_plan():
    assert "復讐を語らない" in SHEETS["red"]["limits"] and "特定の人や職業を責めない" in SHEETS["red"]["limits"]
    assert any("no revenge, no blaming a person or a profession" in g for g in EDU["guards"])
    red = " ".join(l["text"] for p in W["places"].values() for l in p["lines"] if l["who"] == "red")
    for bad in ("復讐", "許さない", "憎", "責めたい"):
        assert bad not in red, bad
    assert "掘るなら、持ち主に聞いてから" in red and "熱は、消さなくていい。置く場所を、決めるだけ" in red


def test_education_plan_is_fiction_teaches_no_doctrine_and_the_china_leg_is_only_a_plan():
    assert "FICTIONAL adult" in EDU["note"] and "not presented as a member of any real religious organisation" in EDU["note"] and "no doctrine of any organisation or religion is taught, mocked or used" in EDU["note"]
    assert [m["id"] for m in EDU["modules"]] == ["ledger", "maps", "notation", "strata", "naming_feelings", "consent"]
    assert EDU["china_leg"]["status"] == "plan_only" and any("上下をつけない" in r for r in EDU["china_leg"]["rules"]) and "no real person is a teacher" in " ".join(EDU["guards"])
    assert "no medical or therapeutic claim" in " ".join(EDU["guards"]) and "治療ではなく" in [m for m in EDU["modules"] if m["id"] == "naming_feelings"][0]["what"]
    assert EDU["method"]["rules"][0] == "名前を呼べるものだけを、卓に置く"
    blob = json.dumps(EDU, ensure_ascii=False)
    for bad in ("オーディティング", "エングラム", "ダイアネティクス", "サイエントロジー教義", "異教徒"):
        assert bad not in blob, bad
    for m in EDU["modules"]:
        assert (NS / m["link"].split(" ")[0]).exists()


def test_cinema_plan_has_titles_and_content_notes_only_and_neuromancer_is_a_novel():
    assert rw.check_cinema(CP, STAGE) is True
    by = {s["id"]: s for s in CP["stations"]}
    assert by["fez"]["kind"] == "novel" and by["fez"]["year"] == 1984 and all(by[k]["kind"] == "film" for k in ("casablanca", "agadir", "marrakech"))
    assert [by[k]["year"] for k in ("casablanca", "agadir", "marrakech")] == [2015, 2007, 1997]
    assert "成人向け" in by["agadir"]["content_note"] and "成人向け" in by["marrakech"]["content_note"] and "何も描かない" in by["agadir"]["content_note"]
    assert "暗いまま" in by["agadir"]["gem_red_does"] + " ".join(l["text"] for l in by["agadir"]["lines"]) and "場面は、出しません" in " ".join(l["text"] for l in by["marrakech"]["lines"])
    cl = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    for k in ("c_film_big_short", "c_film_funny_games", "c_film_boogie_nights", "c_novel_neuromancer"):
        assert cl[k]["status"] == "reported" and ("title" in cl[k]["caveat"] or "content note" in cl[k]["caveat"] or "quoted" in cl[k]["caveat"])
    assert "NOVEL" in cl["c_novel_neuromancer"]["text"] and "Istanbul" in cl["c_novel_neuromancer"]["text"] and "disturbing" in cl["c_film_funny_games"]["text"] and "R for" in cl["c_film_boogie_nights"]["text"]
    spoken = " ".join(l["text"] + s["gem_red_does"] + s["theme_for_story"] for s in CP["stations"] for l in s["lines"])      # the content notes may say 'violent'; nothing spoken or done may
    for bad in rw.REAL + rw.WORKS + rw.HARM + rw.SEXUAL:
        assert bad not in spoken, bad


@pytest.mark.parametrize("edit,needle", [
    (lambda w: w["places"]["tea_house"]["lines"][1].update(text="後をつけた。"), "banned"), (lambda w: w["places"]["market"]["lines"][0].update(text="異教徒のグロテスクな祭り"), "banned"),
    (lambda w: w["places"]["ferry"]["lines"][0].update(text="グロテスクな船"), "grotesque appears only"), (lambda w: w["places"]["alley"]["lines"][1].update(text="グロテスクって、不思議ね。"), "grotesque is bright"),
    (lambda w: w["places"]["tea_house"]["lines"].pop(), "names the feeling|bad lines"), (lambda w: w["places"]["tea_house"].update(jealousy=False), "names the feeling"),
    (lambda w: w["rival_variants"].pop("he"), "three rival"), (lambda w: w["places"].pop("cellar"), "six places"), (lambda w: w["places"]["roof"]["lines"][-1].update(who="red"), "narrator"),
    (lambda w: w["places"]["market"]["lines"][0].update(text="今すぐ歩かないと後悔する"), "banned"), (lambda w: w.update(min_places_before_roof=1), "roof ending"),
    (lambda w: w.update(note="walk"), "must state"), (lambda w: w["places"]["market"]["lines"][0].update(text="あ" * 61), "bad lines"),
])
def test_the_walk_checker_rejects_unsafe_variants(edit, needle):
    w = copy.deepcopy(W)
    edit(w)
    with pytest.raises(rw.WalkError, match=needle):
        rw.check_walk(w)


@pytest.mark.parametrize("edit,needle", [
    (lambda c: c["stations"][3].update(kind="film"), "novel"), (lambda c: c["stations"].pop(), "four stations"), (lambda c: c["stations"][1].update(content_note="暴力的"), "content note"),
    (lambda c: c["stations"][0]["lines"][0].update(text="ケースはハッカーだ"), "banned"), (lambda c: c["stations"][0]["lines"][0].update(text="ハネケ監督の場面"), "banned"),
    (lambda c: c["stations"][1]["lines"].pop(1), "dark"), (lambda c: c["stations"][2]["lines"][2].update(text="場面を見せます。"), "no scene"),
    (lambda c: c["stations"][0].update(claims=["nope"]), "claim"), (lambda c: c.update(never=["x"]), "guards"), (lambda c: c.update(note="list"), "must state"),
])
def test_the_cinema_checker_rejects_unsafe_variants(edit, needle):
    c = copy.deepcopy(CP)
    edit(c)
    with pytest.raises(rw.WalkError, match=needle):
        rw.check_cinema(c, STAGE)
