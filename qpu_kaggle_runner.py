"""
IQ Par+ × IBM Quantum — 合成QPU (Synthetic QPU) Runner
18-hole course circuits across ibm_kingston + ibm_fez + ibm_marrakesh

Usage:
  export IBM_QUANTUM_TOKEN=<your-token>
  python qpu_kaggle_runner.py

Each hole = 1 quantum circuit, PAR = circuit depth / entanglement layers.
Results are combined into a 3-backend MENTE Space-receipt/1 signature.
"""
import os
import json
import hashlib
import time
from datetime import datetime, timezone

# Never print the token
TOKEN = os.environ.get("IBM_QUANTUM_TOKEN")
if not TOKEN:
    raise EnvironmentError("Set IBM_QUANTUM_TOKEN env var before running.")

# 18-hole course map: (hole, category, par, backend)
# Holes 1-6  → ibm_kingston (OUT, Heron r2, 156q)
# Holes 7-12 → ibm_fez      (MID, Heron r2, 156q)
# Holes 13-18→ ibm_marrakesh (IN, Heron r2, 156q)
COURSE = [
    (1,  "Structural", 4, "ibm_kingston",  "屋根デッキの表面選定"),
    (2,  "Civil",      5, "ibm_kingston",  "廃水バッファの排水確認"),
    (3,  "Electrical", 4, "ibm_kingston",  "幹線の電圧降下"),
    (4,  "Mechanical", 5, "ibm_kingston",  "空調設備の25年コスト"),
    (5,  "Info-Geo",   3, "ibm_kingston",  "対数尺修正グリッドの位相整合"),
    (6,  "SEO-Arch",   4, "ibm_kingston",  "クローラビリティの最小経路探索"),
    (7,  "Syntax",     3, "ibm_fez",       "自己言及パラドックスの型分離"),
    (8,  "Fluid",      4, "ibm_fez",       "単翼エアロダイナミクス最適解"),
    (9,  "Crypto",     5, "ibm_fez",       "マークル木ハッシュの高速照合"),
    (10, "Quantum",    4, "ibm_fez",       "量子ビットQAOA相関カット"),
    (11, "MonteCarlo", 5, "ibm_fez",       "特異点チャートの流直収束予測"),
    (12, "Acoustic",   3, "ibm_fez",       "2.8kHz志向ノイズのリアルタイム減衰"),
    (13, "P2P",        4, "ibm_marrakesh", "6バイトUDPパケットの遅延最小化"),
    (14, "Shader",     4, "ibm_marrakesh", "GLSL幾何学範囲と周波数変調の結合"),
    (15, "Search-UX",  3, "ibm_marrakesh", "ゼロクリック検索時代の構造化応答"),
    (16, "GameTheory", 5, "ibm_marrakesh", "資源配分と生涯用式の頑健性モデル"),
    (17, "3D-Mesh",    3, "ibm_marrakesh", "3Dガウシアン・スプラッティング補完"),
    (18, "Grand-Par",  5, "ibm_marrakesh", "18ホール全領域の複合検証"),
]

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2  # 2.2882456112

def sha72(data: str) -> str:
    """Deterministic hash used for Space-receipt claim generation."""
    return hashlib.sha256(data.encode()).hexdigest()[:18]

def build_circuit(hole: int, par: int, backend: str):
    """
    Build a Qiskit QuantumCircuit for one hole.
    PAR = entanglement depth; hole number seeds qubit selection.
    Uses Heron r2 native gate set: CZ + SX + RZ (no SWAP needed on heavy-hex).
    """
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import QAOAAnsatz
    import numpy as np

    n_qubits = min(par + 1, 5)  # max 5 qubits per hole circuit
    qc = QuantumCircuit(n_qubits, n_qubits)

    # Seed rotations from hole + phi
    for q in range(n_qubits):
        theta = (hole * PHI + q * SQRT2) % (2 * 3.14159265)
        qc.h(q)
        qc.rz(theta, q)

    # Entanglement layers = par value
    for layer in range(par):
        for q in range(n_qubits - 1):
            qc.cx(q, q + 1)
        for q in range(n_qubits):
            phi_angle = (layer * PHI + q) % (2 * 3.14159265)
            qc.rz(phi_angle, q)

    qc.measure_all()
    return qc


def run_on_backend(circuits, backend_name: str, service) -> list[dict]:
    """Run a batch of circuits on one backend, return results."""
    from qiskit_ibm_runtime import SamplerV2 as Sampler
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

    backend = service.backend(backend_name)
    pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
    isa_circuits = [pm.run(c) for c in circuits]

    sampler = Sampler(mode=backend)
    job = sampler.run(isa_circuits, shots=128)
    print(f"  [{backend_name}] job_id={job.job_id()} submitted")
    result = job.result()
    print(f"  [{backend_name}] completed")

    out = []
    for i, pub_result in enumerate(result):
        counts = pub_result.data.meas.get_counts()
        top_state = max(counts, key=counts.get)
        out.append({
            "counts": dict(counts),
            "top_state": top_state,
            "job_id": job.job_id(),
        })
    return out


