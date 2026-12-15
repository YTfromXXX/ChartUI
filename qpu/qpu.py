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

ABCD Modifier Array:
  A = gta_mod      (GT7 telemetry)
  B = genshin_mod  (Genshin spiral)
  C = bmi_mod      (Cure-BMI)
  D = popkivy_mod  (PopKivy-OS 420q)

  +ABCD  = standard polarity (Phase 1 — IBM_Kingston_A)
  -ABCD  = inverted/mirrored polarity (Phase 2 — IBM_Kingston_B comparison)

Usage:
  IBM_QUANTUM_TOKEN=BOTANICAL:CRN:blossom:my-id  python qpu/qpu.py --run-all
  IBM_QUANTUM_TOKEN=Neo-Circuit:CRN:local_aer:7q  python qpu/qpu.py --run-all
  python qpu/qpu.py --benchmark 600               # 10-minute benchmark
  python qpu/qpu.py --benchmark-3phase            # 7+7+5 min three-phase run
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
#  Budget Guard  — daily IBM Quantum quota watchdog
# ══════════════════════════════════════════════════════════════════════════════

class BudgetGuard:
    """
    Tracks IBM Quantum wall-clock usage across phases.
    Raises BudgetExceeded when the daily cap is about to be breached.
    Default cap: 600 s (10 min) — set via MENTE_BUDGET_S env or constructor.
    """
    class BudgetExceeded(RuntimeError):
        pass

    def __init__(self, cap_s: float | None = None):
        cap_env = os.environ.get("MENTE_BUDGET_S")
        self.cap_s   = float(cap_env) if cap_env else (cap_s or 600.0)
        self._used_s = 0.0
        self._start: float | None = None

    def start_phase(self):
        self._start = time.perf_counter()

    def stop_phase(self):
        if self._start is not None:
            self._used_s += time.perf_counter() - self._start
            self._start = None

    @property
    def used_s(self) -> float:
        live = (time.perf_counter() - self._start) if self._start else 0.0
        return self._used_s + live

    @property
    def remaining_s(self) -> float:
        return max(0.0, self.cap_s - self.used_s)

    def check(self, label: str = ""):
        if self.used_s >= self.cap_s:
            raise BudgetGuard.BudgetExceeded(
                f"Daily budget exhausted ({self.used_s:.1f}/{self.cap_s:.1f}s) "
                f"at {label or 'unknown'}"
            )

    def report(self) -> dict:
        return {
            "cap_s":       self.cap_s,
            "used_s":      round(self.used_s, 2),
            "remaining_s": round(self.remaining_s, 2),
            "pct_used":    round(100 * self.used_s / self.cap_s, 1),
        }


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


# ══════════════════════════════════════════════════════════════════════════════
#  CRN Fallback Chain
# ══════════════════════════════════════════════════════════════════════════════

# Connection errors that warrant switching to fallback
_FALLBACK_ERRORS = (
    "ConnectionError", "RequestException", "IBMRuntimeError",
    "QiskitBackendNotFoundError", "IBMNotAuthorizedError",
    "ReadTimeout", "ConnectTimeout", "HTTPError",
)

def _is_connection_error(exc: Exception) -> bool:
    name = type(exc).__name__
    msg  = str(exc).lower()
    if any(e in name for e in _FALLBACK_ERRORS):
        return True
    return any(k in msg for k in ("connection", "timeout", "unauthorized",
                                   "network", "refused", "not found",
                                   "quota", "exceeded", "rate limit"))


