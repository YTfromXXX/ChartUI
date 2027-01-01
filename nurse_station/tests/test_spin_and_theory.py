import importlib.util
import json
import math
import pathlib
import xml.etree.ElementTree as ET
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, NS / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ss, sg = load("spin_strip"), load("spin_geometry")
LEDGER = ss.load()
T = json.loads((NS / "play/gem_red_theory.json").read_text(encoding="utf-8"))
STAGE = json.loads((NS / "play/paper_stage.json").read_text(encoding="utf-8"))
KIT = json.loads((NS / "play/gem_red_kit.json").read_text(encoding="utf-8"))


def test_strata_strip_counts_a_claim_as_a_tree_only_when_verified_and_today_it_is_all_snakes():
    s = ss.summary(LEDGER)
    assert s["claims"] == len(LEDGER["claims"]) == len(ss.strip(LEDGER)) and s["tree"] == 0 and s["snake"] == s["claims"] and set(s["binary"]) == {"0"}
    assert set(ss.strip(LEDGER)) == {ss.SNAKE}
    fake = {"claims": [{"id": "C1", "status": "verified"}, {"id": "C2", "status": "reported"}, {"id": "C3", "status": "search-gap"}, {"id": "C4", "status": "unverified"}, {"id": "C5", "status": "reported-single-source"}]}
    assert ss.strip(fake) == "木蛇蛇蛇蛇" and ss.summary(fake) == {"claims": 5, "tree": 1, "snake": 4, "binary": "10000"}
    with pytest.raises(ValueError):
        ss.bits({"claims": [{"id": "C9", "status": "proven"}]})


def test_golden_angle_flower_and_braid_are_deterministic_plain_geometry():
    assert abs(sg.GOLDEN_ANGLE_DEG - 137.50776405) < 1e-6 and abs(sg.GOLDEN_ANGLE_DEG - 360 * (1 - 1 / ((1 + math.sqrt(5)) / 2))) < 1e-9
    a, b = sg.flower_points(), sg.flower_points()
    assert a == b and len(a) == 89 and a[0] == (150.0, 150.0) and len(set(a)) == 89
    r = [math.hypot(x - 150, y - 150) for x, y in a]
    assert all(r[i] <= r[i + 1] + 1e-2 for i in range(len(r) - 1))                       # radius grows with the square root of the index
    strands = sg.braid_strands()
    assert len(strands) == 3 and all(len(s) == 61 for s in strands) and strands[0] != strands[1]
    assert sg.braid_strands(strands=4)[3][0][0] == 320.0


def test_the_drawn_svg_is_current_valid_and_has_no_script_or_outside_reference():
    text = (NS / "play/spin_flower_hair.svg").read_text(encoding="utf-8")
    assert text == sg.render_svg()
    root = ET.fromstring(text)
    assert root.tag.endswith("svg") and text.count("<circle") == 89 and text.count("<polyline") == 3
    for bad in ("<script", "href", "url(", "<image", "onload", "<foreignObject", "http://www.w3.org/1999/xlink"):
        assert bad not in text, bad


def test_theory_sheet_treats_the_terms_as_metaphors_with_the_criticism_stated_and_no_medical_claims():
    assert "metaphors for the paper, never as medical or scientific claims" in T["note"] and "pseudo-scientific" in T["note"] and "Nothing is trained or sent to any model" in T["note"]
    assert [t["id"] for t in T["terms"]] == ["desiring_machine", "body_without_organs", "rhizome", "deterritorialization", "plateau", "nomad_thought"]
    assert all(c in STAGE["claims"] for t in T["terms"] for c in t["claims"]) and "tension" in T["terms"][2] and "not covered by the search" in T["terms"][5]["note"]
    blob = json.dumps(T, ensure_ascii=False)
    for bad in ("治る", "効く", "効果が", "処方", "診断", "mg", "mL", "服用"):
        assert bad not in blob, bad
    assert any("not quotations" in g for g in T["guards"]) and any("no model is trained" in g for g in T["guards"])


def test_spin_code_and_history_of_ideas_match_the_ledger_and_keep_the_gaps_visible():
    by = {c["stageClaim"]: c for c in LEDGER["claims"] if c.get("stageClaim")}
    assert T["spin_code"]["snake"] == 0 and T["spin_code"]["tree"] == 1 and "verified" in T["spin_code"]["rule"] and by["c_serpent_tree"]["status"] == "unverified"
    H = {r["id"]: r for r in T["history_of_ideas"]["rows"]}
    assert "no dose, route, remedy, diagnosis or advice" in T["history_of_ideas"]["guard"] and "lower intelligence" in H["students"]["note"]
    assert H["blood"]["status"] == "reported" and "c_circulation_gap" in H["blood"]["note"] and by["c_circulation_gap"]["status"] == "search-gap" and H["substances"]["status"] == "unverified"
    assert all(c in STAGE["claims"] for r in H.values() for c in r["claims"])
    assert T["flower_and_hair"]["flower"]["angle_degrees"] == round(sg.GOLDEN_ANGLE_DEG, 4) and (NS / T["flower_and_hair"]["flower"]["image"]).exists()
    assert "hard-coded" in T["hard_coded_note"] and "nothing in this repository gives doses or diagnoses" in T["hard_coded_note"]


def test_gem_red_has_learned_the_istanbul_sheet_with_reported_statuses_and_no_blame():
    items = {i["id"]: i for i in KIT["learned"]["items"]}
    assert {"edict_303", "split_mausoleum", "imperial_library", "theory_sheet", "istanbul"} <= set(items)
    assert items["istanbul"]["status"] == "reported" and "犯人は名指さない" in items["imperial_library"]["topic"] and "空白" in items["edict_303"]["topic"]
    assert all(i["status"] != "verified" for i in KIT["learned"]["items"]) and all(c in STAGE["claims"] for i in KIT["learned"]["items"] for c in i["claims"])
