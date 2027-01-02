#!/usr/bin/env python3
"""Reading B of the 256-qubit Cure-BMI test: 100 shots split over 22 independent 12-qubit tasks, and a checker for the result file the owner brings back.
Arithmetic and a checker only; nothing is sent to AWS from here. The last tile uses 4 of its 12 qubits (256 = 21 x 12 + 4). Rates are the reported ones (play/aws_plan.json).
  python deck/b_schedule.py                    # writes play/b_schedule.json and play/b_results_template.json
  python deck/b_schedule.py check RESULTS.json # checks a result file against the schedule (prints problems; exit 1 if any)"""
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
TILES, SHOTS_TOTAL, QUBITS_TARGET, TILE_QUBITS = 22, 100, 256, 12
DEVICE = "IonQ Forte"
BIT12 = re.compile(r"^[01]{12}$")


def _load(rel):
    sp = importlib.util.spec_from_file_location(rel, HERE / rel)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def build():
    jan, sha = _load("jan_plan.py"), _load("sha_n_plan.py")
    rates = json.loads((ROOT / "play/aws_plan.json").read_text(encoding="utf-8"))["rates_reported_usd"]
    shots = jan.split(SHOTS_TOTAL, TILES)
    used = [TILE_QUBITS] * (TILES - 1) + [QUBITS_TARGET - TILE_QUBITS * (TILES - 1)]
    tasks = []
    for i, (s, u) in enumerate(zip(shots, used)):
        card = sha.sha_n(b"cure-bmi-tile-%d" % i, 4)
        tasks.append({"index": i, "shots": s, "qubits_counted": u, "spare_qubits": TILE_QUBITS - u, "card": card, "card_file": "play/qcard12/qcard12_%02d.json" % card})
    est = jan.usd(TILES, SHOTS_TOTAL, rates["per_task_usd"], rates["per_shot_usd_reported"][DEVICE])
    return {"format": "b-schedule/1", "isProvisional": True, "device": DEVICE, "tiles": TILES, "shots_total": SHOTS_TOTAL, "qubits_target": QUBITS_TARGET, "qubits_counted_total": sum(used),
            "tasks": tasks, "estimate_usd": est, "suggested_max_usd_per_run": round(est * 1.25, 2),
            "note": "22 independent 12-qubit tasks, not one connected 256-qubit circuit. Tasks are submitted by the owner from the owner's own AWS session; the queue wait and any shot duration cannot be set. The card of a tile is the 4-bit SHA-(4) of its name (an assumption of this plan).",
            "after_the_run": ["fill the counts and the elapsed seconds into a copy of play/b_results_template.json", "python deck/b_schedule.py check <your file>", "the holder signs it: python deck/sign_measured_file.py sign --key <key> --file <your file>"]}


def template(sch):
    return {"format": "b-results/1", "tasks": [{"index": t["index"], "shots": t["shots"], "counts": {}, "elapsed_s": None} for t in sch["tasks"]]}


def check_results(sch, res):
    """A list of problems (empty when the result file agrees with the schedule). It never judges the counts themselves."""
    if not isinstance(res, dict) or res.get("format") != "b-results/1" or not isinstance(res.get("tasks"), list):
        return ["not a b-results/1 document"]
    out = []
    if len(res["tasks"]) != len(sch["tasks"]):
        out.append("expected %d tasks, got %d" % (len(sch["tasks"]), len(res["tasks"])))
    for want, got in zip(sch["tasks"], res["tasks"]):
        i = want["index"]
        if not isinstance(got, dict) or got.get("index") != i:
            out.append("task %d: index mismatch" % i)
            continue
        if got.get("shots") != want["shots"]:
            out.append("task %d: shots %r, scheduled %d" % (i, got.get("shots"), want["shots"]))
        counts = got.get("counts")
        if not isinstance(counts, dict) or not counts:
            out.append("task %d: no counts" % i)
        else:
            if any(not BIT12.match(str(k)) or not isinstance(v, int) or isinstance(v, bool) or v < 0 for k, v in counts.items()):
                out.append("task %d: counts must map 12-bit strings to non-negative integers" % i)
            elif sum(counts.values()) != want["shots"]:
                out.append("task %d: counts add up to %d, scheduled %d" % (i, sum(counts.values()), want["shots"]))
        e = got.get("elapsed_s")
        if not isinstance(e, (int, float)) or isinstance(e, bool) or e < 0:
            out.append("task %d: elapsed_s must be a non-negative number" % i)
    return out


def main(argv):
    sch = build()
    if argv and argv[0] == "check":
        problems = check_results(sch, json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8")))
        print("\n".join(problems) if problems else "OK: the result file agrees with the schedule")
        return 1 if problems else 0
    (ROOT / "play/b_schedule.json").write_text(json.dumps(sch, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "play/b_results_template.json").write_text(json.dumps(template(sch), indent=1) + "\n", encoding="utf-8")
    print("wrote play/b_schedule.json and play/b_results_template.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