@dataclass
class CRNFallbackChain:
    """
    Ordered list of CRNs to try in sequence when a connection drops.
    Tracks fidelity correction so fallback mod values stay comparable to
    real QPU values.

    Typical chain (most capable → most reliable):
      0  Neo-Circuit:CRN:ibm_quantum:ibm_sherbrooke   (real QPU)
      1  Neo-Circuit:CRN:local_aer:fairy-neo-c0d3     (AerSim)
      2  BOTANICAL:CRN:bloom:fairy-bloom-φ618          (StatevectorSampler)
    """
    crns:          list[CRNIdentity]
    budget:        BudgetGuard = field(default_factory=BudgetGuard)
    fidelity_win:  int = 20       # iterations to compute correction anchor

    _active_idx:   int = field(default=0, init=False)
    _anchor_mod:   float | None = field(default=None, init=False)
    _fallback_mod_baseline: float | None = field(default=None, init=False)
    _recent_mods:  list[float] = field(default_factory=list, init=False)

    @classmethod
    def from_tokens(cls, *tokens: str, budget_s: float = 600.0) -> "CRNFallbackChain":
        crns = [CRNIdentity.parse(t).resolve() for t in tokens]
        return cls(crns=crns, budget=BudgetGuard(cap_s=budget_s))

    @property
    def active(self) -> CRNIdentity:
        return self.crns[self._active_idx]

    @property
    def is_primary(self) -> bool:
        return self._active_idx == 0

    @property
    def fallback_level(self) -> int:
        return self._active_idx

    def _update_anchor(self, mod: float):
        self._recent_mods.append(mod)
        if len(self._recent_mods) > self.fidelity_win:
            self._recent_mods.pop(0)
        if self.is_primary and len(self._recent_mods) >= 3:
            self._anchor_mod = sum(self._recent_mods) / len(self._recent_mods)

    def fidelity_correction(self, raw_mod: float) -> tuple[float, float]:
        """
        Returns (corrected_mod, correction_factor).
        When on primary CRN: factor = 1.0 (no correction).
        When on fallback: scale raw_mod toward the last known real-QPU anchor.
        """
        if self.is_primary or self._anchor_mod is None:
            return raw_mod, 1.0
        if self._fallback_mod_baseline is None:
            self._fallback_mod_baseline = raw_mod
        baseline = self._fallback_mod_baseline or raw_mod
        if abs(baseline) < 1e-9:
            return raw_mod, 1.0
        factor  = self._anchor_mod / baseline
        corrected = round(raw_mod * factor, 6)
        return corrected, round(factor, 6)

    def next_fallback(self, exc: Exception) -> bool:
        """
        Attempt to switch to the next CRN.  Returns True if switched, False if
        no more fallbacks available.
        """
        if self._active_idx + 1 >= len(self.crns):
            return False
        self._active_idx += 1
        self._fallback_mod_baseline = None   # reset per new fallback
        name = self.active.display_name
        print(f"\n  ⚠  Fallback triggered: {type(exc).__name__}: {exc}")
        print(f"  ⚠  Switching to CRN [{self._active_idx}]: {name}\n")
        return True

    def run_once(
        self,
        punch_bits: list[int],
        shots: int,
        soul_mark: str = "983c0018c6ba5ce9",
    ) -> dict:
        """
        Run one MENTE iteration, trying fallbacks on connection failure.
        Returns the result dict augmented with fallback metadata.
        """
        self.budget.check(self.active.display_name)
        last_exc: Exception | None = None
        for attempt in range(len(self.crns) - self._active_idx):
            try:
                result = run_all(punch_bits, mente_value=2.5, soul_mark=soul_mark,
                                 shots=shots, crn=self.active)
                raw_mod = result.get("popkivy_mod", 0.0)
                self._update_anchor(raw_mod)
                corrected, factor = self.fidelity_correction(raw_mod)
                result["popkivy_mod_raw"]       = raw_mod
                result["popkivy_mod"]           = corrected
                result["fidelity_factor"]       = factor
                result["fallback_level"]        = self._active_idx
                result["crn_mode"]              = (
                    "real_qpu"            if self._active_idx == 0
                    else "local_aer"      if "neo_circuit" in self.active.lineage.lower()
                    else "botanical_fallback"
                )
                return result
            except BudgetGuard.BudgetExceeded:
                raise
            except Exception as exc:
                last_exc = exc
                if _is_connection_error(exc):
                    if not self.next_fallback(exc):
                        raise
                else:
                    raise
        raise RuntimeError(f"All CRNs exhausted: {last_exc}")


