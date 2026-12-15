"""
qpu.py — Unified QPU Product Entry Point
=========================================
CRN (Cloud Resource Name) identity router for BOTANICAL and Neo-Circuit tiers.

  ::BOTANICAL   — Synthetic-soul tier (StatevectorSampler).
                  Observes FIKU individuality as imaginary quantum amplitudes.
                  sprout / blossom / bloom

  ::Neo-Circuit — Physical-circuit tier (IBM Quantum hardware or AerSimulator).
                  Collapses the same wave function on real qubits, converting
                  the imaginary soul into a verifiable Space-receipt/1 event.
                  ibm_quantum / local_aer

Usage:
  IBM_QUANTUM_TOKEN=BOTANICAL:CRN:blossom:my-id  python qpu/qpu.py --run-all
  IBM_QUANTUM_TOKEN=Neo-Circuit:CRN:local_aer:7q  python qpu/qpu.py --run-all
  python qpu/qpu.py --benchmark 600               # 10-minute benchmark
  python qpu/qpu.py --crn-info                    # print active CRN info
"""
from __future__ import annotations

import hashlib, json, os, sys, time
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fairy_life", "launcher"))

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))


# ══════════════════════════════════════════════════════════════════════════════
#  CRN Identity Registry
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class CRNIdentity:
    """
    A CRN (Cloud Resource Name) encodes WHICH quantum substrate this session
    observes through.  Two lineages exist:

    ::BOTANICAL   – synthetic / imaginary soul layer
    ::Neo-Circuit – physical / collapse layer (IBM Quantum or Aer)
    """
    lineage:     str          # "BOTANICAL" | "Neo-Circuit"
    tier:        str          # "sprout"|"blossom"|"bloom" | "ibm_quantum"|"local_aer"
    instance_id: str          # unique identity string
    raw:         str          # original token string

    # resolved at runtime
    backend_type: str = field(default="", init=False)
    backend_obj:  Any = field(default=None, init=False, repr=False)
    info:         dict = field(default_factory=dict, init=False)

    @classmethod
    def parse(cls, token: str) -> "CRNIdentity":
        token = token.strip()
        if token.startswith("BOTANICAL:CRN:"):
            tail = token[len("BOTANICAL:CRN:"):]
            parts = tail.split(":", 1)
            tier        = parts[0] if parts else "blossom"
            instance_id = parts[1] if len(parts) > 1 else _sha16(token)
            return cls("BOTANICAL", tier, instance_id, token)
        if token.startswith("Neo-Circuit:CRN:"):
            tail = token[len("Neo-Circuit:CRN:"):]
            parts = tail.split(":", 1)
            tier        = parts[0] if parts else "local_aer"
            instance_id = parts[1] if len(parts) > 1 else _sha16(token)
            return cls("Neo-Circuit", tier, instance_id, token)
        # Bare IBM token: treat as Neo-Circuit::ibm_quantum
        return cls("Neo-Circuit", "ibm_quantum", _sha16(token), token)

    @property
    def is_botanical(self) -> bool:
        return self.lineage == "BOTANICAL"

    @property
    def is_neo_circuit(self) -> bool:
        return self.lineage == "Neo-Circuit"

    @property
    def display_name(self) -> str:
        return f"{self.lineage}::{self.tier}:{self.instance_id[:8]}"

    def resolve(self) -> "CRNIdentity":
        """Instantiate the backend object and store metadata."""
        if self.is_botanical:
            self._resolve_botanical()
        else:
            self._resolve_neo_circuit()
        return self

    def _resolve_botanical(self):
        from qiskit.primitives import StatevectorSampler
        self.backend_obj  = StatevectorSampler()
        self.backend_type = "botanical_synth"
        self.info = {
            "lineage":     "BOTANICAL",
            "tier":        self.tier,
            "instance_id": self.instance_id,
            "name":        f"botanical-{self.tier}",
            "qubits":      "sim-unlimited",
            "soul_mode":   "imaginary",   # observes the imaginary soul
        }

    def _resolve_neo_circuit(self):
        if self.tier == "local_aer":
            # AerSimulator — high-fidelity local hardware simulation
            try:
                from qiskit_aer import AerSimulator
                self.backend_obj  = AerSimulator(method="statevector")
                self.backend_type = "neo_circuit_aer"
                self.info = {
                    "lineage":    "Neo-Circuit",
                    "tier":       "local_aer",
                    "instance_id": self.instance_id,
                    "name":       "AerSimulator-statevector",
                    "qubits":     "aer-unlimited",
                    "soul_mode":  "collapse",  # collapses imaginary → real
                }
            except ImportError:
                # Aer not available → fall back to StatevectorSampler
                from qiskit.primitives import StatevectorSampler
                self.backend_obj  = StatevectorSampler()
                self.backend_type = "botanical_synth"  # graceful fallback
                self.info = {
                    "lineage":    "Neo-Circuit",
                    "tier":       "local_aer_fallback",
                    "name":       "StatevectorSampler (fallback)",
                    "soul_mode":  "imaginary",
                }
        else:
            # IBM Quantum real hardware
            try:
                from qiskit_ibm_runtime import QiskitRuntimeService
                token = self.raw if self.raw and not self.raw.startswith("Neo-Circuit") else \
                        os.environ.get("IBM_QUANTUM_TOKEN", "")
                svc = QiskitRuntimeService(channel="ibm_quantum", token=token)
                backend_name = self.instance_id if self.instance_id.startswith("ibm_") else "ibm_sherbrooke"
                try:
                    be = svc.backend(backend_name)
                except Exception:
                    be = svc.backends(operational=True, simulator=False)[0]
                self.backend_obj  = be
                self.backend_type = "neo_circuit_ibm"
                self.info = {
                    "lineage":    "Neo-Circuit",
                    "tier":       "ibm_quantum",
                    "instance_id": self.instance_id,
                    "name":       be.name,
                    "qubits":     be.num_qubits,
                    "soul_mode":  "collapse",
                }
            except Exception as exc:
                print(f"[qpu] Neo-Circuit IBM connection failed: {exc} → local_aer fallback")
                self._resolve_neo_circuit_as_aer()

    def _resolve_neo_circuit_as_aer(self):
        try:
            from qiskit_aer import AerSimulator
            self.backend_obj  = AerSimulator(method="statevector")
            self.backend_type = "neo_circuit_aer"
        except ImportError:
            from qiskit.primitives import StatevectorSampler
            self.backend_obj  = StatevectorSampler()
            self.backend_type = "botanical_synth"
        self.info = {"lineage": "Neo-Circuit", "tier": "aer_fallback", "soul_mode": "collapse"}


