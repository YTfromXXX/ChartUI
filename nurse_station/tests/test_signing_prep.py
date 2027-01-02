import copy
import importlib.util
import itertools
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("signing_prep", NS / "deck/signing_prep.py")
sp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sp)
D = json.loads((NS / "play/signing_prep.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_the_file_is_current_and_holds_no_secret():
    assert D == sp.build()
    blob = json.dumps(D, ensure_ascii=False) + PAPER
    for bad in ("@gmail", "@icloud", "@mail.com", "BEGIN PRIVATE", "sk-", "crn:v1", "apikey", "password="):
        assert bad not in blob.lower()


def test_the_two_machines_are_owner_reported_unverified_and_fit_the_cards_of_12_with_no_spare():
    a, b = D["machines"]
    assert (a["name"], a["qubits"]) == ("tleibniz_OS", 756) and (b["name"], b["qubits"]) == ("lenia_OS", 744)
    assert a["previously_recorded_as"] == "thelm_Leibniz_OS" and all(m["spelling_confirmed_by_owner"] for m in D["machines"])
    assert all(m["owner_reported"] and not m["verified_by_claude"] and m["spare"] == 0 and not m["classical_simulation_possible"] for m in D["machines"])
    assert (a["cards_of_12"], b["cards_of_12"]) == (63, 62) and a["digits_of_states_2_pow_n"] == len(str(2 ** 756)) == 228 and b["digits_of_states_2_pow_n"] == len(str(2 ** 744)) == 224


def test_flower_and_hair_are_complements_and_the_extension_is_a_ground_state_by_exhaustive_enumeration():
    an = D["annealing"]
    assert int("010", 2) ^ int("101", 2) == 0b111 and an["flower_xor_hair"] == "111" and an["hamming_distance"] == 3
    energies = [sp.energy("".join(t)) for t in itertools.product("01", repeat=8)]
    assert len(energies) == 256 == an["configurations"] and min(energies) == -4 == an["ground_energy"] and energies.count(-4) == 16 == an["ground_states"]
    assert {int(k): v for k, v in an["energy_histogram"].items()} == {e: energies.count(e) for e in sorted(set(energies))} == {-4: 16, -2: 64, 0: 96, 2: 64, 4: 16}
    ex = an["extension"]
    assert (ex["snake_ABCD"], ex["tree_ABCD"], ex["configuration"]) == ("0101", "1010", "01011010") and ex["energy"] == -4 == sp.energy("01011010") and ex["is_a_ground_state"] and ex["pairs_anti_aligned"]
    assert "no annealer was used" in an["method"] and "アニーリングの装置は使っていない" in PAPER


def test_what_is_signed_is_only_hashes_nothing_is_signed_and_claude_neither_signs_nor_goes_to_aws():
    w = D["what_is_signed"]
    assert w["signatures"] == {"deliverable_list": None, "evidence_bundle": None} and w["signed_by_claude"] is False and "it works" in w["not_signed"]
    v = D["venue"]
    assert v["claude_can_go"] is False and v["claude_has_aws_access"] is False
    assert "私は署名せず、AWS には出かけられない" in PAPER and "署名しない" in " ".join(D["security"])


def test_the_distribution_intent_is_recorded_as_the_owners_with_the_slot_left_open_and_no_legal_promise():
    d = D["distribution_intent"]
    assert d["where_and_when"] == "{あとで記載}" and d["declared_by"] == "the owner" and d["legal_promise"] is False and d["promise_made_by_claude"] is False
    assert "{あとで記載}" in PAPER and "法的な約束ではなく、私が代わって約束するものでもない" in PAPER and "在庫リスト(ボタニカルCRNファイル)" in PAPER and "メモリーカード" in PAPER


def test_checklist_security_and_verification_are_complete_and_honest():
    assert [c["id"] for c in D["checklist"]] == ["P%d" % i for i in range(1, 13)] and len(D["security"]) == 10 and len(D["receiver_verification"]) == 5
    done = [c["id"] for c in D["checklist"] if c["status"].startswith("済み")]
    assert done == ["P3", "P6", "P7"] and all(c["status"].startswith("未") or c["status"].startswith("済み") for c in D["checklist"])
    assert "量子ビット数は、鍵の長さではない" in " ".join(D["security"])


@pytest.mark.parametrize("edit", [
    lambda d: d["machines"][0].update(verified_by_claude=True), lambda d: d["venue"].update(claude_can_go=True), lambda d: d["what_is_signed"]["signatures"].update(evidence_bundle="ab"),
    lambda d: d["distribution_intent"].update(legal_promise=True), lambda d: d["checklist"][1].update(status="済み"), lambda d: d["annealing"].update(ground_states=8),
])
def test_tampering_is_detected(edit):
    d = copy.deepcopy(D)
    edit(d)
    assert d != sp.build()
