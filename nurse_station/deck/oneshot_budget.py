#!/usr/bin/env python3
"""One-shot budget calculator: from a BUDGET band (yen) of the owner's own cloud spend to what a single quantum shot costs and how many one-shot tasks fit. Arithmetic only: nothing is sent to any cloud.
The band is a spending budget. It is NOT a price of BCRN_File, of the app or of anything sold, and nothing here sets or maintains a price.
A 'one shot' = one task with one shot = the per-task fee + one per-shot fee. Rates are the reported ones of play/aws_plan.json (unopened summaries; check the current page); the yen rate is an input.
  python deck/oneshot_budget.py   # writes play/oneshot_budget.json (example bands)"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMPLIED_YEN_PER_USD = 159.2                    # 47,762 yen shown as the 300 USD trial credit: implied, not an exchange-rate guarantee


def rates():
    r = json.loads((ROOT / "play/aws_plan.json").read_text(encoding="utf-8"))["rates_reported_usd"]
    return r["per_task_usd"], r["per_shot_usd_reported"]


def one_shot(lo_yen, hi_yen, yen_per_usd=IMPLIED_YEN_PER_USD, shots=1):
    """For a budget band lo..hi (yen): per device, the yen cost of one task with `shots` shots, and how many such tasks fit in lo and in hi."""
    for v in (lo_yen, hi_yen):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
            raise ValueError("the budget band must be positive numbers")
    if lo_yen > hi_yen or not isinstance(shots, int) or isinstance(shots, bool) or shots < 1 or yen_per_usd <= 0:
        raise ValueError("lo <= hi, shots >= 1 and a positive rate are required")
    per_task, per_shot = rates()
    rows = []
    for dev, rate in per_shot.items():
        usd = round(per_task + shots * rate, 6)
        yen = usd * yen_per_usd
        rows.append({"device": dev, "usd_per_task": usd, "yen_per_task": round(yen, 2), "tasks_in_lo": int(lo_yen // yen), "tasks_in_hi": int(hi_yen // yen), "one_shot_fits_in_lo": yen <= lo_yen})
    return rows


def build():
    bands = [(100, 500), (500, 3000), (3000, 30000)]
    return {"format": "oneshot-budget/1", "isProvisional": True,
            "note": "Arithmetic only. The band is the owner's cloud-spend budget, NOT a price of BCRN_File or the app. Rates are reported and unverified; the yen rate is an input (implied 159.2 from the 47,762-yen trial figure). Not advice.",
            "implied_yen_per_usd": IMPLIED_YEN_PER_USD, "definition": "one task with one shot = per-task fee + one per-shot fee",
            "examples": [{"band_yen": [lo, hi], "one_shot": one_shot(lo, hi)} for lo, hi in bands],
            "per_layer_round": {"meaning": "one one-shot task for each of the five botanical layers (5 tasks)", "tasks": 5, "yen_by_device": {r["device"]: round(5 * r["yen_per_task"], 2) for r in one_shot(100, 200)}},
            "guards": ["spending limit on the device first (R2)", "the local simulator first (R1)", "the owner submits from the owner's own session; Claude cannot", "a shot duration cannot be set (R6)"]}


def main():
    (ROOT / "play/oneshot_budget.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/oneshot_budget.json")


if __name__ == "__main__":
    main()