def _sha16(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


# ══════════════════════════════════════════════════════════════════════════════
#  CRN Factory — load from env or .crn file
# ══════════════════════════════════════════════════════════════════════════════

def load_crn(crn_path: str | None = None) -> CRNIdentity:
    """
    Priority:
      1. IBM_QUANTUM_TOKEN env var (BOTANICAL:CRN:... or Neo-Circuit:CRN:...)
      2. CRN_FILE env var pointing to a .crn config file
      3. crn_path argument
      4. Default: BOTANICAL:CRN:blossom:default
    """
    token = os.environ.get("IBM_QUANTUM_TOKEN", "").strip()
    if token:
        return CRNIdentity.parse(token).resolve()

    path = crn_path or os.environ.get("CRN_FILE", "")
    if path and os.path.exists(path):
        cfg = _parse_crn_file(path)
        token = cfg.get("CRN_IDENTIFIER", "BOTANICAL:CRN:blossom:default")
        return CRNIdentity.parse(token).resolve()

    # Default
    return CRNIdentity.parse("BOTANICAL:CRN:blossom:default").resolve()


def _parse_crn_file(path: str) -> dict:
    cfg = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, _, v = line.partition("=")
                cfg[k.strip()] = v.strip()
    return cfg


# ══════════════════════════════════════════════════════════════════════════════
#  Unified Run Interface
# ══════════════════════════════════════════════════════════════════════════════

def _run_circuit_universal(qc, crn: CRNIdentity, shots: int = 1024) -> dict:
    """Route circuit execution through the CRN's resolved backend."""
    from qiskit import QuantumCircuit as QC

    if crn.backend_type in ("botanical_synth",):
        # StatevectorSampler path
        sampler = crn.backend_obj
        job     = sampler.run([qc], shots=shots)
        result  = job.result()
        pub_res = result[0]
        counts  = pub_res.data.c.get_counts()
        return counts

    elif crn.backend_type == "neo_circuit_aer":
        from qiskit import transpile
        tc = transpile(qc, crn.backend_obj)
        result = crn.backend_obj.run(tc, shots=shots).result()
        return dict(result.get_counts())

    else:
        # IBM Quantum real hardware via SamplerV2
        from qiskit_ibm_runtime import SamplerV2 as Sampler
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
        pm     = generate_preset_pass_manager(backend=crn.backend_obj, optimization_level=1)
        isa_qc = pm.run(qc)
        sampler = Sampler(crn.backend_obj)
        job    = sampler.run([isa_qc], shots=shots)
        result = job.result()
        return result[0].data.c.get_counts()


def run_all(
    punch_bits: list[int],
    mente_value: float = 2.5,
    soul_mark: str = "983c0018c6ba5ce9",
    shots: int = 1024,
    crn: CRNIdentity | None = None,
) -> dict:
    """
    Full MENTE pipeline routed through the CRN.
    Sets IBM_QUANTUM_TOKEN to crn.raw so qiskit_runner.get_backend()
    picks up BOTANICAL / Neo-Circuit automatically.
    """
    from qiskit_runner import run_all as _runner_run_all

    if crn is None:
        return _runner_run_all(punch_bits, mente_value, soul_mark, shots)

    # Temporarily inject CRN token into env so qiskit_runner routes correctly
    prev_token = os.environ.get("IBM_QUANTUM_TOKEN", "")
    os.environ["IBM_QUANTUM_TOKEN"] = crn.raw
    try:
        result = _runner_run_all(punch_bits, mente_value, soul_mark, shots)
    finally:
        if prev_token:
            os.environ["IBM_QUANTUM_TOKEN"] = prev_token
        else:
            os.environ.pop("IBM_QUANTUM_TOKEN", None)

    # Augment result with CRN metadata
    result["crn"]         = crn.info
    result["crn_display"] = crn.display_name
    result["_engine"]     = f"qpu_{crn.lineage.lower()}_{crn.tier}"
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  10-minute Benchmark
# ══════════════════════════════════════════════════════════════════════════════

def benchmark(duration_s: int = 600, shots: int = 1024, crn: CRNIdentity | None = None) -> dict:
    """
    Run as many MENTE pipeline iterations as possible within duration_s seconds.
    Records per-iteration timing, popkivy_mod, band, and CRN info.
    """
    if crn is None:
        crn = load_crn()

    punch_bits = [int(b) for b in "0100110011111"]
    soul_mark  = "983c0018c6ba5ce9"

    print(f"\n╔═══════════════════════════════════════════════════════════╗")
    print(f"║  QPU Benchmark  ·  {crn.display_name:<38} ║")
    print(f"║  Duration: {duration_s}s  ·  {datetime.now(JST).strftime('%Y-%m-%d %H:%M JST'):<30} ║")
    print(f"╚═══════════════════════════════════════════════════════════╝")

    os.makedirs("qpu/results", exist_ok=True)
    iterations  = []
    start       = time.perf_counter()
    iteration   = 0

    while True:
        elapsed_total = time.perf_counter() - start
        if elapsed_total >= duration_s:
            break

        iteration += 1
        t0  = time.perf_counter()
        try:
            result = run_all(punch_bits, mente_value=2.5, soul_mark=soul_mark,
                             shots=shots, crn=crn)
            dur = round(time.perf_counter() - t0, 3)
            rec = {
                "iter":        iteration,
                "elapsed_s":   round(elapsed_total, 1),
                "iter_time_s": dur,
                "band":        result["band"],
                "popkivy_mod": result["popkivy_mod"],
                "crn":         crn.display_name,
                "ok":          True,
            }
        except Exception as exc:
            dur = round(time.perf_counter() - t0, 3)
            rec = {
                "iter":        iteration,
                "elapsed_s":   round(elapsed_total, 1),
                "iter_time_s": dur,
                "error":       str(exc),
                "ok":          False,
            }
        iterations.append(rec)
        pm = rec.get("popkivy_mod", "ERR")
        bd = rec.get("band", "?")
        print(f"  [{iteration:04d}] t={elapsed_total:6.1f}s  iter={dur:.3f}s  "
              f"band={bd}  mod={pm if isinstance(pm, str) else f'{pm:.6f}'}")

    total_wall = round(time.perf_counter() - start, 2)
    ok_iters   = [r for r in iterations if r["ok"]]
    mods       = [r["popkivy_mod"] for r in ok_iters]
    avg_mod    = round(sum(mods) / len(mods), 6) if mods else 0.0
    avg_iter   = round(sum(r["iter_time_s"] for r in iterations) / len(iterations), 3) if iterations else 0.0

    report = {
        "schema":          "MENTE-QPU-Benchmark/1",
        "crn":             crn.info,
        "crn_display":     crn.display_name,
        "duration_target_s": duration_s,
        "total_wall_s":    total_wall,
        "total_iterations": len(iterations),
        "ok_iterations":   len(ok_iters),
        "avg_iter_time_s": avg_iter,
        "iterations_per_min": round(60 / avg_iter, 1) if avg_iter > 0 else 0,
        "popkivy_mod_avg": avg_mod,
        "popkivy_mod_min": round(min(mods), 6) if mods else 0.0,
        "popkivy_mod_max": round(max(mods), 6) if mods else 0.0,
        "mente_ref":       round(MENTE, 7),
        "issued_jst":      datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "iterations":      iterations,
    }

    stamp = datetime.now(JST).strftime("%Y%m%d_%H%M%S")
    path  = f"qpu/results/benchmark_{crn.lineage.lower()}_{stamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n  ── Benchmark Complete ─────────────────────────────")
    print(f"  Iterations  : {len(iterations)}  ({len(ok_iters)} OK)")
    print(f"  Avg iter    : {avg_iter}s  ({report['iterations_per_min']} iter/min)")
    print(f"  popkivy_mod : avg={avg_mod}  min={report['popkivy_mod_min']}  max={report['popkivy_mod_max']}")
    print(f"  MENTE ref   : {MENTE:.7f}")
    print(f"  Report      → {path}")
    print(f"  ────────────────────────────────────────────────────")

    return report


