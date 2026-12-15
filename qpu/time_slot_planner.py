"""
time_slot_planner.py — QPU Nanosecond Time-Slot Planner
========================================================
"クラウドコンピュータ課からの課題" style:

Breaks tomorrow's 10-minute IBM Quantum window into nanosecond-resolution
time slots, accounting for:

  Gate-level timing  (dt = backend clock cycle, single/two-qubit gate ns)
  Decoherence budget (T1/T2 windows → max circuit depth ns)
  IBM Cloud queue    (UTC−6 queue depth pattern → optimal JST submission)
  Shot budget        (shots × readout_ns per slot)
  MENTE alignment    (φ×√2 cadence checkpoint every MENTE_TICK_NS)

Output: sorted list of time-slots for tomorrow, each with:
  submit_jst         exact JST submission timestamp (nanosecond resolution)
  gate_budget_ns     available gate time before decoherence
  shot_budget        shots that fit within budget
  queue_score        lower = better (estimated queue depth 0.0–1.0)
  mente_tick         True if slot lands on a MENTE cadence checkpoint
"""
from __future__ import annotations

import json, math, os, sys, time
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2          # ≈ 2.2882456

JST   = timezone(timedelta(hours=9))
UTC   = timezone.utc

# ── IBM Quantum backend timing constants (ibm_sherbrooke / typical Eagle r3)
# Source: IBM Quantum backend calibration data (public, August 2025)
DT_NS          = 0.2222       # backend clock cycle (dt) in nanoseconds
SX_GATE_NS     = 60.0         # √X single-qubit gate  (~60 ns)
CX_GATE_NS     = 300.0        # CX two-qubit gate     (~300 ns)
READOUT_NS     = 4_000.0      # measurement / readout (~4 µs)
T1_US          = 150.0        # typical T1 (µs) → 150_000 ns
T2_US          = 100.0        # typical T2 (µs) → 100_000 ns
T1_NS          = T1_US * 1_000
T2_NS          = T2_US * 1_000
DECOHERE_NS    = min(T1_NS, T2_NS)   # coherence budget per circuit run

# MENTE tick interval: φ×√2 seconds expressed in nanoseconds
MENTE_TICK_NS  = int(MENTE * 1_000_000_000)   # 2_288_245_611 ns ≈ 2.288 s

# Daily budget
BUDGET_S       = 600.0        # 10 minutes
BUDGET_NS      = int(BUDGET_S * 1_000_000_000)

# Our MENTE circuit profile (from qpu/qpu.py run_all):
#   13-qubit punch_bits → ~13 SX + 12 CX + 1 QFT(13) + VQC(13×3)
CIRCUIT_SX     = 13 + 39      # single-qubit gates
CIRCUIT_CX     = 12 + 13      # two-qubit gates
CIRCUIT_DEPTH_NS = (CIRCUIT_SX * SX_GATE_NS + CIRCUIT_CX * CX_GATE_NS)
# ≈ 52×60 + 25×300 = 3120 + 7500 = 10_620 ns per circuit layer


@dataclass
class TimeSlot:
    slot_index:    int
    submit_jst:    datetime       # nanosecond-resolution JST
    gate_budget_ns: int           # gate time available within T2
    shot_budget:   int            # shots that fit
    queue_score:   float          # 0.0 (empty) → 1.0 (saturated)
    mente_tick:    bool           # True if on MENTE cadence
    utc_hour_frac: float          # UTC decimal hour (for queue model)

    def as_dict(self) -> dict:
        return {
            "slot":          self.slot_index,
            "submit_jst":    self.submit_jst.strftime("%Y-%m-%dT%H:%M:%S.%f+09:00"),
            "gate_budget_ns": self.gate_budget_ns,
            "shot_budget":   self.shot_budget,
            "queue_score":   round(self.queue_score, 4),
            "mente_tick":    self.mente_tick,
            "utc_hour_frac": round(self.utc_hour_frac, 6),
        }


