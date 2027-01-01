import copy
import importlib.util
import json
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("venice_scenes", NS / "deck/venice_scenes.py")
vs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vs)
V = vs.load()
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
LEDGER = json.loads((NS / "docs/research/venetian_solitaire_ledger.json").read_text(encoding="utf-8"))


def test_scenes_are_valid_fiction_with_function_named_stand_ins():
    assert vs.check(V, STAGE) is True and [s["id"] for s in V["scenes"]] == ["library_dispute", "refectory_tribunal"]
    assert set(V["personas"]) == {"orso", "giusto", "bianca", "piero", "teo", "filippo", "gaspare", "anselmo", "luna6"} and all(p["fictional"] for p in V["personas"].values())
    assert "Titian" in V["personas"]["orso"]["analog_note"] and "Titian" not in V["personas"]["orso"]["role"] + V["personas"]["orso"]["name"]
    assert "not Basquiat" in V["personas"]["giusto"]["analog_note"]


def test_no_persona_line_names_a_real_person_and_every_scene_opens_with_a_reported_caption():
    for s in V["scenes"]:
        assert s["lines"][0]["who"] == "luna6" and "報告あり・未確認" in s["lines"][0]["text"] and s["lines"][-1]["who"] == "luna6"
        for l in s["lines"]:
            if l["who"] != "luna6":
                assert not any(r in l["text"] for r in vs.REAL)
    blob = json.dumps(V["scenes"], ensure_ascii=False)
    for bad in ("ポケモン", "サトシ", "今すぐ", "みんな", "後悔"):
        assert bad not in blob


def test_scene_claims_exist_in_the_stage_and_the_ledger_and_nothing_is_verified():
    by_stage = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    for s in V["scenes"]:
        for c in s["claims"]:
            assert c in STAGE["claims"] and c in by_stage and by_stage[c]["status"] != "verified"
    assert by_stage["c_titian_critique_gap"]["status"] == "search-gap" and not [c for c in LEDGER["claims"] if c["status"] == "verified"]


def test_layer_decision_is_a_proposal_with_the_corrections_and_ledger_links():
    L = V["layers"]
    assert V["decision"]["first"] == "A_concealment_under_scrutiny" and V["decision"]["then"] == ["B_serial_print_and_mass_culture", "C_provenance_after_the_artist"] and "proposal" in V["decision"]["status"]
    ids = {c["id"] for c in LEDGER["claims"]}
    assert all(set(v["ledger"]) <= ids for v in L.values())
    assert "died in 1918" in V["layer_note"] and "not supported" in V["layer_note"]
    by = {c["id"]: c for c in LEDGER["claims"]}
    assert "AFTER Klimt's death" in by["C14"]["text"] and by["C13"]["status"] == "reported" and "could not have been" in by["C15"]["text"]


@pytest.mark.parametrize("edit,needle", [
    (lambda v: v["personas"]["orso"].update(name="ティツィアーノ"), "real person"), (lambda v: v["personas"]["giusto"].update(fictional=False), "fictional"),
    (lambda v: v["personas"]["teo"].update(analog_note=" "), "function"), (lambda v: v["scenes"][0]["lines"][1].update(text="ヴェサリウスの本だ"), "real person"),
    (lambda v: v["scenes"][0]["lines"][0].update(text="元の師が攻撃したと伝わります。"), "reported"), (lambda v: v["scenes"][0]["lines"][-1].update(who="teo"), "ends with the narrator"),
    (lambda v: v["scenes"][1]["lines"][1].update(who="nobody"), "bad line"), (lambda v: v["scenes"][1]["lines"][2].update(text="今すぐ答えなさい"), "banned"),
    (lambda v: v["layers"]["B_serial_print_and_mass_culture"].update(order=1), "ordered"), (lambda v: v["decision"].update(status="final"), "proposal"),
    (lambda v: v.update(layer_note="x"), "corrections"), (lambda v: v.update(note="scenes"), "must state"), (lambda v: v["scenes"][0].update(claims=["nope"]), "claim"),
])
def test_the_checker_rejects_unsafe_variants(edit, needle):
    v = copy.deepcopy(V)
    edit(v)
    with pytest.raises(vs.VeniceError, match=needle):
        vs.check(v, STAGE)
