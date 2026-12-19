"""Warm, staged acceleration plan for N composite units under a daily hardware-time cap. Planning only: it runs nothing, holds no credentials and calls no service.

Stages (each one must pass a gate before the next starts):
  W0  local simulation of every unit (no hardware time)
  W1  one canary job on one unit, small shots; its measured seconds per 1k shots replaces the assumed rate for everything after
  W2  a few units at moderate shots
  W3  every unit that passed W2 at higher shots
  W4  the synthesised set (all passing units together) at the highest shots
Gate: the stage's mean q (1 - delta, as in cure_oracle.accelerator) must reach the threshold, and the budget left must cover the next stage. A job error stops the plan.
The seconds-per-1k-shots figure is an ASSUMPTION until W1 measures it; the default is deliberately pessimistic.
"""
import json
from pathlib import Path

ASSUMED_SEC_PER_1K = 30.0          # assumption, replaced by the W1 measurement
RESERVE = 0.2                      # share of the daily cap kept unspent
GATES = {"W1": 0.25, "W2": 0.5, "W3": 0.5, "W4": 0.5}   # minimum mean q to continue (the accelerator's lowest slot thresholds)


def load_cap_seconds(config_path=None) -> int:
    p = Path(config_path or Path(__file__).resolve().parents[2] / "docs/qpu_campaign/campaign_config.json")
    c = json.loads(p.read_text(encoding="utf-8"))
    return int(c.get("daily_limit_minutes", 0)) * 60 + int(c.get("daily_limit_seconds", 0))


def plan(units: int = 18, cap_s: int = 600, sec_per_1k: float = ASSUMED_SEC_PER_1K, measured: bool = False) -> dict:
    if units < 1 or cap_s <= 0 or sec_per_1k <= 0:
        raise ValueError("units, cap and rate must be positive")
    usable = cap_s * (1 - RESERVE)
    cost = lambda jobs, shots: jobs * shots / 1000 * sec_per_1k
    stages = [{"stage": "W0", "what": "local simulation, all units", "jobs": units, "shots": 0, "est_s": 0.0},
              {"stage": "W1", "what": "canary: one unit", "jobs": 1, "shots": 256, "est_s": cost(1, 256)}]
    spent = stages[-1]["est_s"]
    dropped = False
    for name, jobs, shots, what in (("W2", min(3, units), 1024, "first units"), ("W3", units, 1024, "every unit that passed W2"), ("W4", 1, 4096, "synthesised set")):
        while shots >= 128 and spent + cost(jobs, shots) > usable:      # shrink shots until the stage fits the budget that is left
            shots //= 2
        c = cost(jobs, shots)
        dropped = dropped or spent + c > usable                          # a stage that does not fit also removes every later stage
        stages.append({"stage": name, "what": what, "jobs": jobs, "shots": 0 if dropped else shots,
                       "est_s": 0.0 if dropped else c, "gate_min_q": GATES[name]})
        spent += stages[-1]["est_s"]
    stages[1]["gate_min_q"] = GATES["W1"]
    return {"cap_s": cap_s, "usable_s": usable, "reserve": RESERVE, "sec_per_1k": sec_per_1k, "rate_is_measured": measured,
            "stages": stages, "total_est_s": round(spent, 1), "fits": spent <= usable}


def rescale(first: dict, measured_sec_per_1k: float) -> dict:
    """After W1: rebuild the rest of the plan from the measured rate."""
    return plan(first["stages"][0]["jobs"], first["cap_s"], measured_sec_per_1k, measured=True)


def gate(stage: dict, mean_q: float, spent_s: float, next_cost_s: float, cap_s: int) -> tuple[bool, str]:
    if mean_q < stage.get("gate_min_q", 0):
        return False, f"{stage['stage']}: mean q {mean_q:.2f} is below {stage['gate_min_q']}"
    if spent_s + next_cost_s > cap_s * (1 - RESERVE):
        return False, "next stage would use the reserved part of the daily cap"
    return True, "ok"
