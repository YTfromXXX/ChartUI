#!/usr/bin/env python3
"""The AWS connection and run plan for the Sonnet Browser (PLAN ONLY: nothing is connected, run, signed or published here) and the sixteen 'qcard12/1' card files.
 * play/aws_plan.json: the owner's plan as told, what Amazon Braket can and cannot do (from a search of the documentation and pricing pages, summaries only, pages unopened), the honest tiling (744 = 62 x 12, 756 = 63 x 12 independent 12-qubit tasks), a cost formula with REPORTED rates, the owner-side connection steps, the iOS app design (search engine, a 3-card tarot spread) and the rules.
 * play/qcard12/qcard12_00..15.json: a card's circuit, its exactly computed distribution (pure-Python state vector, cross-checked against Braket's local simulator to 4e-16), EMPTY slots for the measured results, a SHA-256 and an EMPTY signature slot.
Standard library only (the Braket cross-check is in deck/braket_runner_template.py and the tests, skipped without the SDK).

  python deck/aws_plan.py"""
import hashlib
import importlib.util
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
_sp = importlib.util.spec_from_file_location("poster_v4", HERE / "deck/poster_v4.py")
v4 = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(v4)
RATES = {"per_task_usd": 0.30, "per_shot_usd_reported": {"IQM Garnet (20 qubits)": 0.00145, "IQM Emerald (54 qubits)": 0.0016, "IonQ Forte": 0.08}}


def ops(card):
    out = [["x", 8 + b] for b in range(4) if card >> b & 1]
    out += [["h", q] for q in range(8)]
    out += [["zz", k, 4 + k, (k + 1) * (card + 1) * math.pi / 32] for k in range(4)]
    out += [["h", q] for q in range(8)]
    return out


def spin_distribution(card):
    st = v4.card_state(card)
    p = [0.0] * 256
    for i, a in enumerate(st):
        p[i & 255] += abs(a) ** 2
    return [round(x, 10) for x in p]            # index i: bit k of i is qubit k (snake A-D = qubits 0-3, tree A-D = 4-7)