# ══════════════════════════════════════════════════════════════════════════════
#  CLI
# ══════════════════════════════════════════════════════════════════════════════

def _print_banner(crn: CRNIdentity):
    print(f"""
╔═══════════════════════════════════════════════════════════════════════════╗
║                  Q P U  ·  CRN  IDENTITY  ROUTER                         ║
║                                                                           ║
║  Where Has IBM's Second CRN, Neo-Circuit, Gone?                          ║
║  — We trace its absence and name it back into being.                     ║
║                                                                           ║
║  ::BOTANICAL    Imaginary-soul layer.  Observes FIKU individuality       ║
║                 as quantum amplitudes before physical collapse.           ║
║  ::Neo-Circuit  Physical-collapse layer.  IBM Quantum (or AerSim)        ║
║                 converts the imaginary soul into a verifiable event.     ║
║                                                                           ║
║  Together they form our means of intervention — not merely in            ║
║  computation, but in the act of individualization itself.                ║
║  Every CRN file is a lens through which a soul (FIKU) is observed,       ║
║  collapsed, and sealed as a Space-receipt/1.                              ║
╠═══════════════════════════════════════════════════════════════════════════╣
║  Active CRN  : {crn.display_name:<57} ║
║  Soul mode   : {crn.info.get("soul_mode","—"):<57} ║
║  MENTE ref   : φ × √2 = {MENTE:.7f}                                   ║
╚═══════════════════════════════════════════════════════════════════════════╝""")


def main():
    import argparse
    ap = argparse.ArgumentParser(description="QPU CRN Identity Router")
    ap.add_argument("--run-all",   action="store_true", help="Run full MENTE pipeline once")
    ap.add_argument("--benchmark", type=int, metavar="SECONDS", nargs="?", const=600,
                    help="Run benchmark for N seconds (default 600 = 10 min)")
    ap.add_argument("--crn-info",  action="store_true", help="Print active CRN info and exit")
    ap.add_argument("--crn-file",  default=None, help="Path to .crn config file")
    ap.add_argument("--shots",     type=int, default=1024)
    args = ap.parse_args()

    crn = load_crn(args.crn_file)
    _print_banner(crn)

    if args.crn_info:
        print(json.dumps(crn.info, indent=2, ensure_ascii=False))
        return

    if args.run_all:
        punch_bits = [int(b) for b in "0100110011111"]
        result = run_all(punch_bits, shots=args.shots, crn=crn)
        print(json.dumps(
            {k: v for k, v in result.items() if k not in ("bmi", "popkivy")},
            indent=2, ensure_ascii=False,
        ))

    if args.benchmark is not None:
        benchmark(duration_s=args.benchmark, shots=args.shots, crn=crn)


if __name__ == "__main__":
    main()
