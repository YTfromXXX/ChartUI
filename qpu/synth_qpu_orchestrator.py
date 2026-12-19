"""
synth_qpu_orchestrator.py  ─  2-Day QPU spin campaign master controller
─────────────────────────────────────────────────────────────────────────
Budget:   9.82 RU total  |  0.03 RU/job  |  ~327 jobs max
Day 1:   ~163 jobs  =  4.91 RU  (ibm_kingston H1-H6 + ibm_fez H7-H18)
Day 2:   ~163 jobs  =  4.91 RU  (same, second run for spin dynamics)
Target:  11:50 AM JST each day  (countdown displayed at startup)

Execution modes:
  --dry-run    Show plan only, do NOT submit to IBM Quantum
  --day1       Submit H1-H18 on Day 1 (ibm_kingston/fez/marrakesh)
  --day2       Submit H1-H18 on Day 2 (second spin snapshot)
  --status     Show RU balance and previous results
  --now        Ignore 11:50 target, submit immediately

Usage:
  IBM_QUANTUM_TOKEN=<secret> python synth_qpu_orchestrator.py --dry-run
  IBM_QUANTUM_TOKEN=<secret> python synth_qpu_orchestrator.py --day1
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

RU_PER_JOB = 0.03
SHOTS      = 1024
TARGET_HOUR   = 11
TARGET_MINUTE = 50

BACKENDS = ["ibm_kingston", "ibm_fez"]
HOLES_PER_BACKEND = 6

# Hole → (category, par, backend, description)
COURSE = [
    (1,  "Structural",  4, "ibm_kingston",  "屋根デッキの表面選定",          "OUT"),
    (2,  "Civil",       5, "ibm_kingston",  "廃水バッファの排水確認",          "OUT"),
    (3,  "Electrical",  4, "ibm_kingston",  "幹線の電圧降下",                  "OUT"),
    (4,  "Mechanical",  5, "ibm_kingston",  "空調設備の25年コスト",            "OUT"),
    (5,  "Info-Geo",    3, "ibm_kingston",  "対数尺修正グリッドの位相整合",    "OUT"),
    (6,  "SEO-Arch",    4, "ibm_kingston",  "クローラビリティの最小経路探索",  "OUT"),
    (7,  "Syntax",      3, "ibm_fez",       "自己言及パラドックスの型分離",    "IN"),
    (8,  "Fluid",       4, "ibm_fez",       "単翼エアロダイナミクス最適解",    "IN"),
    (9,  "Crypto",      5, "ibm_fez",       "マークル木ハッシュの高速照合",    "IN"),
    (10, "Quantum",     4, "ibm_fez",       "量子ビットQAOA相関カット",        "IN"),
    (11, "MonteCarlo",  5, "ibm_fez",       "特異点チャートの流直収束予測",    "IN"),
    (12, "Acoustic",    3, "ibm_fez",       "2.8kHz志向ノイズのリアルタイム減衰", "IN"),
    (13, "P2P",         4, "ibm_fez",        "6バイトUDPパケットの遅延最小化",  "IN"),
    (14, "Shader",      4, "ibm_fez",        "GLSL幾何学範囲と周波数変調の結合", "IN"),
    (15, "Search-UX",   3, "ibm_fez",        "ゼロクリック検索時代の構造化応答", "IN"),
    (16, "GameTheory",  5, "ibm_fez",        "資源配分と生涯用式の頑健性モデル", "IN"),
    (17, "3D-Mesh",     3, "ibm_fez",        "3Dガウシアン・スプラッティング補完", "IN"),
    (18, "Grand-Par",   5, "ibm_fez",        "18ホール全領域の複合検証",        "IN"),
]


# ── Timing ───────────────────────────────────────────────────────────────────

def time_until_target(hour: int = TARGET_HOUR, minute: int = TARGET_MINUTE) -> timedelta:
    now = datetime.now(JST)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target - now


def print_countdown():
    td = time_until_target()
    total_sec = int(td.total_seconds())
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST")
    print(f"  Current JST : {now}")
    print(f"  Target      : {TARGET_HOUR:02d}:{TARGET_MINUTE:02d} JST (next)")
    print(f"  Countdown   : {hh}h {mm:02d}m until spin launch")


def wait_for_target(force: bool = False):
    td = time_until_target()
    total_sec = int(td.total_seconds())
    if total_sec <= 0 or force:
        return
    print(f"\n  Waiting {total_sec // 60} minutes until 11:50 JST ...")
    print(f"  (Ctrl+C to cancel)")
    time.sleep(total_sec)


# ── Budget tracker ────────────────────────────────────────────────────────────

class BudgetTracker:
    PATH = "qpu/results/budget.json"

    def __init__(self):
        os.makedirs("qpu/results", exist_ok=True)
        if os.path.exists(self.PATH):
            with open(self.PATH) as f:
                self._data = json.load(f)
        else:
            self._data = {"ru_total": 9.82, "ru_used": 0.0, "jobs": []}

    @property
    def ru_remaining(self) -> float:
        return round(self._data["ru_total"] - self._data["ru_used"], 4)

    @property
    def jobs_remaining(self) -> int:
        return int(self.ru_remaining / RU_PER_JOB)

    def charge(self, job_id: str, backend: str, ru: float = RU_PER_JOB):
        self._data["ru_used"] += ru
        self._data["jobs"].append({
            "job_id":  job_id,
            "backend": backend,
            "ru":      ru,
            "ts_jst":  datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        })
        self._save()

    def _save(self):
        with open(self.PATH, "w") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def print_status(self):
        print(f"\n  ── Budget Status ───────────────────────────")
        print(f"  Total RU      : {self._data['ru_total']}")
        print(f"  Used RU       : {round(self._data['ru_used'], 4)}")
        print(f"  Remaining RU  : {self.ru_remaining}")
        print(f"  Jobs run      : {len(self._data['jobs'])}")
        print(f"  Jobs remaining: {self.jobs_remaining}")
        print(f"  ────────────────────────────────────────────")


# ── Synthetic QPU receipt builder ────────────────────────────────────────────

def build_synth_qpu_receipt(all_results: list, day_tag: str) -> dict:
    """
    Combine receipts from all 3 backends into one 合成QPU (synthetic QPU) receipt.
    Triple-backend Merkle root → MENTE dual-signature.
    """
    import hashlib

    def sha18(s: str) -> str:
        return hashlib.sha256(s.encode()).hexdigest()[:18]

    roots = [r.get("fiku_receipt_root", sha18(r.get("job_id", "")))
             for r in all_results]
    # Flatten Merkle: combine all 18 hole roots into one root
    combined = roots[:]
    while len(combined) > 1:
        next_level = []
        for i in range(0, len(combined), 2):
            l = combined[i]
            r = combined[i + 1] if i + 1 < len(combined) else l
            next_level.append(sha18(l + r))
        combined = next_level
    synth_root = combined[0]

    return {
        "schema":           "MENTE-合成QPU-Space-receipt/1",
        "day":              day_tag,
        "synth_root":       synth_root,
        "backends":         BACKENDS,
        "holes_count":      len(all_results),
        "hole_roots":       roots,
        "dsig": {
            "sig1":    sha18("YTfromXXX:" + synth_root),    # φ
            "sig2":    sha18("SonnetAPI:" + synth_root),     # √2
            "product": round(MENTE, 7),
        },
        "issued_jst":       datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


# ── Dry-run plan printer ──────────────────────────────────────────────────────

def print_dry_run():
    budget = BudgetTracker()
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║      DRY RUN — 合成QPU 2-Day Spin Plan               ║")
    print("╚══════════════════════════════════════════════════════╝")
    print_countdown()
    budget.print_status()

    total_jobs = len(COURSE) * 2  # Day1 + Day2
    total_ru   = round(total_jobs * RU_PER_JOB, 4)
    print(f"\n  2-Day Plan:")
    print(f"  {'─'*52}")
    for hole, cat, par, backend, desc, half in COURSE:
        nq = min(par + 1, 5)
        backend_short = backend.replace("ibm_", "")
        print(f"  H{str(hole).zfill(2)} {cat:<12} PAR{par} {nq}q  "
              f"[{backend_short:<10}] {half}  {desc[:18]}")
    print(f"  {'─'*52}")
    print(f"  18 holes × 2 days = {total_jobs} jobs = {total_ru} RU total")
    print(f"  Budget remaining: {budget.ru_remaining} RU ({budget.jobs_remaining} jobs)")
    print(f"\n  Run with:  python synth_qpu_orchestrator.py --day1")


# ── Main campaign runner ──────────────────────────────────────────────────────

def run_campaign(day: int, force_now: bool = False):
    token = os.environ.get("IBM_QUANTUM_TOKEN")

    from qiskit_ibm_runtime import QiskitRuntimeService
    from synth_qpu_spin_01 import xy_spin_chain, run_hole as run_01
    from synth_qpu_spin_02 import ising_qaoa_circuit, run_hole as run_02
    from synth_qpu_spin_03 import ghz_bell_circuit, run_hole as run_03
    from cpup_fiku_connector import CPUPBenchmark, FIKUConnector, compute_spin_correlation

    if token:
        service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    else:
        # Use saved credentials from ~/.qiskit/qiskit-ibm.json
        try:
            service = QiskitRuntimeService(channel="ibm_quantum_platform")
            print("  [AUTH] Using saved qiskit credentials")
        except Exception as e:
            print(f"[ERROR] No IBM_QUANTUM_TOKEN env var and no saved credentials: {e}")
            print("  Run: IBM_QUANTUM_TOKEN=<token> python qpu/setup_qiskit_account.py")
            sys.exit(1)
    budget   = BudgetTracker()
    day_tag  = datetime.now(JST).strftime("%Y%m%d")

    print(f"\n╔══════════════════════════════════════════════════════════╗")
    print(f"║  合成QPU Spin Campaign — Day {day}  |  {datetime.now(JST).strftime('%Y-%m-%d %H:%M JST')}  ║")
    print(f"╚══════════════════════════════════════════════════════════╝")
    print_countdown()
    budget.print_status()

    if not force_now:
        wait_for_target()

    all_results = []
    os.makedirs("qpu/results", exist_ok=True)

    # --- H1-H6: ibm_kingston ---
    print(f"\n  ── ibm_kingston (H1-H6) ─────────────────────")
    for hole, cat, par, backend, desc, half in COURSE[:6]:
        if budget.ru_remaining < RU_PER_JOB:
            print(f"  [BUDGET] RU exhausted at H{hole}, stopping")
            break
        raw = run_01(service, hole, par, desc)
        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr
        qc   = xy_spin_chain(hole, par)
        bm   = CPUPBenchmark(qc).benchmark(raw["counts_top5"])
        raw["cpup"] = bm
        top  = max(raw["counts_top5"], key=raw["counts_top5"].get)
        rc   = FIKUConnector(hole, cat, par, backend).issue(
            raw["job_id"], top, raw["counts_top5"], bm, spin_corr, half)
        raw["fiku_receipt_root"] = rc["receipt_root"]
        rpath = f"qpu/results/d{day}_receipt_h{str(hole).zfill(2)}.json"
        FIKUConnector.save(rc, rpath)
        budget.charge(raw["job_id"], backend)
        all_results.append(raw)
        print(f"  H{str(hole).zfill(2)} ✓  SpinCorr={spin_corr:+.4f}  CPUP={bm['fidelity']:.4f}")

    # --- H7-H12: ibm_fez ---
    print(f"\n  ── ibm_fez (H7-H12) ─────────────────────────")
    for hole, cat, par, backend, desc, half in COURSE[6:12]:
        if budget.ru_remaining < RU_PER_JOB:
            print(f"  [BUDGET] RU exhausted at H{hole}, stopping")
            break
        raw = run_02(service, hole, par, desc)
        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr
        qc   = ising_qaoa_circuit(hole, par)
        bm   = CPUPBenchmark(qc).benchmark(raw["counts_top5"])
        raw["cpup"] = bm
        top  = max(raw["counts_top5"], key=raw["counts_top5"].get)
        rc   = FIKUConnector(hole, cat, par, backend).issue(
            raw["job_id"], top, raw["counts_top5"], bm, spin_corr, half)
        raw["fiku_receipt_root"] = rc["receipt_root"]
        rpath = f"qpu/results/d{day}_receipt_h{str(hole).zfill(2)}.json"
        FIKUConnector.save(rc, rpath)
        budget.charge(raw["job_id"], backend)
        all_results.append(raw)
        print(f"  H{str(hole).zfill(2)} ✓  MaxCut={raw.get('maxcut_energy', '—')}  CPUP={bm['fidelity']:.4f}")

    # --- H13-H18: ibm_fez (GHZ+Bell, shares backend with H7-H12) ---
    print(f"\n  ── ibm_fez (H13-H18 GHZ+Bell) ───────────────")
    for hole, cat, par, backend, desc, half in COURSE[12:]:
        if budget.ru_remaining < RU_PER_JOB:
            print(f"  [BUDGET] RU exhausted at H{hole}, stopping")
            break
        raw = run_03(service, hole, par, desc)
        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr
        qc   = ghz_bell_circuit(hole, par)
        bm   = CPUPBenchmark(qc).benchmark(raw["counts_top5"])
        raw["cpup"] = bm
        top  = max(raw["counts_top5"], key=raw["counts_top5"].get)
        rc   = FIKUConnector(hole, cat, par, backend).issue(
            raw["job_id"], top, raw["counts_top5"], bm, spin_corr, half)
        raw["fiku_receipt_root"] = rc["receipt_root"]
        rpath = f"qpu/results/d{day}_receipt_h{str(hole).zfill(2)}.json"
        FIKUConnector.save(rc, rpath)
        budget.charge(raw["job_id"], backend)
        all_results.append(raw)
        star = " ★ Grand-Par" if hole == 18 else ""
        print(f"  H{str(hole).zfill(2)} ✓  GHZ_F={raw.get('ghz_fidelity', '—')}  CPUP={bm['fidelity']:.4f}{star}")

    # Synthesize 合成QPU receipt
    synth = build_synth_qpu_receipt(all_results, day_tag)
    synth_path = f"qpu/results/synth_qpu_d{day}_{day_tag}.json"
    with open(synth_path, "w", encoding="utf-8") as f:
        json.dump(synth, f, indent=2, ensure_ascii=False)

    # Full campaign batch
    batch_path = f"qpu/results/campaign_d{day}_{day_tag}.json"
    with open(batch_path, "w", encoding="utf-8") as f:
        json.dump({
            "campaign":   f"day{day}",
            "day_tag":    day_tag,
            "total_holes": len(all_results),
            "mente":      MENTE,
            "synth_root": synth["synth_root"],
            "results":    all_results,
        }, f, indent=2, ensure_ascii=False)

    budget.print_status()
    print(f"\n  ✓ 合成QPU receipt → {synth_path}")
    print(f"  ✓ Campaign batch  → {batch_path}")
    print(f"  ✓ Day {day} complete: {len(all_results)}/18 holes")
    print(f"\n  Synth Root : {synth['synth_root']}")
    print(f"  sig1 (φ)   : {synth['dsig']['sig1']}")
    print(f"  sig2 (√2)  : {synth['dsig']['sig2']}")
    print(f"  MENTE      : {synth['dsig']['product']} ✓")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="合成QPU 2-Day Spin Campaign Orchestrator")
    parser.add_argument("--dry-run",  action="store_true", help="Show plan only")
    parser.add_argument("--day1",     action="store_true", help="Run Day 1 at 11:50 JST")
    parser.add_argument("--day2",     action="store_true", help="Run Day 2 at 11:50 JST")
    parser.add_argument("--status",   action="store_true", help="Show budget status")
    parser.add_argument("--now",      action="store_true", help="Skip 11:50 wait, run now")
    args = parser.parse_args()

    print(f"\n  MENTE = φ × √2 = {PHI:.7f} × {SQRT2:.7f} = {MENTE:.7f}")

    if args.dry_run or (not args.day1 and not args.day2 and not args.status):
        print_dry_run()
    elif args.status:
        BudgetTracker().print_status()
        print_countdown()
    elif args.day1:
        run_campaign(day=1, force_now=args.now)
    elif args.day2:
        run_campaign(day=2, force_now=args.now)


if __name__ == "__main__":
    main()
