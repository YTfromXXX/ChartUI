"""10-minute benchmark harness for the Venetian Solitaire Code. Stdlib only.

    python3 meshmeta/game/bench.py --seconds 600          # the real run
    python3 meshmeta/game/bench.py --seconds 10 --bot random

Per-deal results are deterministic in (seed, bot); wall time is the measurement. `digest` covers only the
deterministic part, so two machines can compare correctness, then compare speed (deals/s).
`eta` = stddev/mean of per-deal wall time: a crude noise coefficient (the reference asks for a calibration).
"""
from __future__ import annotations
import argparse, hashlib, json, statistics, sys, time
import ledger, venetian

def run(seconds: float, seed: int = 1, bot: str = "greedy", max_deals: int | None = None, polarity: bool = False, key: bytes = b"bench-key") -> dict:
    led, times, results, t0, n = ledger.Ledger(key), [], [], time.perf_counter(), 0
    while time.perf_counter() - t0 < seconds and (max_deals is None or n < max_deals):
        s = time.perf_counter(); r = venetian.play(seed + n, bot, polarity=polarity); dt = time.perf_counter() - s
        times.append(dt); results.append(r); led.append(r); n += 1
    el = time.perf_counter() - t0
    mean = statistics.fmean(times) if times else 0.0
    digest = hashlib.sha256(json.dumps(results, sort_keys=True).encode()).hexdigest()
    return {"bot": bot, "polarity": polarity, "seed": seed, "seconds": round(el, 3), "deals": n, "wins": sum(r["won"] for r in results),
            "win_rate": round(sum(r["won"] for r in results) / n, 4) if n else 0.0,
            "avg_story": round(statistics.fmean(r["story"] for r in results), 2) if n else 0.0,
            "avg_devils_freed": round(statistics.fmean(r["devils_freed"] for r in results), 3) if n else 0.0,
            "moves_per_sec": round(sum(r["moves"] for r in results) / el, 1) if el else 0.0,
            "deals_per_sec": round(n / el, 2) if el else 0.0,
            "eta": round(statistics.pstdev(times) / mean, 4) if mean else 0.0,
            "digest": digest, "ledger_ok": led.verify()}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--bot", choices=("greedy", "random"), default="greedy")
    ap.add_argument("--deals", type=int, default=None, help="stop early after N deals")
    ap.add_argument("--polarity", action="store_true", help="enable the angel/devil inversion rule layer")
    a = ap.parse_args()
    print(json.dumps(run(a.seconds, a.seed, a.bot, a.deals, a.polarity), indent=2, ensure_ascii=False))