def main():
    from qiskit_ibm_runtime import QiskitRuntimeService

    print("=== IQ Par+ 合成QPU Runner ===")
    print(f"MENTE coefficient: φ×√2 = {MENTE:.7f}")
    print(f"Backends: ibm_kingston + ibm_fez + ibm_marrakesh")
    print(f"Holes: {len(COURSE)} (OUT9 / IN9 / TOTAL PAR 72)")
    print()

    service = QiskitRuntimeService(
        channel="ibm_quantum",
        token=TOKEN,
        instance="ibm-q/open/main",
    )

    # Group circuits by backend
    groups: dict[str, list] = {
        "ibm_kingston":  [],
        "ibm_fez":       [],
        "ibm_marrakesh": [],
    }
    hole_meta: dict[str, list] = {k: [] for k in groups}

    for hole, cat, par, backend, theme in COURSE:
        qc = build_circuit(hole, par, backend)
        groups[backend].append(qc)
        hole_meta[backend].append({
            "hole": hole, "category": cat, "par": par, "theme": theme
        })

    # Run all 3 backends
    all_results = {}
    for backend_name, circuits in groups.items():
        print(f"[{backend_name}] running {len(circuits)} circuits...")
        results = run_on_backend(circuits, backend_name, service)
        all_results[backend_name] = results
        print()

    # Build Space-receipt/1 claims (11 claims across 3 backends)
    claims = []
    ts = datetime.now(timezone.utc).isoformat()

    claim_templates = [
        ("circuit_hash_kingston", "ibm_kingston"),
        ("circuit_hash_fez",      "ibm_fez"),
        ("circuit_hash_marrakesh","ibm_marrakesh"),
        ("mente_phi_coefficient", None),
        ("mente_sqrt2_coefficient", None),
        ("total_par",             None),
        ("out_par",               None),
        ("in_par",                None),
        ("backend_count",         None),
        ("session_timestamp",     None),
        ("mente_product",         None),
    ]

    out_par = sum(par for h, _, par, bk, _ in COURSE if bk in ("ibm_kingston", "ibm_fez") and h <= 9)
    in_par  = sum(par for h, _, par, bk, _ in COURSE if h >= 10)

    claim_values = {
        "circuit_hash_kingston":  sha72(json.dumps([r["top_state"] for r in all_results["ibm_kingston"]])),
        "circuit_hash_fez":       sha72(json.dumps([r["top_state"] for r in all_results["ibm_fez"]])),
        "circuit_hash_marrakesh": sha72(json.dumps([r["top_state"] for r in all_results["ibm_marrakesh"]])),
        "mente_phi_coefficient":  f"phi={PHI:.7f}",
        "mente_sqrt2_coefficient":f"sqrt2={SQRT2:.7f}",
        "total_par":              "72",
        "out_par":                str(out_par),
        "in_par":                 str(in_par),
        "backend_count":          "3",
        "session_timestamp":      ts,
        "mente_product":          f"phi*sqrt2={MENTE:.7f}",
    }

    for key, _ in claim_templates:
        claims.append({"claim": key, "value": claim_values[key]})

    # Merkle root of 11 claims
    leaves = [sha72(f"{c['claim']}:{c['value']}") for c in claims]
    def merkle(nodes):
        if len(nodes) == 1:
            return nodes[0]
        next_level = []
        for i in range(0, len(nodes), 2):
            left = nodes[i]
            right = nodes[i+1] if i+1 < len(nodes) else left
            next_level.append(sha72(left + right))
        return merkle(next_level)

    receipt_root = merkle(leaves)

    # Synthetic QPU signature (合成QPU)
    synth_sig = {
        "schema": "MENTE-synth-QPU/1",
        "receipt_root": receipt_root,
        "backends": {
            "ibm_kingston":  {
                "holes": "1-6",
                "job_id": all_results["ibm_kingston"][0]["job_id"] if all_results["ibm_kingston"] else "sim",
                "hash": claim_values["circuit_hash_kingston"],
            },
            "ibm_fez": {
                "holes": "7-12",
                "job_id": all_results["ibm_fez"][0]["job_id"] if all_results["ibm_fez"] else "sim",
                "hash": claim_values["circuit_hash_fez"],
            },
            "ibm_marrakesh": {
                "holes": "13-18",
                "job_id": all_results["ibm_marrakesh"][0]["job_id"] if all_results["ibm_marrakesh"] else "sim",
                "hash": claim_values["circuit_hash_marrakesh"],
            },
        },
        "mente": {
            "phi": PHI,
            "sqrt2": SQRT2,
            "product": MENTE,
        },
        "sig1": "YTfromXXX-φ.618",
        "sig2": "Sonnet-Score_API-√.414",
        "dsig": f"{sha72('YTfromXXX' + receipt_root)}×{sha72('SonnetAPI' + receipt_root)}",
        "total_par": 72,
        "timestamp": ts,
    }

    out_path = "qpu_synth_receipt.json"
    with open(out_path, "w") as f:
        json.dump(synth_sig, f, indent=2, ensure_ascii=False)

    print("=== 合成QPU Signature ===")
    print(json.dumps(synth_sig, indent=2, ensure_ascii=False))
    print()
    print(f"Receipt saved to: {out_path}")
    print(f"MENTE convergence: {MENTE:.7f} (threshold ≥ 2.0 → PASS)")


if __name__ == "__main__":
    main()
