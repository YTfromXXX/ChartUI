import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("wig_exam", NS / "deck/wig_exam.py")
we = importlib.util.module_from_spec(_s)
_s.loader.exec_module(we)
D = we.load()
KEY = we.answer_key(D)


def test_data_is_valid_fictional_and_the_stored_answer_key_matches_the_computation():
    assert we.check(D) is True and D["answer_key"] == KEY
    assert D["course"] == {"name": "MENTE 38時間講座(架空)", "hours": 38, "real_certification": False}
    assert "not a real qualification" in D["note"] and "invented participants" in D["note"] and all(q["invented"] for q in D["participants"]) and D["gemRed"]["invented"]


def test_question_1_counts_products_of_80_or_more_and_question_2_sorts_them_into_the_99_and_89_groups():
    assert KEY["q1"] == 13 and len(D["products"]) == 16
    assert [p["id"] for p in we.eligible(D["products"])] == ["W01", "W02", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13"]
    assert KEY["q2"] == {"99": ["W02", "W03", "W04", "W01", "W05"], "89": ["W09", "W11", "W06", "W07", "W08", "W10", "W12", "W13"]}
    assert all(p["score"] == sum(p["sub"].values()) for p in D["products"])


def test_question_3_the_12th_place_of_the_final_ranking_with_participants_and_gemred_built_in():
    r = we.rank(we.entries(D))
    assert [e["id"] for e in r] == KEY["ranking"] and KEY["pool_size"] == 19 and "gemRed" in KEY["ranking"] and {"P01", "P02", "P03", "P04", "P05"} <= set(KEY["ranking"])
    assert KEY["q3"] == "W08" and we.nth(D)["id"] == "W08" and we.nth(D, 1)["id"] == "P01" and we.nth(D, 19)["id"] == "P05"
    assert r[11]["score"] == 89 and r[10]["score"] == 89 and r[12]["score"] == 89 and r[11]["kind"] == "product"                      # the tie-break decides the 12th place
    assert [e["kind"] for e in r if e["score"] == 89] == ["product"] * 8 + ["participant", "gemRed"]
    with pytest.raises(we.ExamError):
        we.nth(D, 20)


def test_tie_break_rules_products_before_participants_before_gemred_then_detail_then_id():
    pool = [{"id": "Z", "kind": "gemRed", "score": 90, "detail": 40}, {"id": "Y", "kind": "participant", "score": 90, "detail": 40}, {"id": "X", "kind": "product", "score": 90, "detail": 1},
            {"id": "B", "kind": "product", "score": 90, "detail": 5}, {"id": "A", "kind": "product", "score": 90, "detail": 5}]
    assert [e["id"] for e in we.rank(pool)] == ["A", "B", "X", "Y", "Z"]
    assert D["rules"]["tie_break"] == ["score desc", "product before participant before gemRed", "detail desc", "id asc"] and D["rules"]["gemRed_in_ranking"] is True


def test_grading_a_perfect_sheet_a_partial_sheet_and_an_empty_sheet():
    assert we.grade(D, {"q1": 13, "q2": KEY["q2"], "q3": "W08"}) == {"q1": 20, "q2": 40, "q3": 40, "total": 100}
    assert we.grade(D, {"q1": 12, "q2": {"99": ["W01", "W02"], "89": ["W06"]}, "q3": "W10"}) == {"q1": 0, "q2": 9, "q3": 20, "total": 29}
    assert we.grade(D, {}) == {"q1": 0, "q2": 0, "q3": 0, "total": 0}
    assert we.grade(D, {"q1": 13, "q2": {"99": ["W06"], "89": ["W01"]}, "q3": "P01"})["q2"] == 0                                         # wrong placements never go below zero
    assert sum(we.POINTS.values()) == 100 == sum(D["points"].values())


def test_the_exam_sheet_is_current_and_says_it_is_a_simulation():
    md = (NS / "docs/wig_exam.md").read_text(encoding="utf-8")
    assert md == we.sheet(D) and "架空のシミュレーション" in md and "実在の資格や認定とは無関係" in md and "12 位 = W08" in md and "P01 > W02" in md


@pytest.mark.parametrize("edit,needle", [
    (lambda d: d["course"].update(real_certification=True), "invented 38-hour"), (lambda d: d["course"].update(hours=40), "invented 38-hour"), (lambda d: d["products"].pop(), "sixteen"),
    (lambda d: d["products"][0]["sub"].update(cut=1), "sub-scores"), (lambda d: d["products"][0].update(detail=1), "sub-scores"),
    (lambda d: d["participants"].pop(), "five invented"), (lambda d: d["participants"][0].update(invented=False), "five invented"), (lambda d: d["gemRed"].update(id="P99"), "five invented"),
    (lambda d: d["participants"][1].update(id="P01"), "own id"), (lambda d: d["answer_key"].update(q3="W01"), "answer key"), (lambda d: d["points"].update(q1=10), "100 points"),
    (lambda d: d["rules"].update(gemRed_in_ranking=False), "tie-break"), (lambda d: d["rules"]["tie_break"].reverse(), "tie-break"), (lambda d: d["guards"].pop(), "six guards"),
    (lambda d: d.update(note="exam"), "must state"), (lambda d: d["participants"][0].update(id="P01 a@b.c"), "answer key|banned|own id"),
])
def test_checker_rejects_unsafe_variants(edit, needle):
    d = copy.deepcopy(D)
    edit(d)
    with pytest.raises(we.ExamError, match=needle):
        we.check(d)