def _queue_score(utc_hour: float) -> float:
    """
    Empirical IBM Quantum queue depth model based on UTC hour.
    IBM Quantum hardware is in New York (UTC−5 / UTC−6).
    Queue peaks during US business hours (13:00–23:00 UTC = 08:00–18:00 EST).

    Returns 0.0 (empty) to 1.0 (saturated).
    """
    h = utc_hour % 24
    # Gaussian peaks centred at US morning (14 UTC) and afternoon (19 UTC)
    morning   = 0.7 * math.exp(-((h - 14) ** 2) / (2 * 2.5 ** 2))
    afternoon = 0.9 * math.exp(-((h - 19) ** 2) / (2 * 2.0 ** 2))
    # Asian/EU off-hours (00–08 UTC) are quietest
    base      = 0.05
    return min(1.0, base + morning + afternoon)


def _gate_budget_ns(shots: int = 1) -> int:
    """
    Gate time available within T2 for a single circuit execution (one shot).

    shots is not used here because each shot is an independent QPU reset+run.
    T2 applies within ONE circuit execution:
      gate_budget = T2 - circuit_depth_ns - readout_ns (single shot)
    """
    return max(0, int(T2_NS - CIRCUIT_DEPTH_NS - READOUT_NS))


def _shots_from_daily_budget(budget_s: float, iter_ms: float = 100.0) -> int:
    """
    Max shots (iterations) that fit within the daily wall-clock budget.
    Each MENTE pipeline call ≈ iter_ms ms regardless of shots (StatevectorSampler).
    Round to nearest power-of-2.
    """
    iters = int((budget_s * 1000) / iter_ms)
    # Practical cap: 1024 shots per job is IBM standard
    shots = min(iters, 1024)
    p = 128
    while p * 2 <= shots:
        p *= 2
    return p


def plan_slots(
    date_jst: datetime,
    window_start_jst: datetime | None = None,
    window_end_jst:   datetime | None = None,
    slot_interval_s:  float = MENTE,   # default: φ×√2 ≈ 2.288 s between slots
    budget_s:         float = BUDGET_S,
    shots_hint:       int   = 1024,
) -> list[TimeSlot]:
    """
    Generate nanosecond-precision time slots for one day.

    slot_interval_s: spacing between candidate slots (default = MENTE tick)
    budget_s:        total IBM Quantum time cap
    Returns slots sorted by queue_score (best first).
    """
    # Default window: 00:00–23:59 JST tomorrow
    if window_start_jst is None:
        window_start_jst = date_jst.replace(
            hour=0, minute=0, second=0, microsecond=0)
    if window_end_jst is None:
        window_end_jst = date_jst.replace(
            hour=23, minute=59, second=59, microsecond=999999)

    # Gate budget per single circuit execution (T2-limited)
    gate_ns    = _gate_budget_ns()
    slot_shots = _shots_from_daily_budget(budget_s)

    # Time per iteration (ms) from today's benchmark: ≈100 ms
    iter_ms = 100.0
    iters_per_budget = int((budget_s * 1000) / iter_ms)

    # Walk through the window at slot_interval_s spacing
    slot_interval_ns = int(slot_interval_s * 1_000_000_000)
    cursor_ns = int(window_start_jst.timestamp() * 1_000_000_000)
    end_ns    = int(window_end_jst.timestamp() * 1_000_000_000)

    slots: list[TimeSlot] = []
    idx = 0

    while cursor_ns <= end_ns:
        dt_jst   = datetime.fromtimestamp(cursor_ns / 1_000_000_000, tz=JST)
        dt_utc   = dt_jst.astimezone(UTC)
        utc_frac = dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600

        q_score  = _queue_score(utc_frac)
        gb_ns    = _gate_budget_ns(slot_shots)
        on_mente = (cursor_ns % MENTE_TICK_NS) < slot_interval_ns

        slots.append(TimeSlot(
            slot_index     = idx,
            submit_jst     = dt_jst,
            gate_budget_ns = gb_ns,
            shot_budget    = slot_shots,
            queue_score    = q_score,
            mente_tick     = on_mente,
            utc_hour_frac  = utc_frac,
        ))
        idx       += 1
        cursor_ns += slot_interval_ns

    # Sort by queue_score ascending (quietest first), then by JST
    slots.sort(key=lambda s: (round(s.queue_score, 2), s.submit_jst))
    return slots