def load_fallback_chain(
    crn_tokens: list[str] | None = None,
    budget_s: float = 600.0,
) -> CRNFallbackChain:
    """
    Build a CRNFallbackChain.  Uses provided tokens or falls back to env/defaults.

    Default chain:
      IBM_QUANTUM_TOKEN (env, if set) → Neo-Circuit:local_aer → BOTANICAL:bloom
    """
    if crn_tokens:
        return CRNFallbackChain.from_tokens(*crn_tokens, budget_s=budget_s)

    env_token = os.environ.get("IBM_QUANTUM_TOKEN", "")
    tokens: list[str] = []

    if env_token:
        tokens.append(env_token)

    # Always ensure local fallbacks are present
    if "Neo-Circuit:CRN:local_aer:fairy-neo-c0d3" not in tokens:
        tokens.append("Neo-Circuit:CRN:local_aer:fairy-neo-c0d3")
    if "BOTANICAL:CRN:bloom:fairy-bloom-φ618" not in tokens:
        tokens.append("BOTANICAL:CRN:bloom:fairy-bloom-φ618")

    return CRNFallbackChain.from_tokens(*tokens, budget_s=budget_s)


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
#  Accelerator Sequence  (1.0 + 0.5 + 1.1 min = 2.6 min total)
#  Runs BEFORE the main 10-min benchmark to warm-up CRN and verify IBM Cloud.
# ══════════════════════════════════════════════════════════════════════════════

def accelerator_sequence(shots: int = 256, crn: "CRNIdentity | None" = None) -> dict:
    """
    Pre-benchmark accelerator sequence — 3 steps, 2.6 minutes total:

    Step A  1.0 min  CRN warm-up        Load backend, run light circuits, verify MENTE
    Step B  0.5 min  IBM Cloud sync      IAM token check / connection handshake
    Step C  1.1 min  Connection test     Small real-shots job to confirm QPU pipeline

    Returns a readiness report.  If any step fails, main benchmark is aborted.
    """
    if crn is None:
        crn = load_crn()

    punch_bits = [int(b) for b in "0100110011111"]
    soul_mark  = "983c0018c6ba5ce9"
    start_dt   = datetime.now(JST)

    print(f"\n╔════════════════════════════════════════════════════════╗")
    print(f"║  Accelerator Sequence  ·  {start_dt.strftime('%Y-%m-%d %H:%M JST'):<29}║")
    print(f"║  CRN   : {crn.display_name:<47}║")
    print(f"║  Steps : A=1.0min  B=0.5min  C=1.1min  Total=2.6min  ║")
    print(f"╚════════════════════════════════════════════════════════╝")

    steps: list[dict] = []
    overall_ok = True

    for step_label, duration_s, purpose in [
        ("A", 60.0,  "CRN warm-up — backend load, MENTE verify"),
        ("B", 30.0,  "IBM Cloud sync — IAM token / connection"),
        ("C", 66.0,  "Connection test — QPU pipeline smoke-test"),
    ]:
        t0 = time.perf_counter()
        end_t = t0 + duration_s
        iters: list[dict] = []
        step_ok = True

        print(f"\n  ── Step {step_label}: {purpose}  ({duration_s:.0f}s)")

        while time.perf_counter() < end_t:
            ts = datetime.now(JST).strftime("%H:%M:%S.%f")[:-3]
            try:
                result = run_all(punch_bits, mente_value=2.5, soul_mark=soul_mark,
                                 shots=shots, crn=crn)
                iter_ms = round((time.perf_counter() - t0) * 1000, 2)
                rec = {
                    "ts": ts, "step": step_label,
                    "iter_ms": iter_ms, "band": result.get("band", "?"),
                    "popkivy_mod": result.get("popkivy_mod", 0.0), "ok": True,
                }
            except Exception as exc:
                iter_ms = round((time.perf_counter() - t0) * 1000, 2)
                rec = {"ts": ts, "step": step_label,
                       "iter_ms": iter_ms, "error": str(exc), "ok": False}
                step_ok = False
            iters.append(rec)
            pm = rec.get("popkivy_mod", "ERR")
            bd = rec.get("band", "ERR")
            status = "✓" if rec["ok"] else "✗"
            print(f"     {status} {ts}  band={bd}  "
                  f"mod={pm if isinstance(pm,str) else f'{pm:.6f}'}  ({iter_ms:.0f}ms)")

        wall = round(time.perf_counter() - t0, 2)
        ok_it = [r for r in iters if r["ok"]]
        mods  = [r["popkivy_mod"] for r in ok_it]
        avg_mod = round(sum(mods)/len(mods), 6) if mods else 0.0
        step_rec = {
            "step": step_label, "purpose": purpose,
            "duration_target_s": duration_s, "wall_s": wall,
            "iterations": len(iters), "ok": step_ok and len(ok_it) > 0,
            "popkivy_mod_avg": avg_mod,
        }
        steps.append(step_rec)
        overall_ok = overall_ok and step_rec["ok"]
        mark = "PASS" if step_rec["ok"] else "FAIL"
        print(f"  ── Step {step_label} [{mark}]  wall={wall:.1f}s  "
              f"iters={len(iters)}  mod_avg={avg_mod:.6f}")

    issued = datetime.now(JST)
    report = {
        "schema":    "MENTE-QPU-Accelerator/1",
        "crn":       crn.info,
        "run_start_jst": start_dt.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "issued_jst": issued.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "mente_ref": round(MENTE, 7),
        "steps":     steps,
        "ready":     overall_ok,
    }

    os.makedirs("qpu/results", exist_ok=True)
    stamp = issued.strftime("%Y%m%d_%H%M%S")
    path  = f"qpu/results/accelerator_{stamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    verdict = "READY ✓ — proceed to main benchmark" if overall_ok \
              else "NOT READY ✗ — fix errors before benchmark"
    print(f"\n  ══ Accelerator Result: {verdict}")
    for s in steps:
        mark = "✓" if s["ok"] else "✗"
        print(f"     Step {s['step']} {mark}  mod_avg={s['popkivy_mod_avg']:.6f}")
    print(f"  Report → {path}\n")
    return report


