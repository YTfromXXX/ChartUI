import csv
import json
import pathlib
from cure_oracle.qpu_lego import grid_claim
from datasets.teaching_corpus import title_call_plan as tp, fiku_title_call as ftc

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_every_claim_validates_and_is_unsigned():
    plan = tp.build()
    n = 0
    for b in plan["beats"]:
        assert len(b["claims"]) == 20
        for c in b["claims"]:
            grid_claim.validate(c["claim"])                    # raises on any gridnode/1 violation
            assert "sigma" not in c["claim"]
            n += 1
    assert n == 140


def test_anchors_fixed_and_cells_unique_per_beat():
    for b in tp.build()["beats"]:
        cells = {c["seat"]: c["claim"]["cell"] for c in b["claims"]}
        assert cells["ルナ"] == "L_3_2" and cells["レニア・フェアリー"] == "G_6_4" and len(set(cells.values())) == 20


def test_commit_is_reproducible_and_root_recomputes():
    b = tp.build()["beats"][2]
    c = b["claims"][0]
    assert c["claim"]["commit"] == grid_claim.commit(c["seat"], tp._blinder(c["seat"]))[0]
    leaves = ["%s|%s" % (x["claim"]["cell"], x["claim"]["commit"]) for x in b["claims"]]
    assert tp.merkle_root(leaves) == b["arrangement_root"] == c["claim"]["merkle_root"]


def test_timeline_feasible_staggered_and_total_matches_memo():
    plan = tp.build()
    assert tp.feasible(plan) and abs(plan["total_s"] - 63.147) < 0.01
    mv = [e for e in plan["events"] if e["kind"] == "move" and e["beat"] == 2]
    starts = sorted(e["start_beat"] for e in mv)
    assert all(abs((b - a) - 0.5) < 1e-9 for a, b in zip(starts, starts[1:])) and len(mv) == 18
    assert all(e["end_beat"] <= 16 for e in mv)
    assert [c["text"] for c in plan["cues"] if c["kind"] == "title_char"] == list("一文字の差")
    assert [c["beat"] for c in plan["cues"] if c["kind"] == "subtitle"] == [7]


def test_trailer_option_is_also_feasible_with_faster_stagger():
    plan = tp.build(bars=[4, 4, 2, 2, 2, 2, 6], stagger=0.25, move_beats=2.0)
    assert tp.feasible(plan) and plan["total_s"] < 63.147


def test_committed_files_match_the_code(tmp_path):
    tp.write(tmp_path)
    for name in ("title_call_plan.json", "title_call_claims.csv", "title_call_timeline.csv"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (ROOT / "docs/title_call" / name).read_text(encoding="utf-8"), name
    rows = list(csv.DictReader(open(ROOT / "docs/title_call/title_call_claims.csv", encoding="utf-8")))
    assert len(rows) == 140 and all(r["cell"][0] in "LG" for r in rows)
