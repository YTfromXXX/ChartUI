#!/usr/bin/env python3
"""Two-task plan for tleibniz_OS and lenia_OS on the owner's AWS account: arithmetic and a run card only. Claude has no AWS access and ran nothing there.
One 12-qubit task per machine (tleibniz_OS = card 14, lenia_OS = card 1; the card number is the 4-bit SHA-(4) of the machine name). 0.03 s is not settable on Braket (shots are a count, not a duration), so each task's elapsed time is recorded instead.
Rates are the reported ones in play/aws_plan.json (unopened search summaries; check the current AWS pricing page). The yen rate is an assumption. Everything is provisional and not advice. Credits from other services (for example the Apollo server credit) do not pay AWS bills.
  python deck/two_shot_plan.py   # writes play/two_shot_plan.json"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
YEN_PER_USD = 150.0                      # assumption, to be replaced by the day's rate
BUDGET_YEN = 30000
TARGET_YEN = 999                         # "within several hundred yen": under 1,000 yen for both tasks together
MACHINES = (("tleibniz_OS", 756, 63), ("lenia_OS", 744, 62))


def _sha_n():
    sp = importlib.util.spec_from_file_location("sha_n_plan", HERE / "sha_n_plan.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.sha_n


def cost_usd(tasks, shots, per_task, per_shot):
    return round(tasks * (per_task + shots * per_shot), 4)


def build():
    plan = json.loads((ROOT / "play/aws_plan.json").read_text(encoding="utf-8"))
    per_task = plan["rates_reported_usd"]["per_task_usd"]
    rates = plan["rates_reported_usd"]["per_shot_usd_reported"]
    sha = _sha_n()
    machines = []
    for name, qubits, tiles in MACHINES:
        card = sha(name.encode("utf-8"), 4)
        machines.append({"name": name, "qubits_as_told": qubits, "tiling_tasks_of_12": tiles, "card": card, "card_file": "play/qcard12/qcard12_%02d.json" % card})
    scenarios = []
    for dev in ("IQM Garnet (20 qubits)", "IQM Emerald (54 qubits)", "IonQ Forte"):
        for shots in (10, 100):
            usd = cost_usd(2, shots, per_task, rates[dev])
            yen = round(usd * YEN_PER_USD)
            scenarios.append({"device": dev, "tasks": 2, "shots_per_task": shots, "usd": usd, "yen_at_assumed_rate": yen, "within_several_hundred_yen": yen <= TARGET_YEN, "within_30000_yen": yen <= BUDGET_YEN})
    full = [{"machine": n, "tasks": t, "device": "IQM Garnet (20 qubits)", "shots_per_task": 100, "usd": cost_usd(t, 100, per_task, rates["IQM Garnet (20 qubits)"]), "yen_at_assumed_rate": round(cost_usd(t, 100, per_task, rates["IQM Garnet (20 qubits)"]) * YEN_PER_USD)} for n, _, t in MACHINES]
    return {
        "format": "two-shot-plan/1", "isProvisional": True,
        "note": "Arithmetic and a run card only. Claude has no AWS access and has run nothing there. Rates are reported (unopened summaries) and the yen rate is an assumption. Not advice.",
        "owner_request_as_told": "2 shots of 0.03 s for tleibniz_OS and lenia_OS on Amazon's QPU environment; budget from 30,000 yen down to a few hundred yen",
        "reading": {"two_shots": "one 12-qubit task per machine (2 tasks); each task has its per-task fee plus a per-shot fee", "shot_duration": "0.03 s cannot be set; the elapsed time of each task is recorded instead (rule R6)", "machines_are_tilings": "744 = 62 x 12 and 756 = 63 x 12 are counts of independent 12-qubit tasks, not one connected circuit (rule R7)"},
        "machines": machines, "assumptions": {"yen_per_usd": YEN_PER_USD, "budget_yen": BUDGET_YEN, "target_yen": TARGET_YEN, "per_task_usd": per_task, "per_shot_usd": rates},
        "scenarios": scenarios, "full_tiling_on_garnet": full,
        "credits": "The 50 USD Apollo server credit is for that service; it does not pay AWS. AWS credits, if any, are the owner's own and only the owner can see them.",
        "run_card_owner_side": [
            "1. Use your own AWS account with single sign-on or a role; no key goes into this repository, the app or a chat",
            "2. In the Braket console, set a spending limit for the device first (R2), and check the current per-task and per-shot prices and the region",
            "3. pip install amazon-braket-sdk, then run each card on the local simulator: python deck/braket_runner_template.py --card 14 and --card 1",
            "4. For each machine, run ONE task: python deck/braket_runner_template.py --card <14 or 1> --tag <a different short name for each task, for example flower and snake> --device-arn <the ARN from the console> --per-shot-usd <the price shown> --shots 100 --max-usd 1 --i-accept-cost",
            "5. The runner refuses if the estimate is above --max-usd, writes the measured file next to the card (never over the original) and prints its SHA-256",
            "6. Sign each measured file yourself: python deck/sign_measured_file.py sign --key <your Ed25519 key> --file <measured file>; the chair does not sign",
            "7. Verify with the public key you keep elsewhere: python deck/sign_measured_file.py verify --file <file> --sig <file>.sig.json --public-key <key>",
            "8. Then tell me the counts and the elapsed times; I will record them in the paper as measured, provisional"],
        "rules": ["R1 simulator first", "R2 spending limit first", "R3 few shots, once", "R4 no key, account number or token in any file or chat", "R5 the holder signs; Claude never signs", "R6 no promise of 0.03 s", "R7 744 and 756 are task counts", "R9 publishing is the owner's decision"],
        "statuses": {"plan": "done", "local_simulator_run": "done in earlier steps (16 cards, parity 4e-16)", "aws_run": "not started, owner only", "signing": "not started, holder only"}}


def main():
    (ROOT / "play/two_shot_plan.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/two_shot_plan.json")


if __name__ == "__main__":
    main()