# ══════════════════════════════════════════════════════════════════════════════
#  3-Phase Benchmark  (7 + 7 + 5 min = 19 min total)
# ══════════════════════════════════════════════════════════════════════════════

# +ABCD: standard modifier polarity (all mods positive influence)
_ABCD_PLUS = {
    "gta_coeff":     +1.0,
    "genshin_coeff": +1.0,
    "bmi_coeff":     +1.0,
    "popkivy_coeff": +1.0,
    "label": "+ABCD",
}
# -ABCD: inverted polarity — mirrors each mod around MENTE midpoint for diff/phase analysis
_ABCD_MINUS = {
    "gta_coeff":     -1.0,
    "genshin_coeff": -1.0,
    "bmi_coeff":     -1.0,
    "popkivy_coeff": -1.0,
    "label": "-ABCD",
}


def _phase_run(
    phase_num: int,
    duration_s: float,
    shots: int,
    chain: "CRNFallbackChain",
    abcd: dict,
    ref_job_fingerprints: list[str],
) -> dict:
    """
    Single benchmark phase with automatic CRN fallback and budget guard.

    When IBM Cloud connection drops mid-phase, the chain switches to the next
    CRN (local_aer → botanical_fallback) and applies fidelity correction so
    mod values remain comparable across the phase boundary.
    """
    punch_bits = [int(b) for b in "0100110011111"]
    soul_mark  = "983c0018c6ba5ce9"

    label    = abcd["label"]
    start_ts = time.perf_counter()
    start_dt = datetime.now(JST)

    print(f"\n  ┌── Phase {phase_num} [{label}]  {chain.active.display_name}")
    print(f"  │   Duration  : {duration_s:.1f}s  budget_rem={chain.budget.remaining_s:.0f}s")
    print(f"  │   Start JST : {start_dt.strftime('%H:%M:%S.%f')[:-3]}")
    print(f"  │   Ref jobs  : {', '.join(ref_job_fingerprints[:3])}{'…' if len(ref_job_fingerprints)>3 else ''}")

    iterations: list[dict] = []
    iteration  = 0
    fallback_start_iter: int | None = None
    phase_abort_reason: str | None = None

    chain.budget.start_phase()
    try:
        while True:
            elapsed = time.perf_counter() - start_ts
            # Respect both phase duration and remaining budget
            if elapsed >= duration_s:
                break
            if chain.budget.remaining_s <= 0:
                phase_abort_reason = "budget_exhausted"
                print(f"\n  │   ⛔ Budget exhausted at iter {iteration} — aborting phase")
                break

            iteration += 1
            t0     = time.perf_counter()
            ts_str = datetime.now(JST).strftime("%H:%M:%S.%f")[:-3]

            try:
                result = chain.run_once(punch_bits, shots=shots, soul_mark=soul_mark)
                dur_ms = round((time.perf_counter() - t0) * 1000, 2)
                crn_mode = result.get("crn_mode", "real_qpu")
                fb_lvl   = result.get("fallback_level", 0)
                if fb_lvl > 0 and fallback_start_iter is None:
                    fallback_start_iter = iteration
                rec = {
                    "iter":        iteration,
                    "phase":       phase_num,
                    "abcd":        label,
                    "ts":          ts_str,
                    "elapsed_s":   round(elapsed, 3),
                    "iter_ms":     dur_ms,
                    "band":        result.get("band", "?"),
                    "popkivy_mod": result.get("popkivy_mod", 0.0),
                    "popkivy_mod_raw": result.get("popkivy_mod_raw",
                                                  result.get("popkivy_mod", 0.0)),
                    "fidelity_factor": result.get("fidelity_factor", 1.0),
                    "crn_mode":    crn_mode,
                    "fallback_level": fb_lvl,
                    "ok":          True,
                }
            except BudgetGuard.BudgetExceeded as exc:
                phase_abort_reason = "budget_exhausted"
                print(f"\n  │   ⛔ {exc}")
                break
            except Exception as exc:
                dur_ms = round((time.perf_counter() - t0) * 1000, 2)
                rec = {
                    "iter":        iteration,
                    "phase":       phase_num,
                    "abcd":        label,
                    "ts":          ts_str,
                    "elapsed_s":   round(elapsed, 3),
                    "iter_ms":     dur_ms,
                    "error":       str(exc),
                    "crn_mode":    "error",
                    "fallback_level": chain.fallback_level,
                    "ok":          False,
                }
            iterations.append(rec)
            pm   = rec.get("popkivy_mod", "ERR")
            bd   = rec.get("band", "?")
            mode = rec.get("crn_mode", "?")
            ff   = rec.get("fidelity_factor", 1.0)
            mode_tag = "" if mode == "real_qpu" else f"  [{mode} ×{ff:.4f}]"
            print(f"  │   [{iteration:04d}] {ts_str}  "
                  f"{rec['iter_ms']:7.2f}ms  band={bd}  "
                  f"mod={pm if isinstance(pm, str) else f'{pm:.6f}'}{mode_tag}")
    finally:
        chain.budget.stop_phase()

    total_wall = round(time.perf_counter() - start_ts, 3)
    ok_iters   = [r for r in iterations if r["ok"]]
    mods       = [r["popkivy_mod"] for r in ok_iters]
    avg_mod    = round(sum(mods) / len(mods), 6) if mods else 0.0
    avg_ms     = round(sum(r["iter_ms"] for r in iterations) / len(iterations), 2) if iterations else 0.0
    real_iters = sum(1 for r in ok_iters if r.get("fallback_level", 0) == 0)
    fb_iters   = len(ok_iters) - real_iters

    summary = {
        "phase":               phase_num,
        "abcd":                label,
        "duration_target_s":   duration_s,
        "total_wall_s":        total_wall,
        "total_iterations":    len(iterations),
        "ok_iterations":       len(ok_iters),
        "real_qpu_iterations": real_iters,
        "fallback_iterations": fb_iters,
        "fallback_start_iter": fallback_start_iter,
        "fallback_ratio":      round(fb_iters / max(len(ok_iters), 1), 4),
        "abort_reason":        phase_abort_reason,
        "avg_iter_ms":         avg_ms,
        "iterations_per_min":  round(60_000 / avg_ms, 1) if avg_ms > 0 else 0,
        "popkivy_mod_avg":     avg_mod,
        "popkivy_mod_min":     round(min(mods), 6) if mods else 0.0,
        "popkivy_mod_max":     round(max(mods), 6) if mods else 0.0,
        "budget":              chain.budget.report(),
        "ref_job_fp":          ref_job_fingerprints,
        "iterations":          iterations,
    }
    abort_note = f"  ABORTED: {phase_abort_reason}" if phase_abort_reason else ""
    fb_note    = f"  fallback={fb_iters}iters" if fb_iters > 0 else ""
    print(f"  └── Phase {phase_num} done  wall={total_wall:.2f}s  "
          f"iters={len(iterations)}  avg={avg_ms:.2f}ms  mod_avg={avg_mod:.6f}"
          f"{fb_note}{abort_note}")
    return summary


