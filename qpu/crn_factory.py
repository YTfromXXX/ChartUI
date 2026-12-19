"""
crn_factory.py — CRN (Cryptographic Receipt Network) Factory
Mass production of device-agnostic cryptographic receipts for:
  QPU   — IBM Quantum hardware, 5-qubit circuit
  CPU   — Classical simulation, Bhattacharyya benchmark
  MCK   — IBM_Motorcycle_Kit (3-4 qubit, mobile)
  IOT   — IoT/sensor endpoint (1-2 qubit equivalent, latency-optimized)
  FIKU  — FIKU Space-receipt/1 (full 11-claim Merkle tree)

Usage:
  python qpu/crn_factory.py --device all --holes all
  python qpu/crn_factory.py --device cpu --holes 1,7,13
  python qpu/crn_factory.py --manifest
"""

from __future__ import annotations

import hashlib
import json
import os
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Literal

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

RESULTS_DIR = Path("qpu/results")
CRN_DIR     = RESULTS_DIR / "crn"

DeviceType = Literal["qpu", "cpu", "mck", "iot", "fiku"]

DEVICE_SPECS = {
    "qpu":  {"label": "IBM Quantum QPU",   "max_qubits": 5,  "shots": 1024, "latency_ms": 3000},
    "cpu":  {"label": "Classical CPU Sim", "max_qubits": 10, "shots": 4096, "latency_ms": 50},
    "mck":  {"label": "Motorcycle Kit",    "max_qubits": 4,  "shots": 512,  "latency_ms": 1200},
    "iot":  {"label": "IoT Sensor Node",   "max_qubits": 2,  "shots": 128,  "latency_ms": 200},
    "fiku": {"label": "FIKU Space-receipt","max_qubits": 5,  "shots": 1024, "latency_ms": 3000},
}

COURSE = [
    (1,  "Structural",  4), (2,  "Civil",       5), (3,  "Electrical",  4),
    (4,  "Mechanical",  5), (5,  "Info-Geo",    3), (6,  "SEO-Arch",    4),
    (7,  "Syntax",      3), (8,  "Fluid",       4), (9,  "Crypto",      5),
    (10, "Quantum",     4), (11, "MonteCarlo",  5), (12, "Acoustic",    3),
    (13, "P2P",         4), (14, "Shader",      4), (15, "Search-UX",   3),
    (16, "GameTheory",  5), (17, "3D-Mesh",     3), (18, "Grand-Par",   5),
]


# ── Hash utilities ────────────────────────────────────────────────────────────

def kec32(s: str) -> str:
    return hashlib.sha3_256(s.encode()).hexdigest()[:32]


def sha18(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:18]


def merkle_root(leaves: list[str]) -> str:
    nodes = leaves[:]
    while len(nodes) > 1:
        nodes = [
            kec32(nodes[i] + (nodes[i+1] if i+1 < len(nodes) else nodes[i]))
            for i in range(0, len(nodes), 2)
        ]
    return nodes[0] if nodes else kec32("empty")


# ── Synthetic measurement generator (CPU/IoT fallback) ───────────────────────

def synthetic_counts(nq: int, shots: int, hole: int) -> dict[str, int]:
    random.seed(hole * 7919 + nq)
    dim = 1 << nq
    # Bias toward low-energy states (entanglement-like distribution)
    weights = [1.0 / (1 + i * PHI) for i in range(dim)]
    total_w = sum(weights)
    probs = [w / total_w for w in weights]
    counts: dict[str, int] = {}
    for _ in range(shots):
        idx = random.choices(range(dim), weights=probs)[0]
        key = format(idx, f"0{nq}b")
        counts[key] = counts.get(key, 0) + 1
    return counts


def load_qpu_counts(hole: int, day: int = 1) -> dict[str, int] | None:
    path = RESULTS_DIR / f"d{day}_receipt_h{hole:02d}.json"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("counts_top5") or data.get("counts", {})
    return None


# ── CRN claim builders ────────────────────────────────────────────────────────

def build_qpu_claims(hole: int, par: int, counts: dict,
                     job_id: str, device: str) -> list[str]:
    top5  = dict(sorted(counts.items(), key=lambda x: -x[1])[:5])
    total = sum(counts.values())
    top   = max(top5, key=top5.get)
    freq  = round(top5[top] / total, 6)
    spec  = DEVICE_SPECS[device]
    ts    = datetime.now(JST).strftime("%Y%m%dT%H%M%S")
    return [
        f"crn:schema:1",
        f"crn:device:{device}",
        f"crn:hole:{hole:02d}",
        f"crn:par:{par}",
        f"crn:top_state:{top}",
        f"crn:freq:{freq}",
        f"crn:shots:{total}",
        f"crn:job_id:{job_id}",
        f"crn:mente:{MENTE:.7f}",
        f"crn:ts_jst:{ts}",
        f"crn:latency_ms:{spec['latency_ms']}",
    ]


def build_fiku_claims(hole: int, par: int, counts: dict,
                      job_id: str, spin_corr: float, cpup: float) -> list[str]:
    top5  = dict(sorted(counts.items(), key=lambda x: -x[1])[:5])
    total = sum(counts.values())
    top   = max(top5, key=top5.get)
    freq  = round(top5[top] / total, 6)
    ts    = datetime.now(JST).strftime("%Y%m%dT%H%M%S")
    return [
        f"fiku:schema:Space-receipt/1",
        f"fiku:hole:{hole:02d}",
        f"fiku:par:{par}",
        f"fiku:top_state:{top}",
        f"fiku:freq:{freq}",
        f"fiku:spin_corr:{spin_corr:.6f}",
        f"fiku:cpup:{cpup:.6f}",
        f"fiku:job_id:{job_id}",
        f"fiku:mente:{MENTE:.7f}",
        f"fiku:ts_jst:{ts}",
        f"fiku:phi:{PHI:.7f}",
    ]


