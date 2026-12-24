from datasets.teaching_corpus import fiku_title_call as f, mentesearch_main as msm
from cure_oracle.qpu_lego import grid_claim


def test_each_shape_places_20_distinct_valid_cells_with_fixed_anchors():
    for s in f.SHAPES:
        ids = f.arrange(s)
        assert len(ids) == 20 and len(set(ids.values())) == 20
        assert all(f.CELL_RE.match(c) for c in ids.values())
        assert ids["ルナ"] == "L_3_2" and ids["レニア・フェアリー"] == "G_6_4"


def test_sides_follow_silhouettes():
    herb, flower = msm.seats()
    ids = f.arrange("CIRCLE")
    assert all(ids[s].startswith("L_") for s in herb) and all(ids[s].startswith("G_") for s in flower)


def test_deterministic_and_shapes_differ():
    assert f.arrange("SPIRAL") == f.arrange("SPIRAL")
    layouts = {tuple(sorted(f.arrange(s).items())) for s in f.SHAPES}
    assert len(layouts) == len(f.SHAPES)


def test_cells_accepted_by_gridnode_regex():
    import re
    rx = re.compile(r"^([GL])_([0-7])_([0-5])$")
    assert all(rx.match(c) for s in f.SHAPES for c in f.arrange(s).values())


def test_title_call_has_seven_beats():
    tc = f.title_call()
    assert [b["shape"] for b in tc] == f.SHAPES and [b["beat"] for b in tc] == list(range(1, 8))


def test_transitions_and_bpm_ramp():
    t = f.transitions()
    assert t[0]["moved"] is None and all(1 <= x["moved"] <= 18 for x in t[1:])
    assert all(x["longest"] > 0 for x in t[1:]) and t[1]["longest_seat"] not in ("ルナ", "レニア・フェアリー")
    assert f.bpm_ramp() == [90, 98, 107, 115, 123, 132, 140]
