"""
synth_qpu_spin_02.py  ─  ibm_fez  ×  H7-H12  (IN half, front 9)
─────────────────────────────────────────────────────────────────
QAOA / Ising circuits mapped to IQ Par+ holes 7-12.
Spin model: Transverse-field Ising + QAOA max-cut circuit.
CPUP: Run same circuit on AerSimulator, compare fidelity.

Usage:
  IBM_QUANTUM_TOKEN=<secret> python synth_qpu_spin_02.py
"""
import json
import math
import os
import sys
import time
from datetime import datetime, timezone, timedelta

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))
BACKEND_NAME = "ibm_fez"
SHOTS = 1024

HOLES_02 = [
    (7,  "Syntax",      3, "自己言及パラドックスの型分離"),
    (8,  "Fluid",       4, "単翼エアロダイナミクス最適解"),
    (9,  "Crypto",      5, "マークル木ハッシュの高速照合"),
    (10, "Quantum",     4, "量子ビットQAOA相関カット"),
    (11, "MonteCarlo",  5, "特異点チャートの流直収束予測"),
    (12, "Acoustic",    3, "2.8kHz志向ノイズのリアルタイム減衰"),
]


def ising_qaoa_circuit(hole: int, par: int):
    """
    Transverse-field Ising QAOA circuit.
    Problem: Max-Cut on a linear chain of n_qubits nodes.
    p = 1 QAOA layer with gamma (problem) + beta (mixer) parameters.
    Heron r2 native: CZ + SX + RZ (no SWAP).
    """
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    nq = min(par + 1, 5)
    qr = QuantumRegister(nq, 'q')
    cr = ClassicalRegister(nq, 'meas')
    qc = QuantumCircuit(qr, cr)

    # Initial state: uniform superposition
    for q in range(nq):
        qc.h(q)

    # QAOA p=par layers
    for layer in range(par):
        gamma = (hole * PHI + layer * SQRT2) % math.pi
        beta  = (hole * SQRT2 + layer * PHI) % (math.pi / 2)

        # Problem unitary: exp(-i gamma Z_i Z_j / 2) for each edge
        for q in range(nq - 1):
            qc.cz(q, q + 1)
            qc.rz(2 * gamma, q + 1)
            qc.cz(q, q + 1)

        # Transverse Ising field term: exp(-i gamma h Z_i)
        h_field = (hole * PHI) % 1.0  # random field strength
        for q in range(nq):
            qc.rz(2 * gamma * h_field, q)

        # Mixer unitary: exp(-i beta X_i) = RZ(-pi/2) · SX · RZ(2beta) · SX · RZ(-pi/2)
        for q in range(nq):
            qc.rz(-math.pi / 2, q)
            qc.sx(q)
            qc.rz(2 * beta, q)
            qc.sx(q)
            qc.rz(-math.pi / 2, q)

    qc.measure(qr, cr)
    return qc


def maxcut_energy(bitstring: str, n_qubits: int) -> float:
    """
    Compute Max-Cut energy for a linear chain graph.
    E = number of cut edges (neighboring bits differ).
    """
    bits = bitstring.replace(" ", "")
    # Qiskit: rightmost bit = qubit 0
    n = len(bits)
    energy = 0.0
    for q in range(min(n_qubits - 1, n - 1)):
        z_i = 1 if bits[n - 1 - q] == '1' else -1
        z_j = 1 if bits[n - 2 - q] == '1' else -1
        energy += (1 - z_i * z_j) / 2
    return energy


def expected_cut_energy(counts: dict[str, int], n_qubits: int) -> float:
    """⟨MaxCut⟩ = Σ_x P(x) · E(x)"""
    total = sum(counts.values())
    if total == 0:
        return 0.0
    return sum(
        (c / total) * maxcut_energy(s, n_qubits)
        for s, c in counts.items()
    )


def run_hole(service, hole: int, par: int, description: str):
    """Submit one hole to ibm_fez and return raw result dict."""
    from qiskit_ibm_runtime import SamplerV2 as Sampler
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

    t0 = time.time()
    backend = service.backend(BACKEND_NAME)
    qc = ising_qaoa_circuit(hole, par)
    nq = min(par + 1, 5)
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_qc = pm.run(qc)

    # open plan: Session not allowed; use mode=backend directly
    sampler = Sampler(mode=backend)
    job = sampler.run([isa_qc], shots=SHOTS)
    result = job.result()

    elapsed = round(time.time() - t0, 2)
    counts_raw = dict(result[0].data.meas.get_counts())

    cut_energy = expected_cut_energy(counts_raw, nq)
    return {
        "hole":           hole,
        "category":       description.split("の")[0] if "の" in description else description,
        "par":            par,
        "description":    description,
        "backend":        BACKEND_NAME,
        "job_id":         job.job_id(),
        "shots":          SHOTS,
        "counts_top5":    dict(sorted(counts_raw.items(), key=lambda x: -x[1])[:5]),
        "elapsed_sec":    elapsed,
        "maxcut_energy":  round(cut_energy, 6),
        "timestamp_jst":  datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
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

    print(f"\n╔══ synth_qpu_spin_02  [{BACKEND_NAME}] ══╗")
    print(f"║ Holes H7-H12 (IN half front) | QAOA/Ising")
    print(f"║ CPUP Classical-Quantum comparison active")
    print(f"╚═══════════════════════════════════════════╝\n")

    for hole, category, par, desc in HOLES_02:
        print(f"  ▶ H{str(hole).zfill(2)} {category:<12} PAR{par}  [{desc[:22]}]")
        raw = run_hole(service, hole, par, desc)

        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr

        # CPUP: classical vs QPU comparison
        qc = ising_qaoa_circuit(hole, par)
        cpup = CPUPBenchmark(qc)
        bm   = cpup.benchmark(raw["counts_top5"])
        raw["cpup"] = bm

        top_state = max(raw["counts_top5"], key=raw["counts_top5"].get)
        fiku = FIKUConnector(hole, category, par, BACKEND_NAME)
        receipt = fiku.issue(
            job_id=raw["job_id"],
            top_state=top_state,
            shot_counts=raw["counts_top5"],
            cpup=bm,
            spin_corr=spin_corr,
            half="IN",
        )
        raw["fiku_receipt_root"] = receipt["receipt_root"]
        raw["fiku_receipt_path"] = f"qpu/results/receipt_h{str(hole).zfill(2)}.json"
        fiku.save(receipt, raw["fiku_receipt_path"])

        results.append(raw)

        mente_ok = "✓ MENTE" if bm["mente_pass"] else "△ below"
        print(f"     MaxCut={raw['maxcut_energy']:.4f}  CPUP={bm['fidelity']:.4f}"
              f"  QA-ratio={bm['quantum_advantage_ratio']:.4f}  {mente_ok}")

    batch_path = f"qpu/results/spin_02_{day_tag}.json"
    with open(batch_path, "w", encoding="utf-8") as f:
        json.dump({"batch": "spin_02", "backend": BACKEND_NAME,
                   "holes": "H7-H12", "day": day_tag,
                   "mente": MENTE, "results": results}, f, indent=2, ensure_ascii=False)

    print(f"\n  ✓ Saved → {batch_path}")
    print(f"  Total holes: {len(results)} / 6")


if __name__ == "__main__":
    main()
