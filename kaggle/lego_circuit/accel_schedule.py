"""A 400-year calendar plan for accelerator warm-up, an OS health lane and an "IBM bike kit status" check lane. A PLAN ONLY: nothing here runs, starts a timer, holds a
credential or contacts a service; it answers "what is due on this date" so a person or an operator-run job can act on it.

Lanes are independent (parallel): none waits for another and none shares a file or lock.
  os     daily: PinkPop-OS health (GET /api/v1/pinkpop/health, local, 0 s); first Monday: grid nonce-file compaction (operator token held by the operator)
  accel  daily: W0 local simulation of all units (0 hardware s); every Monday: W1 canary (calibrates seconds per 1k shots); first Monday: W2-W4 chain after W1,
         sized by accel_plan.plan() to stay inside the daily cap; Jan 1: local review; Jan 1 of a century year: policy and device review
  kit    every Monday: "IBM bike kit status check" as a MANUAL item with no defined target (nothing in the notes says what the kit is, so there is nothing to automate)
Any failed job or gate stops the accel chain until a person resumes it. The cap (600 s a day, 20% reserved) is read from the December 2026 campaign config; no later campaign
exists, so 2027 onward is a template. 400 Gregorian years are exactly 146,097 days (97 leap years), so every weekday occurs 20,871 times.
"""
import calendar
from datetime import date, timedelta

import accel_plan as AP

START = date(2026, 12, 20)


def end_of(years: int = 400, start: date = START) -> date:
    return start.replace(year=start.year + years)               # exclusive; the 20th of December never falls on 29 February


def first_monday(d: date) -> bool:
    return d.weekday() == 0 and d.day <= 7


def due(d: date, plan: dict | None = None) -> list[dict]:
    plan = plan or AP.plan(18, AP.load_cap_seconds())
    st = {s["stage"]: s for s in plan["stages"]}
    out = [{"lane": "os", "id": "os.health", "est_s": 0, "target": "GET /api/v1/pinkpop/health (local)"},
           {"lane": "accel", "id": "accel.W0", "est_s": 0, "target": "local simulation of 18 units"}]
    if d.weekday() == 0:
        out += [{"lane": "accel", "id": "accel.W1", "est_s": round(st["W1"]["est_s"], 1), "target": "canary on the account owner's device; measure s per 1k shots"},
                {"lane": "kit", "id": "kit.status_check", "est_s": 0, "target": None, "manual": True, "note": "IBM bike kit is not defined; a person decides what to check"}]
    if first_monday(d):
        out += [{"lane": "accel", "id": f"accel.{k}", "est_s": round(st[k]["est_s"], 1), "target": f"{st[k]['jobs']} jobs x {st[k]['shots']} shots (re-planned from the W1 measurement)"} for k in ("W2", "W3", "W4")]
        out.append({"lane": "os", "id": "os.grid_compact", "est_s": 0, "target": "POST /api/v1/grid/compact (operator)"})
    if d.month == 1 and d.day == 1:
        out.append({"lane": "accel", "id": "accel.review", "est_s": 0, "target": "local review of units, thresholds, assumed rate"})
        if d.year % 100 == 0:
            out.append({"lane": "accel", "id": "accel.policy_review", "est_s": 0, "target": "is the device still offered, is the daily cap still the same, are the notes still true"})
    return out


def summary(years: int = 400, start: date = START) -> dict:
    plan, end, d = AP.plan(18, AP.load_cap_seconds()), end_of(years, start), start
    counts, days, peak, hw, leap = {}, 0, 0.0, 0.0, 0
    while d < end:
        tasks = due(d, plan)
        s = sum(t["est_s"] for t in tasks)
        peak, hw, days = max(peak, s), hw + s, days + 1
        for t in tasks:
            counts[t["id"]] = counts.get(t["id"], 0) + 1
        leap += d.month == 2 and d.day == 29
        d += timedelta(days=1)
    return {"start": start.isoformat(), "end_exclusive": end.isoformat(), "days": days, "leap_days": leap, "counts": counts, "peak_day_hw_s": round(peak, 1),
            "total_hw_s": round(hw), "usable_per_day_s": plan["usable_s"], "rate_assumed": not plan["rate_is_measured"]}


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(summary(int(sys.argv[1]) if len(sys.argv) > 1 else 400), indent=1))
