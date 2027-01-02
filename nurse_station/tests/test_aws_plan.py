import hashlib
import importlib.util
import json
import math
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("aws_plan", NS / "deck/aws_plan.py")
ap = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ap)
P = json.loads((NS / "play/aws_plan.json").read_text(encoding="utf-8"))
PAPER = (NS / "docs/papers/sonnet_browser_paper.md").read_text(encoding="utf-8")
TEMPLATE = (NS / "deck/braket_runner_template.py").read_text(encoding="utf-8")


def test_the_plan_is_current_and_says_nothing_is_connected_run_signed_or_published():
    assert P == ap.build_plan() and P["statuses"] == {"connected_to_aws": False, "run_on_hardware": False, "benchmarked": False, "signed": False, "published": False}
    for need in ("PLAN ONLY", "no AWS access and no keys", "reported, not verified", "No key, token, account number or address is stored"):
        assert need in P["note"]
    blob = json.dumps(P, ensure_ascii=False)
    for bad in ("AKIA", "aws_secret", "@gmail", "@icloud", "BEGIN PRIVATE", "今すぐ", "期間限定", "残りわずか", "https://"):
        assert bad not in blob


def test_no_braket_device_reaches_700_qubits_so_744_and_756_are_a_tiling_of_independent_12_qubit_tasks():
    b, f = P["braket_reported"], P["feasibility"]
    assert b["gate_model_device_with_700_plus_qubits_found"] is False and all(not isinstance(d["qubits"], int) or d["qubits"] < 700 for d in b["devices"])
    assert f["single_744_or_756_qubit_gate_circuit_on_braket"] is False and f["shot_duration_0_03_s_settable"] is False and "not a duration" in b["shots"]
    t744, t756 = f["tilings"]
    assert (t744["tasks_of_12_qubits"], t756["tasks_of_12_qubits"]) == (62, 63) == (744 // 12, 756 // 12) and 62 * 12 == 744 and 63 * 12 == 756 and t744["divides_exactly"] and not t744["one_connected_circuit"] and not t756["one_connected_circuit"]
    assert not f["classical_joint_simulation_possible"]
    assert "744と756は、12量子ビットの独立した依頼の数(62と63)として書く" in " ".join(r[1] for r in P["rules"])


def test_cost_examples_follow_the_formula_with_the_reported_rates_and_the_risky_one_is_visible():
    ex = P["cost_examples_usd"]
    assert len(ex) == 12 and all(e["usd"] == round(e["tasks"] * (0.30 + e["shots_per_task"] * P["rates_reported_usd"]["per_shot_usd_reported"][e["device"]]), 2) for e in ex)
    forte = [e for e in ex if e["device"] == "IonQ Forte" and e["tasks"] == 63 and e["shots_per_task"] == 1000][0]
    garnet = [e for e in ex if e["device"].startswith("IQM Garnet") and e["tasks"] == 62 and e["shots_per_task"] == 100][0]
    assert forte["usd"] == 5058.9 == round(63 * (0.30 + 1000 * 0.08), 2) and garnet["usd"] == round(62 * (0.30 + 100 * 0.00145), 2) == 27.59                          # the spread between devices is large: set the spending limit first
    assert P["rates_reported_usd"]["per_task_usd"] == 0.30 and P["braket_reported"]["source_status"].startswith("reported")


def test_sixteen_card_files_are_recomputed_hashed_with_empty_measured_and_signature_slots():
    files = sorted((NS / "play/qcard12").glob("qcard12_*.json"))
    assert [f.name for f in files] == ["qcard12_%02d.json" % i for i in range(16)]
    for i, f in enumerate(files):
        d = json.loads(f.read_text(encoding="utf-8"))
        assert d == ap.card_file(i) and d["format"] == "qcard12/1" and d["card"] == i and d["qubits"] == 12
        assert abs(sum(d["simulated"]["spin_distribution_256"]) - 1) < 1e-8 and len(d["simulated"]["spin_distribution_256"]) == 256
        assert set(d["measured"].values()) == {None} and d["signature"] == {"ed25519_holder": None, "signed_by_claude": False}
        body = {k: v for k, v in d.items() if k not in ("sha256", "signature")}
        assert d["sha256"] == hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    assert not list((NS / "play/qcard12").glob("*.measured.json"))                                                             # a measured copy is the owner's, never committed by Claude


def test_the_ios_app_design_keeps_keys_out_and_reads_signed_files_and_the_tarot_counts_are_right():
    a = P["ios_app"]
    assert a["platform"] == "iOS only" and a["price_incl_tax_yen"] == 1500 and a["holds_aws_credentials"] is False and a["calls_braket_directly"] is False and a["claude_can_publish"] is False and a["search_engine"]["decided"] is False
    t = a["tarot"]
    assert t["ordered_spreads_of_16"] == 16 * 15 * 14 == 3360 and t["deck_alternative_major_arcana_22"] == 22 * 21 * 20 == 9240 and t["three_cards_total_qubits"] == 3 * 12 == 36 and t["joint_state_simulable"] is False
    assert t["entertainment_only"] and t["no_medical_legal_financial_advice"] and len(t["positions"]) == 3
    assert [s[0] for s in P["connection_steps_owner_side"]] == ["P%d" % i for i in range(1, 9)] and [r[0] for r in P["rules"]] == ["R%d" % i for i in range(1, 11)]
    m0, m1 = P["owner_plan_as_told"]["machines"]
    assert (m0["name"], m0["qubits"], m0["previously_recorded_as"], m0["spelling_confirmed_by_owner"]) == ("tleibniz_OS", 756, "thelm_Leibniz_OS", True) and (m1["name"], m1["qubits"]) == ("lenia_OS", 744) and "tleibniz_OS と lenia_OS に確定した" in " ".join(r[1] for r in P["rules"])
    assert P["owner_plan_as_told"]["shot_duration_wish_seconds"] == 0.03


def test_the_runner_template_has_cost_guards_and_never_reads_a_key():
    for need in ("--i-accept-cost", "--max-usd", "nothing was sent", "LocalSimulator", "never reads a key from a file"):
        assert need in TEMPLATE
    for bad in ("aws_access_key_id", "aws_secret_access_key", "AKIA", "open(\".aws", "credentials ="):
        assert bad not in TEMPLATE
    assert TEMPLATE.index("est > a.max_usd") < TEMPLATE.index("from braket.aws import AwsDevice")                              # the limit is checked before anything can be sent


def test_the_paper_has_the_aws_section_with_the_honest_statements():
    for need in ("## 9. AWS 接続と実行の計画", "744 = 12 × 62", "756 = 12 × 63", "0.03 秒", "ショット", "実機へのアクセスは、私にはない", "あなたの決定"):
        assert need in PAPER
    assert "S5 | cure-api のサーバーへの配布 | 未" in PAPER and "`play/aws_plan.json`" in PAPER


@pytest.mark.skipif(importlib.util.find_spec("braket") is None, reason="the Braket SDK is not installed")
def test_braket_local_simulator_agrees_with_the_pure_python_cards_on_all_sixteen():
    from braket.circuits import Circuit
    from braket.devices import LocalSimulator
    for card in range(16):
        c = Circuit()
        for q in range(12):
            c.i(q)
        for op in ap.ops(card):
            if op[0] == "x":
                c.x(op[1])
            elif op[0] == "h":
                c.h(op[1])
            else:
                c.zz(op[1], op[2], op[3])
        c.probability()
        pb = [float(x) for x in LocalSimulator().run(c, shots=0).result().values[0]]
        mine = ap.v4.card_state(card)
        assert max(abs(p - abs(mine[int(format(i, "012b")[::-1], 2)]) ** 2) for i, p in enumerate(pb)) < 1e-12
