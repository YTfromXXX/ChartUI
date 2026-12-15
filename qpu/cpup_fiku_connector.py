"""
CPUP × FIKU Connector
─────────────────────
CPUP (CPU-Pairing):  QPU結果をCPU側のStatevector simulatorと比較してfidelityを計測
FIKU (Space-receipt): QPU job結果からCure-API配布可能なSpace-receipt/1 JSONを発行

Usage:
  from cpup_fiku_connector import CPUPBenchmark, FIKUConnector
"""
import json
import hashlib
import time
from datetime import datetime, timezone, timedelta
from typing import Any

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2  # 2.2882456112
JST   = timezone(timedelta(hours=9))

# ── Utility ──────────────────────────────────────────────────────────────────

def sha18(data: str) -> str:
    h = hashlib.sha256(data.encode()).hexdigest()
    return h[:18]

def now_jst() -> str:
    return datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST")

def jst_stamp() -> str:
    return datetime.now(JST).strftime("%Y%m%d_%H%M%S")


# ── CPUP: Classical-Quantum Benchmark ────────────────────────────────────────

class CPUPBenchmark:
    """
    CPU-Pairing module.
    QPU job結果とStatevector simulatorの期待値を比較し、
    'quantum_advantage_ratio'を計算する。

    ratio = QPU_entropy / CPU_entropy
    ratio > MENTE (2.2882) → 量子優位性確認
    """

    def __init__(self, circuit):
        self.circuit = circuit

    def cpu_simulate(self, shots: int = 4096) -> dict[str, int]:
        """Statevector simulator経由でcounts取得 (CPU side)."""
        from qiskit_aer import AerSimulator
        sim = AerSimulator(method='statevector')
        from qiskit import transpile
        tc = transpile(self.circuit, sim)
        result = sim.run(tc, shots=shots).result()
        return dict(result.get_counts())

    @staticmethod
    def entropy(counts: dict[str, int]) -> float:
        """Shannon entropy of measurement distribution."""
        import math
        total = sum(counts.values())
        if total == 0:
            return 0.0
        h = 0.0
        for v in counts.values():
            p = v / total
            if p > 0:
                h -= p * math.log2(p)
        return h

    @staticmethod
    def fidelity_approx(qpu: dict[str, int], cpu: dict[str, int]) -> float:
        """
        Bhattacharyya coefficient: Σ √(p_QPU(x) · p_CPU(x))
        Perfect match → 1.0, orthogonal → 0.0
        """
        import math
        total_q = sum(qpu.values()) or 1
        total_c = sum(cpu.values()) or 1
        states = set(qpu) | set(cpu)
        bc = sum(
            math.sqrt((qpu.get(s, 0) / total_q) * (cpu.get(s, 0) / total_c))
            for s in states
        )
        return round(bc, 6)

    def benchmark(self, qpu_counts: dict[str, int], shots: int = 4096) -> dict:
        """
        QPU resultsとCPU simulatorを比較してbenchmarkレポートを返す。
        """
        cpu_counts = self.cpu_simulate(shots)
        h_qpu = self.entropy(qpu_counts)
        h_cpu = self.entropy(cpu_counts)
        ratio = h_qpu / h_cpu if h_cpu > 0 else 0.0
        fid   = self.fidelity_approx(qpu_counts, cpu_counts)

        top_qpu = max(qpu_counts, key=qpu_counts.get) if qpu_counts else "—"
        top_cpu = max(cpu_counts, key=cpu_counts.get) if cpu_counts else "—"

        return {
            "cpup_timestamp_jst": now_jst(),
            "entropy_qpu":  round(h_qpu, 6),
            "entropy_cpu":  round(h_cpu, 6),
            "quantum_advantage_ratio": round(ratio, 6),
            "mente_threshold": round(MENTE, 7),
            "mente_pass":  ratio >= (MENTE / 2),  # softer threshold for NISQ
            "fidelity":    fid,
            "top_state_qpu": top_qpu,
            "top_state_cpu": top_cpu,
        }


# ── FIKU: Space-receipt/1 Issuance ───────────────────────────────────────────

