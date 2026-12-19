"""
synth_qpu_spin_01.py  ─  ibm_kingston  ×  H1-H6  (OUT half)
─────────────────────────────────────────────────────────────
XY Spin-chain circuits mapped to IQ Par+ holes 1-6.
Spin model: H = Σ_i (XX + YY) / 2  →  native CZ + SX + RZ decomposition
Each hole = one "spin snapshot":  measure ⟨Z_i Z_{i+1}⟩, store with timestamp.

Usage:
  IBM_QUANTUM_TOKEN=<secret> python synth_qpu_spin_01.py
"""
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))
BACKEND_NAME = "ibm_kingston"
SHOTS = 1024
OUTPUT_PATH = "qpu/results/spin_01_kingston.json"

HOLES_01 = [
    (1,  "Structural",  4, "屋根デッキの表面選定"),
    (2,  "Civil",       5, "廃水バッファの排水確認"),
    (3,  "Electrical",  4, "幹線の電圧降下"),
    (4,  "Mechanical",  5, "空調設備の25年コスト"),
    (5,  "Info-Geo",    3, "対数尺修正グリッドの位相整合"),
    (6,  "SEO-Arch",    4, "クローラビリティの最小経路探索"),
]


def xy_spin_chain(hole: int, par: int, n_qubits: int | None = None):
    """
    XY model spin chain circuit.
    Heisenberg XY: H = Σ(XX+YY)/2  decomposed into Heron r2 native gates.
    CZ + SX + RZ (no SWAP needed on heavy-hex topology).
    """
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    nq = min(par + 1, 5) if n_qubits is None else n_qubits
    qr = QuantumRegister(nq, 'q')
    cr = ClassicalRegister(nq, 'meas')
    qc = QuantumCircuit(qr, cr)

    # Initial state: Néel antiferromagnet alternating X-basis spins
    for q in range(nq):
        theta = (hole * PHI + q * SQRT2) % (2 * 3.14159265)
        qc.h(q)
        qc.rz(theta, q)

    # Trotter steps = par (each step = one XY interaction layer)
    dt = 3.14159265 / par
    for step in range(par):
        # XY coupling layer: XX+YY/2 decomposed via CZ
        for q in range(nq - 1):
            # XX coupling: H·CZ·H
            qc.h(q)
            qc.h(q + 1)
            qc.cz(q, q + 1)
            qc.h(q)
            qc.h(q + 1)
            # YY coupling: S†·H·CZ·H·S
            qc.rz(-3.14159265 / 2, q)
            qc.h(q)
            qc.rz(-3.14159265 / 2, q + 1)
            qc.h(q + 1)
            qc.cz(q, q + 1)
            qc.h(q)
            qc.rz(3.14159265 / 2, q)
            qc.h(q + 1)
            qc.rz(3.14159265 / 2, q + 1)

        # Single-qubit RZ evolution (magnetic field term)
        for q in range(nq):
            phi_angle = (step * PHI + q + hole * dt) % (2 * 3.14159265)
            qc.rz(phi_angle, q)

    qc.measure(qr, cr)
    return qc


def run_hole(service, hole: int, par: int, description: str):
    """Submit one hole to ibm_kingston and return raw result dict."""
    from qiskit_ibm_runtime import SamplerV2 as Sampler
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

    t0 = time.time()
    backend = service.backend(BACKEND_NAME)
    qc = xy_spin_chain(hole, par)
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_qc = pm.run(qc)

    # open plan: Session not allowed; use mode=backend directly
    sampler = Sampler(mode=backend)
    job = sampler.run([isa_qc], shots=SHOTS)
    result = job.result()

    elapsed = round(time.time() - t0, 2)
    counts_raw = dict(result[0].data.meas.get_counts())

    return {
        "hole":        hole,
        "category":    "Structural" if hole == 1 else description.split("の")[0],
        "par":         par,
        "description": description,
        "backend":     BACKEND_NAME,
        "job_id":      job.job_id(),
        "shots":       SHOTS,
        "counts_top5": dict(sorted(counts_raw.items(), key=lambda x: -x[1])[:5]),
        "elapsed_sec": elapsed,
        "timestamp_jst": datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


def main():
    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if not token:
        print("[ERROR] IBM_QUANTUM_TOKEN not set")
        sys.exit(1)

    from qiskit_ibm_runtime import QiskitRuntimeService
    from cpup_fiku_connector import CPUPBenchmark, FIKUConnector, compute_spin_correlation

    service = QiskitRuntimeService(channel="ibm_quantum", token=token)
    os.makedirs("qpu/results", exist_ok=True)

    day_tag = datetime.now(JST).strftime("%Y%m%d")
    results = []

    print(f"\n╔══ synth_qpu_spin_01  [{BACKEND_NAME}] ══╗")
    print(f"║ Holes H1-H6 (OUT half) | XY spin chain")
    print(f"║ MENTE = φ×√2 = {MENTE:.7f}")
    print(f"╚══════════════════════════════════════╝\n")

    for hole, category, par, desc in HOLES_01:
        print(f"  ▶ H{str(hole).zfill(2)} {category:<12} PAR{par}  [{desc[:20]}]")
        raw = run_hole(service, hole, par, desc)

        # Compute spin correlation ⟨Z_0 Z_1⟩
        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr

        # CPUP benchmark
        qc = xy_spin_chain(hole, par)
        cpup = CPUPBenchmark(qc)
        bm   = cpup.benchmark(raw["counts_top5"])
        raw["cpup"] = bm

        # FIKU Space-receipt/1
        top_state = max(raw["counts_top5"], key=raw["counts_top5"].get)
        fiku = FIKUConnector(hole, category, par, BACKEND_NAME)
        receipt = fiku.issue(
            job_id=raw["job_id"],
            top_state=top_state,
            shot_counts=raw["counts_top5"],
            cpup=bm,
            spin_corr=spin_corr,
            half="OUT",
        )
        raw["fiku_receipt_root"] = receipt["receipt_root"]
        raw["fiku_receipt_path"] = f"qpu/results/receipt_h{str(hole).zfill(2)}.json"
        fiku.save(receipt, raw["fiku_receipt_path"])

        results.append(raw)
        print(f"     SpinCorr={spin_corr:+.4f}  CPUP={bm['fidelity']:.4f}"
              f"  QA={bm['quantum_advantage_ratio']:.4f}")

    # Save batch JSON
    batch_path = f"qpu/results/spin_01_{day_tag}.json"
    with open(batch_path, "w", encoding="utf-8") as f:
        json.dump({"batch": "spin_01", "backend": BACKEND_NAME,
                   "holes": "H1-H6", "day": day_tag,
                   "mente": MENTE, "results": results}, f, indent=2, ensure_ascii=False)

    print(f"\n  ✓ Saved → {batch_path}")
    print(f"  Total holes: {len(results)} / 6")


if __name__ == "__main__":
    main()