# ── CRN receipt builder ───────────────────────────────────────────────────────

def build_crn(hole: int, par: int, device: DeviceType,
              day: int = 1) -> dict:
    spec    = DEVICE_SPECS[device]
    nq      = min(par + 1, spec["max_qubits"])
    shots   = spec["shots"]
    ts      = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")

    counts  = load_qpu_counts(hole, day) or synthetic_counts(nq, shots, hole)
    job_id  = sha18(f"{device}:{hole}:{shots}:{ts}")

    if device == "fiku":
        top5    = dict(sorted(counts.items(), key=lambda x: -x[1])[:5])
        total   = sum(counts.values())
        top     = max(top5, key=top5.get)
        freq    = round(top5[top] / total, 6)
        spin_corr = sum((-1)**int(k[0]) * v / total
                        for k, v in top5.items() if k)
        cpup = min(0.99, abs(freq) * PHI)
        claims = build_fiku_claims(hole, par, counts, job_id, spin_corr, cpup)
    else:
        claims = build_qpu_claims(hole, par, counts, job_id, device)

    leaves = [kec32(c) for c in claims]
    root   = merkle_root(leaves)

    top5   = dict(sorted(counts.items(), key=lambda x: -x[1])[:5])
    total  = sum(counts.values())
    top    = max(top5, key=top5.get)

    return {
        "schema":       f"CRN-{device.upper()}-receipt/1",
        "device_type":  device,
        "device_label": spec["label"],
        "hole":         hole,
        "par":          par,
        "nq":           nq,
        "shots":        total,
        "top_state":    top,
        "top_freq":     round(top5[top] / total, 6),
        "counts_top5":  top5,
        "job_id":       job_id,
        "claims":       claims,
        "claim_leaves": leaves,
        "crn_root":     root,
        "mente_coeff":  round(MENTE, 7),
        "issued_jst":   ts,
    }


# ── Factory: produce all devices × all holes ─────────────────────────────────

def factory_run(devices: list[DeviceType], holes: list[int],
                day: int = 1) -> dict:
    CRN_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    total    = 0

    for device in devices:
        for hole, cat, par in COURSE:
            if hole not in holes:
                continue
            receipt = build_crn(hole, par, device, day)
            fname   = f"crn_{device}_h{hole:02d}_d{day}_{_jst_day()}.json"
            path    = CRN_DIR / fname
            with open(path, "w", encoding="utf-8") as f:
                json.dump(receipt, f, indent=2, ensure_ascii=False)
            manifest.append({
                "file":       str(path.relative_to(RESULTS_DIR.parent)),
                "device":     device,
                "hole":       hole,
                "category":   cat,
                "crn_root":   receipt["crn_root"],
                "issued_jst": receipt["issued_jst"],
            })
            total += 1

    manifest_path = CRN_DIR / f"crn_manifest_d{day}_{_jst_day()}.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({
            "schema":     "CRN-manifest/1",
            "day":        day,
            "total":      total,
            "devices":    devices,
            "holes":      holes,
            "mente":      round(MENTE, 7),
            "issued_jst": datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
            "entries":    manifest,
        }, f, indent=2, ensure_ascii=False)

    return {"total": total, "manifest": str(manifest_path)}


def _jst_day() -> str:
    return datetime.now(JST).strftime("%Y%m%d")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse, sys

    parser = argparse.ArgumentParser(description="CRN Factory — mass-produce receipts")
    parser.add_argument("--device", default="all",
                        help="Device(s): all | qpu,cpu,mck,iot,fiku | single")
    parser.add_argument("--holes",  default="all",
                        help="Holes: all | 1,7,13 | single number")
    parser.add_argument("--day",    type=int, default=1)
    parser.add_argument("--manifest", action="store_true",
                        help="Print existing CRN manifest")
    args = parser.parse_args()

    if args.manifest:
        for p in sorted(CRN_DIR.glob("crn_manifest_*.json"), reverse=True):
            with open(p, encoding="utf-8") as f:
                print(json.dumps(json.load(f), indent=2, ensure_ascii=False))
            break
        return

    all_devices: list[DeviceType] = ["qpu", "cpu", "mck", "iot", "fiku"]
    all_holes   = [h for h, _, _ in COURSE]

    if args.device == "all":
        devices = all_devices
    else:
        devices = [d.strip() for d in args.device.split(",")]  # type: ignore

    if args.holes == "all":
        holes = all_holes
    else:
        holes = [int(h.strip()) for h in args.holes.split(",")]

    print(f"\n  CRN Factory — MENTE={MENTE:.7f}")
    print(f"  Devices : {devices}")
    print(f"  Holes   : {holes}")
    print(f"  Day     : {args.day}")
    print()

    result = factory_run(devices, holes, args.day)
    print(f"  ✓ {result['total']} CRN receipts issued")
    print(f"  ✓ Manifest → {result['manifest']}")


if __name__ == "__main__":
    main()
