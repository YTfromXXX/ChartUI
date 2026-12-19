"""
synth_qpu_spin_03.py  ─  ibm_fez  ×  H13-H18  (IN half, back 9)
─────────────────────────────────────────────────────────────────
GHZ + Bell-state entanglement circuits mapped to IQ Par+ holes 13-18.
These produce maximal entanglement → FIKU Space-receipt/1 signature.
Spin observable: von Neumann entropy proxy via population balance.
Note: ibm_marrakesh not on open-instance; H13-H18 routed to ibm_fez.

Usage:
  IBM_QUANTUM_TOKEN=<secret> python synth_qpu_spin_03.py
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

HOLES_03 = [
    (13, "P2P",         4, "6バイトUDPパケットの遅延最小化"),
    (14, "Shader",      4, "GLSL幾何学範囲と周波数変調の結合"),
    (15, "Search-UX",   3, "ゼロクリック検索時代の構造化応答"),
    (16, "GameTheory",  5, "資源配分と生涯用式の頑健性モデル"),
    (17, "3D-Mesh",     3, "3Dガウシアン・スプラッティング補完"),
    (18, "Grand-Par",   5, "18ホール全領域の複合検証"),
]


def ghz_bell_circuit(hole: int, par: int):
    """
    GHZ + Bell-state entanglement circuit.
    H18 (Grand-Par) → full GHZ state across all qubits.
    Others → rotating Bell pairs to encode IQ Par+ score signature.
    Heron r2 native: CZ + SX + RZ.
    """
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    nq = min(par + 1, 5)
    qr = QuantumRegister(nq, 'q')
    cr = ClassicalRegister(nq, 'meas')
    qc = QuantumCircuit(qr, cr)

    # Phase encoding: hole number encodes into initial rotation
    for q in range(nq):
        theta = (hole * PHI + q * SQRT2) % (2 * math.pi)
        qc.rz(theta, q)
        qc.sx(q)   # SX = √X, native Heron r2 gate
        qc.rz(math.pi / 2, q)

    # GHZ entanglement: H on q0, then CZ chain
    qc.h(0)
    for q in range(nq - 1):
        qc.cz(q, q + 1)
        # De-entangle partials for Bell rotation signature
        psi = (hole * PHI + (q + 1) * SQRT2) % math.pi
        qc.rz(psi, q + 1)

    # H18 Grand-Par: add extra round for full GHZ refinement
    if hole == 18:
        for q in range(nq - 1, 0, -1):
            qc.cz(q - 1, q)
        qc.h(0)
        qc.rz(MENTE * math.pi / 4, 0)  # MENTE phase imprint

    # Final measurement
    qc.measure(qr, cr)
    return qc


def ghz_fidelity_proxy(counts: dict[str, int]) -> float:
    """
    GHZ fidelity proxy:
    F ≈ P(all-0) + P(all-1)  (populations of GHZ target states)
    Perfect GHZ → F = 1.0
    Mixed noise → F ≈ 1/2^n
    """
    total = sum(counts.values())
    if total == 0:
        return 0.0
    all_zero = "".join(["0"] * len(next(iter(counts)).replace(" ", "")))
    all_one  = "".join(["1"] * len(next(iter(counts)).replace(" ", "")))
    p_zero = counts.get(all_zero, 0) / total
    p_one  = counts.get(all_one,  0) / total
    return round(p_zero + p_one, 6)


def vn_entropy_proxy(counts: dict[str, int]) -> float:
    """
    von Neumann entropy proxy via Shannon entropy of marginal.
    Fully entangled = max entropy on subsystem.
    """
    total = sum(counts.values())
    if total == 0:
        return 0.0
    nq = len(next(iter(counts)).replace(" ", ""))
    # Marginal of qubit 0 (rightmost bit in Qiskit)
    p0 = sum(c / total for s, c in counts.items() if s.replace(" ", "")[-1] == '0')
    p1 = 1 - p0
    if p0 == 0 or p1 == 0:
        return 0.0
    return round(-(p0 * math.log2(p0) + p1 * math.log2(p1)), 6)


def run_hole(service, hole: int, par: int, description: str):
    from qiskit_ibm_runtime import SamplerV2 as Sampler
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

    t0 = time.time()
    backend = service.backend(BACKEND_NAME)
    qc = ghz_bell_circuit(hole, par)
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_qc = pm.run(qc)

    # open plan: Session not allowed; use mode=backend directly
    sampler = Sampler(mode=backend)
    job = sampler.run([isa_qc], shots=SHOTS)
    result = job.result()

    elapsed = round(time.time() - t0, 2)
    counts_raw = dict(result[0].data.meas.get_counts())

    return {
        "hole":          hole,
        "category":      description.split("の")[0] if "の" in description else description,
        "par":           par,
        "description":   description,
        "backend":       BACKEND_NAME,
        "job_id":        job.job_id(),
        "shots":         SHOTS,
        "counts_top5":   dict(sorted(counts_raw.items(), key=lambda x: -x[1])[:5]),
        "elapsed_sec":   elapsed,
        "ghz_fidelity":  ghz_fidelity_proxy(counts_raw),
        "vn_entropy":    vn_entropy_proxy(counts_raw),
        "timestamp_jst": datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


def main():
    token = os.environ.get("IBM_QUANTUM_TOKEN")

    from qiskit_ibm_runtime import QiskitRuntimeService
    from cpup_fiku_connector import CPUPBenchmark, FIKUConnector, compute_spin_correlation

    if token:
        service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    else:
        try:
            service = QiskitRuntimeService(channel="ibm_quantum_platform")
            print("  [AUTH] Using saved qiskit credentials")
        except Exception as e:
            print(f"[ERROR] No IBM_QUANTUM_TOKEN env var and no saved credentials: {e}")
            sys.exit(1)
    os.makedirs("qpu/results", exist_ok=True)

    day_tag = datetime.now(JST).strftime("%Y%m%d")
    results = []

    print(f"\n╔══ synth_qpu_spin_03  [{BACKEND_NAME}] ══╗")
    print(f"║ Holes H13-H18 (IN half back) | GHZ+Bell")
    print(f"║ H18 Grand-Par: full MENTE GHZ phase imprint")
    print(f"╚══════════════════════════════════════════╝\n")

    for hole, category, par, desc in HOLES_03:
        print(f"  ▶ H{str(hole).zfill(2)} {category:<12} PAR{par}  [{desc[:22]}]")
        raw = run_hole(service, hole, par, desc)

        spin_corr = compute_spin_correlation(raw["counts_top5"])
        raw["spin_corr_z0z1"] = spin_corr

        # CPUP benchmark
        qc = ghz_bell_circuit(hole, par)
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

        star = " ★" if hole == 18 else ""
        print(f"     GHZ_F={raw['ghz_fidelity']:.4f}  VN_S={raw['vn_entropy']:.4f}"
              f"  CPUP={bm['fidelity']:.4f}{star}")

    batch_path = f"qpu/results/spin_03_{day_tag}.json"
    with open(batch_path, "w", encoding="utf-8") as f:
        json.dump({"batch": "spin_03", "backend": BACKEND_NAME,
                   "holes": "H13-H18", "day": day_tag,
                   "mente": MENTE, "results": results}, f, indent=2, ensure_ascii=False)

    print(f"\n  ✓ Saved → {batch_path}")
    print(f"  Total holes: {len(results)} / 6")


if __name__ == "__main__":
    main()
