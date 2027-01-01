import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("cyber_world", NS / "deck/cyber_world.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)
W = cw.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_world_is_valid_and_its_correspondences_are_shapes_with_ledger_backed_or_general_notes():
    assert cw.check(W, STAGE) is True
    assert [c["id"] for c in W["correspondences"]] == ["supper_table", "hanged_man", "jonah", "descent_tree", "eto"]
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert by["c_tarot_origin"]["status"] == "reported" and by["c_hanged_man_name_gap"]["status"] == "search-gap" and not [c for c in LEDGER["claims"] if c["status"] == "verified"]
    assert "biology, not theology" in W["correspondences"][3]["note"] and "never as a prediction" in W["correspondences"][1]["note"] and "no scripture is quoted" in W["correspondences"][2]["note"]


def test_inspirations_are_structure_only_and_nothing_predicts_heals_or_advises():
    assert "no text, character or plot line of Snow Crash" in W["note"] and "predicts, heals or advises" in W["note"] and "OWNER'S ASSOCIATIONS" in W["note"]
    blob = json.dumps(W, ensure_ascii=False)
    for bad in cw.SNOW_CRASH_NAMES + cw.ADVICE:
        assert bad not in blob, bad
    assert [b["id"] for b in W["gilgamesh_frame"]["beats"]] == ["loss", "journey", "failed_gift", "wall"] and "the wall and the record" in W["gilgamesh_frame"]["note"]


def test_game_feel_has_no_score_or_pressure_and_the_cast_member_tests_only_with_opt_in():
    g = W["game_feel"]
    assert g["no_score"] is True and g["no_pressure"] is True and "25" in g["rest_camp"] and g["stop"] == "休む"
    c = W["cast"]["takuroku"]
    assert c["name"] == "宅録選手" and c["fictional"] is True and "opt in" in c["analog_note"] and "leave at any time" in c["analog_note"] and len(W["guards"]) >= 6


@pytest.mark.parametrize("edit,needle", [
    (lambda w: w["correspondences"].pop(), "five correspondences"), (lambda w: w["correspondences"][0].update(shape="photo"), "shape"), (lambda w: w["correspondences"][3].update(note="Darwin is theology"), "Darwin"),
    (lambda w: w["correspondences"][1].update(note="a reading of your future"), "prediction"), (lambda w: w["correspondences"][2].update(note="quotes the verse"), "scripture"),
    (lambda w: w["correspondences"][0].update(claims=["nope"]), "claim"), (lambda w: w["gilgamesh_frame"]["beats"].pop(), "Gilgamesh"), (lambda w: w["game_feel"].update(no_score=False), "no score"),
    (lambda w: w["cast"]["takuroku"].update(analog_note="a portrait"), "opt-in"), (lambda w: w.update(guards=["x"]), "guards"), (lambda w: w["world"].update(premise="Hiro Protagonist がいる"), "Snow Crash"),
    (lambda w: w["world"].update(premise="あなたの運命を占い結果で示す"), "advice"), (lambda w: w.update(note="world"), "must state"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    w = copy.deepcopy(W)
    edit(w)
    with pytest.raises(cw.WorldError, match=needle):
        cw.check(w, STAGE)
