"""
ibm_motorcycle_kit.py — IBM_Motorcycle_Kit
Lightweight portable QPU interface: mobile / IoT / edge device runner.
3-4 qubit circuits only.  CPU simulation fallback when hardware unavailable.
Outputs the same CRN Space-receipt/1 format as the full QPU runner.

Usage:
  python qpu/ibm_motorcycle_kit.py --sim --hole 1
  IBM_QUANTUM_TOKEN=<tok> python qpu/ibm_motorcycle_kit.py --qpu --hole 7
  python qpu/ibm_motorcycle_kit.py --all-holes --sim
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))
SHOTS = 512     # mobile: half the full-runner shots

RESULTS_DIR = Path("qpu/results/mck")  # motorcycle kit results dir


# ── Lightweight circuit library (3-4 qubits) ─────────────────────────────────

def bell_pair(label: str = "bell"):
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    qr = QuantumRegister(2, 'q')
    cr = ClassicalRegister(2, 'meas')
    qc = QuantumCircuit(qr, cr, name=label)
    qc.h(qr[0])
    qc.cx(qr[0], qr[1])
    qc.measure(qr, cr)
    return qc


def ghz3(label: str = "ghz3"):
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    qr = QuantumRegister(3, 'q')
    cr = ClassicalRegister(3, 'meas')
    qc = QuantumCircuit(qr, cr, name=label)
    qc.h(qr[0])
    qc.cx(qr[0], qr[1])
    qc.cx(qr[1], qr[2])
    qc.measure(qr, cr)
    return qc


def xy_mini(par: int, label: str = "xy_mini"):
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    nq = min(par + 1, 4)
    qr = QuantumRegister(nq, 'q')
    cr = ClassicalRegister(nq, 'meas')
    qc = QuantumCircuit(qr, cr, name=label)
    for i in range(nq):
        qc.h(qr[i])
    for i in range(nq - 1):
        theta = PHI * 0.1 * (i + 1)
        qc.cx(qr[i], qr[i + 1])
        qc.rz(theta, qr[i + 1])
    qc.measure(qr, cr)
    return qc


HOLE_CIRCUIT_MAP = {
    range(1, 7):   ("xy_mini",  xy_mini),
    range(7, 13):  ("bell",     lambda par, _: bell_pair(f"bell_h{par}")),
    range(13, 19): ("ghz3",     lambda par, _: ghz3(f"ghz3_h{par}")),
}


def circuit_for_hole(hole: int, par: int):
    if hole <= 6:
        return xy_mini(par, f"xy_h{hole:02d}")
    elif hole <= 12:
        return bell_pair(f"bell_h{hole:02d}")
    else:
        return ghz3(f"ghz3_h{hole:02d}")


# ── CPU simulation runner ─────────────────────────────────────────────────────

def run_sim(qc) -> dict:
    try:
        from qiskit_aer import AerSimulator
        sim = AerSimulator()
        from qiskit.compiler import transpile
        compiled = transpile(qc, sim)
        job = sim.run(compiled, shots=SHOTS)
        counts = dict(job.result().get_counts())
    except ImportError:
        # Fallback: minimal statevector simulation
        counts = _statevector_counts(qc)
    return counts


def _statevector_counts(qc) -> dict:
    """Very small pure-Python simulation for 2-3 qubits (mobile fallback)."""
    import cmath
    nq = qc.num_qubits
    dim = 1 << nq
    state = [0.0] * dim
    state[0] = 1.0
    state = [complex(v) for v in state]

    H = [[1 / 2**0.5, 1 / 2**0.5], [1 / 2**0.5, -1 / 2**0.5]]

    def apply_h(sv, q):
        new = [complex(0)] * dim
        for i in range(dim):
            bit = (i >> q) & 1
            partner = i ^ (1 << q)
            if bit == 0:
                new[i]       += H[0][0] * sv[i] + H[0][1] * sv[partner]
                new[partner] += H[1][0] * sv[i] + H[1][1] * sv[partner]
        for i in range(0, dim, 2 * (1 << q)):
            pass
        return new

    for instr in qc.data:
        gate = instr.operation.name
        qargs = [qc.find_bit(q).index for q in instr.qubits]
        if gate == 'h':
            state = apply_h(state, qargs[0])
        elif gate in ('cx', 'cnot'):
            ctrl, tgt = qargs[0], qargs[1]
            new = state[:]
            for i in range(dim):
                if (i >> ctrl) & 1:
                    partner = i ^ (1 << tgt)
                    if i < partner:
                        new[i], new[partner] = state[partner], state[i]
            state = new

    probs = [abs(a)**2 for a in state]
    import random
    counts: dict[str, int] = {}
    for _ in range(SHOTS):
        r = random.random()
        cum = 0.0
        for idx, p in enumerate(probs):
            cum += p
            if r <= cum:
                key = format(idx, f'0{nq}b')
                counts[key] = counts.get(key, 0) + 1
                break
    return counts


# ── QPU runner (portable, no Session) ────────────────────────────────────────

def run_qpu(qc, backend_name: str = "ibm_fez") -> dict:
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
    from qiskit.compiler import transpile

    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if token:
        service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    else:
        service = QiskitRuntimeService(channel="ibm_quantum_platform")

    backend = service.backend(backend_name)
    isa_qc  = transpile(qc, backend, optimization_level=1)
    sampler = Sampler(mode=backend)
    job     = sampler.run([isa_qc], shots=SHOTS)
    result  = job.result()
    counts  = dict(result[0].data.meas.get_counts())
    return {"job_id": job.job_id(), "counts": counts}


# ── CRN receipt builder ───────────────────────────────────────────────────────

def build_crn_receipt(hole: int, par: int, counts: dict,
                      job_id: str, mode: str) -> dict:
    def kec(s: str) -> str:
        return hashlib.sha3_256(s.encode()).hexdigest()[:32]

    top5  = dict(sorted(counts.items(), key=lambda x: -x[1])[:5])
    total = sum(counts.values())
    top   = max(top5, key=top5.get)
    freq  = round(top5[top] / total, 6)

    claims = [
        f"hole:{hole:02d}",
        f"par:{par}",
        f"mode:{mode}",
        f"top_state:{top}",
        f"freq:{freq}",
        f"shots:{total}",
        f"mente:{MENTE:.7f}",
        f"device:motorcycle_kit",
        f"job_id:{job_id}",
        f"ts_jst:{datetime.now(JST).strftime('%Y%m%dT%H%M%S')}",
        f"phi:{PHI:.7f}",
    ]
    nodes = [kec(c) for c in claims]
    while len(nodes) > 1:
        nodes = [kec(nodes[i] + (nodes[i+1] if i+1 < len(nodes) else nodes[i]))
                 for i in range(0, len(nodes), 2)]

    return {
        "schema":          "CRN-Space-receipt/1-MCK",
        "device_type":     "motorcycle_kit",
        "hole":            hole,
        "par":             par,
        "mode":            mode,
        "top_state":       top,
        "top_freq":        freq,
        "counts_top5":     top5,
        "job_id":          job_id,
        "crn_root":        nodes[0],
        "claims":          claims,
        "issued_jst":      datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


# ── Main hole runner ──────────────────────────────────────────────────────────

def run_hole(hole: int, par: int, mode: str = "sim",
             backend: str = "ibm_fez") -> dict:
    qc = circuit_for_hole(hole, par)

    if mode == "sim":
        counts  = run_sim(qc)
        job_id  = f"sim_{hole:02d}_{datetime.now(JST).strftime('%H%M%S')}"
    else:
        result  = run_qpu(qc, backend)
        counts  = result["counts"]
        job_id  = result["job_id"]

    receipt = build_crn_receipt(hole, par, counts, job_id, mode)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"mck_h{hole:02d}_{_jst_day()}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2, ensure_ascii=False)

    return receipt


def _jst_day() -> str:
    return datetime.now(JST).strftime("%Y%m%d")


# ── COURSE (same as orchestrator) ─────────────────────────────────────────────

COURSE = [
    (1,  "Structural",  4), (2,  "Civil",       5), (3,  "Electrical",  4),
    (4,  "Mechanical",  5), (5,  "Info-Geo",    3), (6,  "SEO-Arch",    4),
    (7,  "Syntax",      3), (8,  "Fluid",       4), (9,  "Crypto",      5),
    (10, "Quantum",     4), (11, "MonteCarlo",  5), (12, "Acoustic",    3),
    (13, "P2P",         4), (14, "Shader",      4), (15, "Search-UX",   3),
    (16, "GameTheory",  5), (17, "3D-Mesh",     3), (18, "Grand-Par",   5),
]


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="IBM_Motorcycle_Kit — Portable QPU runner")
    parser.add_argument("--hole",      type=int, help="Single hole number (1-18)")
    parser.add_argument("--all-holes", action="store_true")
    parser.add_argument("--sim",       action="store_true", help="CPU simulation mode")
    parser.add_argument("--qpu",       action="store_true", help="Real QPU mode")
    parser.add_argument("--backend",   default="ibm_fez")
    args = parser.parse_args()

    mode = "qpu" if args.qpu else "sim"

    print(f"\n  IBM_Motorcycle_Kit  MENTE={MENTE:.7f}")
    print(f"  Mode: {mode.upper()}  Backend: {args.backend}")

    if args.hole:
        hole_data = next(((h, c, p) for h, c, p in COURSE if h == args.hole), None)
        if not hole_data:
            print(f"[ERROR] Unknown hole {args.hole}")
            sys.exit(1)
        h, cat, par = hole_data
        receipt = run_hole(h, par, mode, args.backend)
        print(json.dumps(receipt, indent=2, ensure_ascii=False))

    elif args.all_holes:
        results = []
        for h, cat, par in COURSE:
            receipt = run_hole(h, par, mode, args.backend)
            results.append(receipt)
            print(f"  H{h:02d} ✓  root={receipt['crn_root'][:12]}…")
        # Aggregate MCK manifest
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        manifest_path = RESULTS_DIR / f"mck_manifest_{_jst_day()}.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump({"mode": mode, "count": len(results), "holes": results},
                      f, indent=2, ensure_ascii=False)
        print(f"\n  ✓ MCK manifest → {manifest_path}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