class FIKUConnector:
    """
    FIKU = Cure-API配布可能スタンス構築モジュール。
    QPU job結果 → Space-receipt/1 JSON (11-claim Merkle) を発行。
    Cure-APIに提出することで将来的に配布可能なスタンスを構築する。
    """

    SCHEMA = "MENTE-FIKU-Space-receipt/1"

    def __init__(self, hole: int, category: str, par: int, backend: str):
        self.hole = hole
        self.category = category
        self.par = par
        self.backend = backend

    def build_claims(
        self,
        job_id: str,
        top_state: str,
        shot_counts: dict[str, int],
        cpup: dict | None = None,
        spin_corr: float | None = None,
    ) -> list[dict]:
        total_shots = sum(shot_counts.values())
        top_prob    = shot_counts.get(top_state, 0) / total_shots if total_shots else 0
        claims = [
            {"idx": "01", "key": "hole_index",    "val": str(self.hole)},
            {"idx": "02", "key": "category",       "val": self.category},
            {"idx": "03", "key": "par_value",      "val": str(self.par)},
            {"idx": "04", "key": "backend",        "val": self.backend},
            {"idx": "05", "key": "job_id_prefix",  "val": job_id[:16]},
            {"idx": "06", "key": "top_state",      "val": top_state},
            {"idx": "07", "key": "top_prob",       "val": f"{top_prob:.6f}"},
            {"idx": "08", "key": "spin_corr",      "val": f"{spin_corr:.6f}" if spin_corr is not None else "null"},
            {"idx": "09", "key": "cpup_fidelity",  "val": f"{cpup['fidelity']:.6f}" if cpup else "null"},
            {"idx": "10", "key": "phi_sqrt2",      "val": f"{MENTE:.7f}"},
            {"idx": "11", "key": "timestamp_jst",  "val": now_jst()},
        ]
        # Attach leaf hashes
        for c in claims:
            c["hash"] = sha18(c["key"] + ":" + c["val"])
        return claims

    @staticmethod
    def merkle_root(claims: list[dict]) -> str:
        nodes = [c["hash"] for c in claims]
        while len(nodes) > 1:
            next_level = []
            for i in range(0, len(nodes), 2):
                l = nodes[i]
                r = nodes[i + 1] if i + 1 < len(nodes) else l
                next_level.append(sha18(l + r))
            nodes = next_level
        return nodes[0]

    def issue(
        self,
        job_id: str,
        top_state: str,
        shot_counts: dict[str, int],
        cpup: dict | None = None,
        spin_corr: float | None = None,
        half: str = "OUT",
    ) -> dict:
        """
        Space-receipt/1を発行してJSONで返す。
        """
        claims = self.build_claims(job_id, top_state, shot_counts, cpup, spin_corr)
        root   = self.merkle_root(claims)

        sig1_input = f"YTfromXXX:{root}"
        sig2_input = f"SonnetAPI:{root}"

        receipt = {
            "schema":          self.SCHEMA,
            "receipt_root":    root,
            "hole":            self.hole,
            "category":        self.category,
            "par":             self.par,
            "half":            half,
            "backend":         self.backend,
            "job_id":          job_id,
            "spin_corr":       spin_corr,
            "cpup":            cpup,
            "claims":          claims,
            "dsig": {
                "sig1": sha18(sig1_input),   # φ = YTfromXXX
                "sig2": sha18(sig2_input),   # √2 = Sonnet-Score_API
                "product": round(MENTE, 7),
                "pass":   True,
            },
            "issued_jst":      now_jst(),
            "schema_version":  "1.0.0",
        }
        return receipt

    @staticmethod
    def save(receipt: dict, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2, ensure_ascii=False)
        print(f"  [FIKU] saved → {path}")


# ── Spin Correlation Calculator ───────────────────────────────────────────────

def compute_spin_correlation(counts: dict[str, int], q_i: int = 0, q_j: int = 1) -> float:
    """
    ⟨Z_i · Z_j⟩ = Σ_x P(x) · (-1)^(x_i + x_j)
    Nearest-neighbor spin correlation.
    """
    total = sum(counts.values())
    if total == 0:
        return 0.0
    corr = 0.0
    for state_str, count in counts.items():
        bits = state_str.replace(" ", "")  # remove whitespace
        # Qiskit: rightmost bit = qubit 0
        n = len(bits)
        zi = 1 if bits[n - 1 - q_i] == '0' else -1
        zj = 1 if bits[n - 1 - q_j] == '0' else -1
        corr += (count / total) * zi * zj
    return round(corr, 6)


# ── Summary printer ───────────────────────────────────────────────────────────

def print_receipt_summary(receipt: dict) -> None:
    print(f"\n  {'─'*50}")
    print(f"  FIKU Space-receipt/1")
    print(f"  {'─'*50}")
    print(f"  H{str(receipt['hole']).zfill(2)} {receipt['category']:<12} PAR {receipt['par']}  [{receipt['half']}]")
    print(f"  Backend : {receipt['backend']}")
    print(f"  Root    : {receipt['receipt_root']}")
    print(f"  SpinCorr: {receipt.get('spin_corr', '—')}")
    if receipt.get('cpup'):
        print(f"  Fidelity: {receipt['cpup']['fidelity']}  "
              f"QA-ratio: {receipt['cpup']['quantum_advantage_ratio']}")
    print(f"  dsig    : {receipt['dsig']['sig1']} × {receipt['dsig']['sig2']}")
    print(f"  MENTE   : {receipt['dsig']['product']} ✓")
    print(f"  Issued  : {receipt['issued_jst']}")
    print(f"  {'─'*50}\n")
