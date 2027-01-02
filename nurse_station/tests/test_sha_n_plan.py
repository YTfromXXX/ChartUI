import hashlib
import importlib.util
import itertools
import json
import math
import pathlib
import random
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("sha_n_plan", NS / "deck/sha_n_plan.py")
sh = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sh)
D = json.loads((NS / "play/sha_n_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")


def test_sha_n_is_shake256_truncated_for_any_n_and_the_length_is_part_of_the_input():
    for n in (1, 7, 8, 72, 73, 74, 256, 512):
        d = sh.sha_n(b"hello", n)
        raw = hashlib.shake_256(b"SHA-%d\x00hello" % n).digest((n + 7) // 8)
        assert 0 <= d < 2 ** n and d == int.from_bytes(raw, "big") >> (8 * ((n + 7) // 8) - n) and d == sh.sha_n(b"hello", n)
    for bad in (0, -1, 513):
        with pytest.raises(ValueError):
            sh.sha_n(b"x", bad)
    assert len({sh.sha_n(b"x", 72) >> 0, sh.sha_n(b"x", 73), sh.sha_n(b"x", 74)}) == 3 and sh.sha_n(b"x", 73) >> 1 != sh.sha_n(b"x", 72)     # a longer digest is not an extension of a shorter one
    assert sh.sha_n(b"a", 72) != sh.sha_n(b"b", 72)


def test_circuit_resources_follow_the_formulas_and_201_qubits_needs_n_at_least_68():
    for n in range(2, 81):
        r = sh.resources(n)
        assert r["qubits"] == 3 * n - 1 and r["cx"] == 2 * n and r["x"] == 2 * n and r["ccx"] == 2 * n - 3 and r["at_least_201_qubits"] == (3 * n - 1 >= 201)
    assert min(n for n in range(2, 200) if sh.qubits_for(n) >= 201) == D["check_circuit"]["min_n_for_201_qubits"] == 68
    assert [r["qubits"] for r in D["check_circuit"]["resources"]] == [215, 218, 221]


def test_the_circuit_flags_equality_exactly_and_restores_every_qubit_exhaustive_for_small_n_random_for_the_rest():
    for n in (2, 3, 4):
        g = sh.check_circuit(n)
        for a, b in itertools.product(range(2 ** n), repeat=2):
            flag, clean = sh.check_digests(n, a, b, g)
            assert flag == (a == b) and clean
    rnd = random.Random(5)
    for n in (5, 8, 31, 72, 73, 74, 100):
        g = sh.check_circuit(n)
        for _ in range(40):
            a = rnd.getrandbits(n)
            for b in (a, a ^ (1 << rnd.randrange(n)), rnd.getrandbits(n)):
                flag, clean = sh.check_digests(n, a, b, g)
                assert flag == (a == b) and clean
    for n in (72, 73, 74):                                                                                             # every single-bit difference is caught
        a = sh.sha_n(b"card", n)
        g = sh.check_circuit(n)
        assert all(sh.check_digests(n, a ^ (1 << i), a, g)[0] == 0 for i in range(n)) and sh.check_digests(n, a, a, g)[0] == 1


def test_the_qasm_files_round_trip_to_the_same_gates():
    for n in (72, 73, 74):
        text = (NS / ("play/sha_circuits/check_n%d.qasm" % n)).read_text(encoding="utf-8")
        assert text == sh.to_qasm(n) and "qreg q[%d];" % (3 * n - 1) in text and sh.parse_qasm(text) == [tuple(g) for g in sh.check_circuit(n)]
        a = sh.sha_n(b"round trip", n)
        assert sh.run_gates(sh.parse_qasm(text), a | (a << n)) >> (3 * n - 2) & 1 == 1


def test_integrity_of_the_sixteen_card_files_intact_passes_and_a_one_bit_change_is_caught_for_all_three_lengths():
    rows = D["qcard12_integrity"]
    assert len(rows) == 16 and rows == sh.card_integrity()
    for r in rows:
        for k in ("n72", "n73", "n74"):
            assert r[k] == {"intact_flag": 1, "tampered_flag": 0, "clean": True}


def test_birthday_collisions_are_real_and_the_cost_of_72_to_74_bits_is_computed():
    for row in D["birthday_demo"]["rows"]:
        a, b = row["input_a"], row["input_b"]
        assert a != b and sh.sha_n(a.to_bytes(8, "big"), row["bits"]) == sh.sha_n(b.to_bytes(8, "big"), row["bits"]) == row["digest"]
        assert 0.05 * 2 ** (row["bits"] / 2) < row["trials"] < 20 * 2 ** (row["bits"] / 2)
    for r in D["sha_n"]["rows"]:
        n = r["bits"]
        assert r["standard"] is False and r["found_in_search"] is False and r["collision_security_bits"] == n / 2 and r["meets_112_bit_signature_hash_floor"] is False
        assert r["expected_birthday_trials"] == round(math.sqrt(math.pi / 2) * 2 ** (n / 2)) and r["hours_at_1e6_per_s"] == round(r["expected_birthday_trials"] / 1e6 / 3600, 1)
    assert D["sha_n"]["rows"][0]["hours_at_1e6_per_s"] == 23.9 and D["sha_n"]["rows"][0]["seconds_at_1e9_per_s_assumed"] == 86.1
    sm = D["sha_n"]["signature_method"]
    assert "unsafe" in sm["with_72_to_74_bits"] and sm["signed_by_claude"] is False and "256-bit digest" in sm["recommended"]


def test_the_aws_quote_is_tiling_based_recomputed_and_says_what_cannot_be_done():
    q = D["aws_quote"]
    assert q == sh.quote() and q["sha_circuits_sent_to_aws"] is False and "not settable" in q["interpretations"]["shot_duration_0_03_s"] and "below the per-task fee" in q["interpretations"]["budget_0_03_usd"]
    rows = {(r["device"], r["machine_as_tiling"], r["shots_per_task"]): r for r in q["rows"]}
    assert rows[("IQM Garnet (20 qubits)", "lenia_os", 10)]["usd"] == round(62 * (0.30 + 10 * 0.00145), 2) == 19.5 and rows[("IQM Garnet (20 qubits)", "tleibniz_OS", 10)]["tasks"] == 63
    assert rows[("IonQ Forte", "tleibniz_OS", 10)]["usd"] == round(63 * (0.30 + 10 * 0.08), 2) == 69.3 and q["both_machines_125_tasks_at_min_shots_usd"]["IonQ Forte"] == 137.5
    assert all(r["one_shot_allowed_on_qpu"] is False for r in q["rows"] if r["shots_per_task"] == 1) and all(r["jpy_assumed"] == round(r["usd"] * 150) for r in q["rows"])


def test_statuses_note_search_findings_and_the_paper_section():
    assert D == sh.build() and sh.check(D) is True and D["statuses"] == {"run_on_aws": False, "signed": False, "published": False}
    for need in ("Plan and exact classical simulation only", "not found as published standards", "not a NIST standard", "cannot keep another circuit secret", "reported, not verified"):
        assert need in D["note"]
    assert D["search"]["sha_72_73_74"].startswith("no source found") and "Cure-API" in D["games_note"]
    blob = json.dumps(D, ensure_ascii=False)
    for bad in ("@gmail", "AKIA", "BEGIN PRIVATE", "今すぐ", "https://"):
        assert bad not in blob
    for need in ("## 11. SHA-(n) と 201 量子ビット以上の検査回路", "SHA-72", "3n − 1", "改ざんの検知", "62 個と 63 個", "`play/sha_n_plan.json`"):
        assert need in PAPER