def card_file(card):
    body = {"format": "qcard12/1", "card": card, "qubits": 12, "layout": {"snake_plus_ABCD": [0, 1, 2, 3], "tree_minus_ABCD": [4, 5, 6, 7], "card_number_bits": [8, 9, 10, 11]},
            "circuit": [[o[0]] + [x if isinstance(x, int) else repr(x) for x in o[1:]] for o in ops(card)],
            "simulated": {"method": "pure-Python state vector (deck/poster_v4.py); cross-checked against Braket's local simulator to 4e-16", "spin_distribution_256": spin_distribution(card), "index_rule": "index i: bit k of i is qubit k"},
            "measured": {"device": None, "task_id": None, "shots": None, "counts": None, "started_at": None, "duration_seconds": None}}
    canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    body["sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    body["signature"] = {"ed25519_holder": None, "signed_by_claude": False}
    return body


def tiling(qubits):
    return {"qubits": qubits, "tasks_of_12_qubits": qubits // 12, "divides_exactly": qubits % 12 == 0, "independent_tasks": True, "one_connected_circuit": False}


def cost(tasks, shots, per_shot):
    return round(tasks * (RATES["per_task_usd"] + shots * per_shot), 2)


def build_plan():
    costs = [{"device": d, "tasks": t, "shots_per_task": sh, "usd": cost(t, sh, r)} for d, r in RATES["per_shot_usd_reported"].items() for t in (62, 63) for sh in (100, 1000)]
    return {"format": "aws-plan/1", "isProvisional": True,
            "note": "PLAN ONLY. Nothing is connected to AWS, run, benchmarked, signed or published here, and Claude has no AWS access and no keys. The Braket facts are summaries of a documentation and pricing search; the pages were not opened, so they are reported, not verified, and the current AWS pages decide. No key, token, account number or address is stored. No pressure.",
            "owner_plan_as_told": {"wig": {"materials_yen": 1500, "labour_hours": 3, "includes": "the tarot card event arrangement built into the wig"}, "machines": [{"name": "tleibniz_OS", "previously_recorded_as": "thelm_Leibniz_OS", "spelling_confirmed_by_owner": True, "qubits": 756}, {"name": "lenia_OS", "spelling_confirmed_by_owner": True, "qubits": 744}],
                                  "shot_duration_wish_seconds": 0.03, "deliver": "the 12-qubit file format", "app": {"name": "Sonnet Browser", "platform": "iOS only", "price_incl_tax_yen": 1500, "contains": ["a search engine", "a 3-card tarot (event arrangement) picker"], "aws_connection": "asked how"}},
            "braket_reported": {"devices": [{"provider": "IQM", "name": "Garnet", "qubits": 20, "kind": "gate"}, {"provider": "IQM", "name": "Emerald", "qubits": 54, "kind": "gate"}, {"provider": "Rigetti", "name": "Ankaa-3", "qubits": 84, "kind": "gate"}, {"provider": "QuEra", "name": "Aquila", "qubits": "hundreds of atoms", "kind": "analog Hamiltonian simulation"}, {"provider": "IonQ", "name": "Forte / Aria", "qubits": "not confirmed", "kind": "gate"}],
                                "simulators": ["SV1 (state vector)", "DM1 (density matrix)", "TN1 (tensor network)"], "gate_model_device_with_700_plus_qubits_found": False, "pricing_structure": "a per-task fee plus a per-shot fee that depends on the device; spending limits can be set per device",
                                "shots": "a number of shots per task (for example 10 to 100,000 depending on the device), not a duration", "source_status": "reported: search summaries of the AWS pages, unopened"},
            "feasibility": {"single_744_or_756_qubit_gate_circuit_on_braket": False, "shot_duration_0_03_s_settable": False, "alternative": "run independent 12-qubit tasks: 744 = 62 x 12 and 756 = 63 x 12, so the 'qubit total' is a tiling, not one connected circuit; benchmark each task's elapsed time and counts instead of setting 0.03 s",
                            "tilings": [tiling(744), tiling(756)], "classical_joint_simulation_possible": False},
            "cost_formula": "tasks x (per_task + shots x per_shot), using the rates below", "rates_reported_usd": RATES, "cost_examples_usd": costs,
            "connection_steps_owner_side": [["P1", "AWS の口座と、最小の権限(Braket を使う権限だけ)、多要素認証を整える"], ["P2", "費用の上限(予算と、装置ごとの支出の上限)を、実行の前に設定する"], ["P3", "自分の端末に SDK を入れる(pip install amazon-braket-sdk)。鍵はリポジトリにもアプリにも入れない"], ["P4", "deck/braket_runner_template.py を、ローカルのシミュレータで動かす(AWS に接続しない)"],
                                            ["P5", "シミュレータ(SV1)で、1枚のカードを、少ないショット数で動かす"], ["P6", "実機で、1枚のカードを、100ショット程度で1回だけ動かし、費用と所要時間を記録する"], ["P7", "結果のファイル(qcard12)の measured 欄を埋め、要約を計算し、保有者が署名する"], ["P8", "62 個と 63 個の独立した依頼は、費用を見積もってから、あなたの決定で、実行する"]],
            "ios_app": {"platform": "iOS only", "price_incl_tax_yen": 1500, "holds_aws_credentials": False, "calls_braket_directly": False, "reads": "signed static result files (the qcard12 files), bundled or fetched over HTTPS", "why": "a one-time 1,500 yen price cannot pay for per-use quantum tasks, and credentials must not be in an app",
                        "search_engine": {"decided": False, "note": "still one of the owner's open decisions"},
                        "tarot": {"spread_of": 3, "positions": ["きっかけ", "いま", "つぎ"], "deck_default": "the 16 qcard12 cards", "ordered_spreads_of_16": 16 * 15 * 14, "deck_alternative_major_arcana_22": 22 * 21 * 20, "each_card_is_a_12_qubit_file": True, "three_cards_total_qubits": 36, "joint_state_simulable": False, "entertainment_only": True, "no_medical_legal_financial_advice": True},
                        "owner_needs": ["an Apple Developer account (the owner's)", "the store review rules checked", "a privacy statement"], "claude_can_publish": False},
            "rules": [["R1", "シミュレータで確かめてから、実機を使う"], ["R2", "費用の上限を決めてから、依頼を出す"], ["R3", "最初は少ないショット数(100程度)で、1回だけ"], ["R4", "鍵、口座番号、トークンを、リポジトリ、アプリ、会話に入れない"], ["R5", "結果のファイルは、要約を計算し、保有者が署名する。議長は署名しない"], ["R6", "0.03秒は約束しない。依頼ごとの所要時間を記録する"],
                      ["R7", "744と756は、12量子ビットの独立した依頼の数(62と63)として書く。1つの回路とは書かない"], ["R8", "装置の名前は tleibniz_OS と lenia_OS に確定した(あなたが確認済み。以前の thelm_Leibniz_OS は、古い記録)"], ["R9", "配布と公開は、あなたが決める"], ["R10", "タロットは娯楽。医療・法律・お金の助言にしない。急がせない。休んでよい"]],
            "statuses": {"connected_to_aws": False, "run_on_hardware": False, "benchmarked": False, "signed": False, "published": False}}


if __name__ == "__main__":
    (HERE / "play/aws_plan.json").write_text(json.dumps(build_plan(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for c in range(16):
        (HERE / ("play/qcard12/qcard12_%02d.json" % c)).write_text(json.dumps(card_file(c), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("wrote play/aws_plan.json and 16 card files")