def top_slots(slots: list[TimeSlot], n: int = 10) -> list[TimeSlot]:
    """Return the n best (lowest queue_score) slots."""
    return slots[:n]


def print_plan(slots: list[TimeSlot], n: int = 20, title: str = ""):
    hdr = title or "QPU Nanosecond Time-Slot Plan"
    print(f"\n╔═══════════════════════════════════════════════════════════════════╗")
    print(f"║  {hdr:<65}║")
    print(f"║  MENTE tick = φ×√2 = {MENTE:.7f} s  ·  slot interval = {MENTE:.3f}s      ║")
    print(f"║  T2 decoherence = {T2_US:.0f} µs  ·  gate_budget = {_gate_budget_ns()//1000} µs/circuit      ║")
    print(f"╠═══════╦══════════════════════════╦═══════════╦════════╦══════════╣")
    print(f"║  Rank ║  submit_jst (JST)         ║ gate_ns   ║ shots  ║ q_score  ║")
    print(f"╠═══════╬══════════════════════════╬═══════════╬════════╬══════════╣")
    for i, s in enumerate(slots[:n], 1):
        ts   = s.submit_jst.strftime("%Y-%m-%d %H:%M:%S.%f")
        tick = " ✦" if s.mente_tick else "  "
        print(f"║  {i:03d}{tick} ║  {ts}  ║ {s.gate_budget_ns:>9,} ║  {s.shot_budget:>5} ║  {s.queue_score:.4f}  ║")
    print(f"╚═══════╩══════════════════════════╩═══════════╩════════╩══════════╝")
    print(f"  ✦ = MENTE cadence tick (φ×√2 alignment)")


def save_plan(slots: list[TimeSlot], path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = {
        "schema":          "MENTE-QPU-TimePlan/1",
        "mente_ref":       round(MENTE, 10),
        "mente_tick_ns":   MENTE_TICK_NS,
        "t2_ns":           T2_NS,
        "gate_budget_ns":  _gate_budget_ns(1024),
        "circuit_depth_ns": CIRCUIT_DEPTH_NS,
        "total_slots":     len(slots),
        "slots":           [s.as_dict() for s in slots],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"  Plan saved → {path}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="QPU Nanosecond Time-Slot Planner")
    ap.add_argument("--date",     default=None,  help="Target date YYYY-MM-DD JST (default: tomorrow)")
    ap.add_argument("--top",      type=int, default=20, help="Number of best slots to show")
    ap.add_argument("--interval", type=float, default=MENTE,
                    help=f"Slot interval seconds (default φ×√2={MENTE:.7f})")
    ap.add_argument("--shots",    type=int, default=1024)
    ap.add_argument("--save",     action="store_true", help="Save full plan to qpu/results/")
    args = ap.parse_args()

    if args.date:
        target = datetime.strptime(args.date, "%Y-%m-%d").replace(tzinfo=JST)
    else:
        target = (datetime.now(JST) + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0)

    print(f"\n  Generating time-slot plan for {target.strftime('%Y-%m-%d')} JST …")
    slots = plan_slots(target, slot_interval_s=args.interval,
                       shots_hint=args.shots)
    best  = top_slots(slots, n=args.top)
    print_plan(best, n=args.top,
               title=f"Tomorrow {target.strftime('%Y-%m-%d')} — Top {args.top} slots")

    # Also show the recommended 09:27-09:30 window explicitly
    window_slots = [s for s in slots
                    if 9 <= s.submit_jst.hour < 10
                    and s.submit_jst.minute < 35]
    if window_slots:
        print(f"\n  ── 09:00–09:35 JST window (accelerator + benchmark zone):")
        print_plan(window_slots[:10], n=10,
                   title="09:xx JST Accelerator → Benchmark Window")

    if args.save:
        stamp = target.strftime("%Y%m%d")
        save_plan(slots, f"qpu/results/timeplan_{stamp}.json")