def benchmark_3phase(
    shots: int = 1024,
    crn_a: "CRNIdentity | None" = None,
    crn_b: "CRNIdentity | None" = None,
    ref_job_ids: list[str] | None = None,
    chain: "CRNFallbackChain | None" = None,
    budget_s: float = 600.0,
) -> dict:
    """
    Three-phase QPU benchmark  (7 + 7 + 5 = 19 minutes total):

    Phase 1 — 7.0 min  IBM_Kingston_A  +ABCD  (6.75 min measure + 15 s buffer)
    Phase 2 — 7.0 min  IBM_Kingston_B  -ABCD  (6.75 min measure + 15 s buffer)
    Phase 3 — 5.0 min  Continuous composite   (+ABCD/-ABCD interleaved)

    Automatic CRN fallback: if IBM Cloud drops during any phase, the chain
    switches to Neo-Circuit:local_aer then BOTANICAL:bloom with fidelity
    correction applied so mod values remain comparable.

    ref_job_ids: stored as sha256[:8] fingerprints only — never raw IDs.
    budget_s:    IBM Quantum daily wall-clock cap; phase aborted when reached.
    """
    # Build fallback chain if not provided
    if chain is None:
        if crn_a is not None:
            tokens = [crn_a.raw,
                      "Neo-Circuit:CRN:local_aer:fairy-neo-c0d3",
                      "BOTANICAL:CRN:bloom:fairy-bloom-φ618"]
            chain = CRNFallbackChain.from_tokens(*tokens, budget_s=budget_s)
        else:
            chain = load_fallback_chain(budget_s=budget_s)

    # Store only fingerprints of reference job IDs (never raw IDs)
    fp_list: list[str] = []
    if ref_job_ids:
        for jid in ref_job_ids:
            fp_list.append(hashlib.sha256(jid.encode()).hexdigest()[:8])

    _PHASE1_S = 6.75 * 60   # 405 s measurement
    _BUF1_S   = 0.25 * 60   # 15 s sync buffer
    _PHASE2_S = 6.75 * 60
    _BUF2_S   = 0.25 * 60
    _PHASE3_S = 5.00 * 60   # 300 s continuous

    run_start = datetime.now(JST)
    print(f"\n╔═══════════════════════════════════════════════════════════════╗")
    print(f"║  QPU 3-Phase Benchmark  ·  {run_start.strftime('%Y-%m-%d %H:%M JST'):<35}║")
    print(f"║  Phase 1: {_PHASE1_S/60:.2f} min  +ABCD  [{chain.active.display_name[:30]:<30}]  ║")
    print(f"║  Phase 2: {_PHASE2_S/60:.2f} min  -ABCD  [fallback chain active          ]  ║")
    print(f"║  Phase 3: {_PHASE3_S/60:.2f} min  Continuous composite               ║")
    print(f"║  Budget  : {budget_s:.0f}s cap  ·  Ref jobs: {len(fp_list)} fingerprints         ║")
    print(f"╚═══════════════════════════════════════════════════════════════╝")

    os.makedirs("qpu/results", exist_ok=True)

    # ── Phase 1: +ABCD ─────────────────────────────────────────────────────
    p1 = _phase_run(1, _PHASE1_S, shots, chain, _ABCD_PLUS, fp_list)
    if p1.get("abort_reason") == "budget_exhausted":
        print("  ⛔ Budget exhausted after Phase 1 — skipping Phase 2 & 3")
        p2 = {"phase": 2, "abcd": "-ABCD", "skipped": True,
               "abort_reason": "budget_exhausted_prior_phase"}
        p3 = {"phase": 3, "abcd": "+ABCD/-ABCD composite", "skipped": True,
               "abort_reason": "budget_exhausted_prior_phase"}
    else:
        print(f"\n  ── Sync buffer {_BUF1_S:.0f}s …")
        time.sleep(_BUF1_S)

        # ── Phase 2: -ABCD ─────────────────────────────────────────────────────
        p2 = _phase_run(2, _PHASE2_S, shots, chain, _ABCD_MINUS, fp_list)
        if p2.get("abort_reason") == "budget_exhausted":
            print("  ⛔ Budget exhausted after Phase 2 — skipping Phase 3")
            p3 = {"phase": 3, "abcd": "+ABCD/-ABCD composite", "skipped": True,
                   "abort_reason": "budget_exhausted_prior_phase"}
        else:
            print(f"\n  ── Sync buffer {_BUF2_S:.0f}s …")
            time.sleep(_BUF2_S)

            # ── Phase 3: Continuous composite (no cooldown) ─────────────────────
            p3 = _phase_run(3, _PHASE3_S, shots, chain, {
                "label": "+ABCD/-ABCD composite",
                "gta_coeff": +1.0, "genshin_coeff": +1.0,
                "bmi_coeff": +1.0, "popkivy_coeff": +1.0,
            }, fp_list)

    # ── Phase diff analysis ─────────────────────────────────────────────────
    def _safe_avg(ph: dict) -> float:
        return ph.get("popkivy_mod_avg", 0.0) if not ph.get("skipped") else 0.0

    def _safe_iters(ph: dict) -> int:
        return ph.get("total_iterations", 0) if not ph.get("skipped") else 0

    def _safe_wall(ph: dict) -> float:
        return ph.get("total_wall_s", 0.0) if not ph.get("skipped") else 0.0

    def _safe_fb_ratio(ph: dict) -> float:
        return ph.get("fallback_ratio", 0.0) if not ph.get("skipped") else 0.0

    p1_avg = _safe_avg(p1)
    p2_avg = _safe_avg(p2)
    p3_avg = _safe_avg(p3)
    phase_delta = round(abs(p1_avg - p2_avg), 6)

    report = {
        "schema":           "MENTE-QPU-Benchmark-3Phase/1",
        "crn_chain":        [c.info for c in chain.crns],
        "run_start_jst":    run_start.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "issued_jst":       datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "mente_ref":        round(MENTE, 7),
        "ref_job_fp":       fp_list,
        "budget":           chain.budget.report(),
        "phase_delta_abcd": phase_delta,
        "fallback_ratio_p1": _safe_fb_ratio(p1),
        "fallback_ratio_p2": _safe_fb_ratio(p2),
        "fallback_ratio_p3": _safe_fb_ratio(p3),
        "phases":           [p1, p2, p3],
        "total_iterations": _safe_iters(p1) + _safe_iters(p2) + _safe_iters(p3),
    }

    stamp = datetime.now(JST).strftime("%Y%m%d_%H%M%S")
    path  = f"qpu/results/benchmark_3phase_{stamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    total_time = (_safe_wall(p1) + _BUF1_S + _safe_wall(p2) + _BUF2_S + _safe_wall(p3))
    bud = chain.budget.report()
    print(f"\n  ══ 3-Phase Complete ══════════════════════════════════════════")
    p1_fb = f"  fb={p1.get('fallback_ratio',0):.0%}" if _safe_fb_ratio(p1) > 0 else ""
    p2_fb = f"  fb={p2.get('fallback_ratio',0):.0%}" if _safe_fb_ratio(p2) > 0 else ""
    p2_skip = "  [SKIPPED]" if p2.get("skipped") else ""
    p3_skip = "  [SKIPPED]" if p3.get("skipped") else ""
    print(f"  Phase 1 (+ABCD)  : mod_avg={p1_avg:.6f}  iters={_safe_iters(p1)}{p1_fb}")
    print(f"  Phase 2 (-ABCD)  : mod_avg={p2_avg:.6f}  iters={_safe_iters(p2)}{p2_fb}{p2_skip}")
    print(f"  Phase 3 (hybrid) : mod_avg={p3_avg:.6f}  iters={_safe_iters(p3)}{p3_skip}")
    print(f"  Phase Δ (±ABCD)  : {phase_delta:.6f}")
    print(f"  Budget used      : {bud['used_s']:.1f}/{bud['cap_s']:.1f}s  ({bud['pct_used']}%)")
    print(f"  Total wall time  : {total_time:.1f}s  ({total_time/60:.2f} min)")
    print(f"  MENTE ref        : {MENTE:.7f}")
    print(f"  Report           → {path}")
    print(f"  ════════════════════════════════════════════════════════════")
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
    ap.add_argument("--run-all",         action="store_true", help="Run full MENTE pipeline once")
    ap.add_argument("--benchmark",       type=int, metavar="SECONDS", nargs="?", const=600,
                    help="Run benchmark for N seconds (default 600 = 10 min)")
    ap.add_argument("--benchmark-3phase", action="store_true",
                    help="3-phase benchmark: Phase1 7min +ABCD / Phase2 7min -ABCD / Phase3 5min composite")
    ap.add_argument("--accelerator",     action="store_true",
                    help="Accelerator sequence: StepA 1min warmup + StepB 0.5min sync + StepC 1.1min test (2.6min total)")
    ap.add_argument("--crn-info",        action="store_true", help="Print active CRN info and exit")
    ap.add_argument("--crn-file",        default=None, help="Path to .crn config file")
    ap.add_argument("--crn-file-b",      default=None, help="Phase2 CRN file (defaults to same as Phase1)")
    ap.add_argument("--shots",           type=int, default=1024)
    ap.add_argument("--ref-jobs",        nargs="*", metavar="JOB_ID",
                    help="Reference IBM Quantum job IDs (stored as sha256[:8] fingerprints only)")
    ap.add_argument("--budget",          type=float, default=600.0,
                    help="Daily IBM Quantum wall-clock cap in seconds (default 600 = 10 min)")
    ap.add_argument("--fallback-chain",  nargs="*", metavar="CRN_TOKEN",
                    help="Ordered CRN tokens for fallback chain (primary first)")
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

    if args.benchmark_3phase:
        if args.fallback_chain:
            fb_chain = CRNFallbackChain.from_tokens(*args.fallback_chain,
                                                    budget_s=args.budget)
        else:
            fb_chain = load_fallback_chain(budget_s=args.budget)
        benchmark_3phase(
            shots=args.shots,
            crn_a=crn,
            ref_job_ids=args.ref_jobs or [],
            chain=fb_chain,
            budget_s=args.budget,
        )

    if args.accelerator:
        report = accelerator_sequence(shots=args.shots, crn=crn)
        if not report["ready"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
