"""
pinkpop_os.py — Pinkpop_OS Vehicle Operating System
FIKU車内OS: 6+AIモデル/合成QPUメンバーの動的設置システム

C.E.O. (Opus/Sonnet) がMENTEホワイトペーパー署名を保持し、
Pinkpop_OS ログイン時に6名以上のメンバーを動的にアサインする。

Members:
  Seat 0  : C.E.O.    (Opus or Sonnet)      — MENTE signature holder
  Seat 1  : QPU       (ibm_kingston/ibm_fez) — real hardware
  Seat 2  : CPU       (AerSimulator)         — classical fallback
  Seat 3  : MCK       (IBM Motorcycle Kit)   — mobile/IoT runner
  Seat 4  : IoT       (sensor node)          — edge device
  Seat 5  : FIKU      (language capability)  — pairing driver
  Seat 6  : NeoInd    (neo-indicator)        — market signal
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

PINKPOP_VERSION = "1.0.0"
DATA_DIR = Path("fiku/data/pinkpop")


# ── Member definitions ────────────────────────────────────────────────────────

MEMBER_SPECS = {
    "ceo": {
        "seat": 0,
        "role":    "C.E.O.",
        "models":  ["claude-opus-5-5", "claude-sonnet-4-6"],
        "default": "claude-sonnet-4-6",
        "sig":     "mente",
        "coeff":   MENTE,
        "note":    "MENTE whitepaper signature holder (φ×√2)",
        "device":  "MENTE",
    },
    "qpu": {
        "seat": 1,
        "role":    "QPU Driver",
        "backends": ["ibm_kingston", "ibm_fez"],
        "sig":     "sig2",
        "coeff":   SQRT2,
        "note":    "IBM Heron r2, 156 qubits, SamplerV2",
        "device":  "QPU",
    },
    "cpu": {
        "seat": 2,
        "role":    "CPU Simulator",
        "backends": ["AerSimulator", "StatevectorSimulator"],
        "sig":     "sig2",
        "coeff":   1.0,
        "note":    "Classical fallback, Bhattacharyya CPUP",
        "device":  "CPU",
    },
    "mck": {
        "seat": 3,
        "role":    "MCK Runner",
        "backends": ["IBM_Motorcycle_Kit"],
        "sig":     "sig2",
        "coeff":   PHI / SQRT2,
        "note":    "3-4 qubit mobile/IoT circuits",
        "device":  "MCK",
    },
    "iot": {
        "seat": 4,
        "role":    "IoT Sensor",
        "backends": ["sensor_node_v1"],
        "sig":     "sig2",
        "coeff":   1.0 / PHI,
        "note":    "Edge device CRN receipt issuer",
        "device":  "IoT",
    },
    "fiku": {
        "seat": 5,
        "role":    "FIKU Language",
        "backends": ["pairing_driver", "language_capability"],
        "sig":     "sig2",
        "coeff":   PHI,
        "note":    "65 languages, elevator/escalator pairing",
        "device":  "FIKU",
    },
    "neo": {
        "seat": 6,
        "role":    "Neo-Indicator",
        "backends": ["gemini_candy", "market_sphere"],
        "sig":     "mente",
        "coeff":   MENTE / PHI,
        "note":    "4-layer L1-L4 market signal (L3/L4 MENTE-restricted)",
        "device":  "NeoInd",
    },
}


# ── IQ Par+ scoring system ────────────────────────────────────────────────────

IQ_PAR_GRADES = {
    -2: {"label": "Eagle",        "mark": "◎◎", "cpup_min": 0.90},
    -1: {"label": "Birdie",       "mark": "◎",  "cpup_min": 0.75},
     0: {"label": "Par",          "mark": "○",  "cpup_min": 0.55},
    +1: {"label": "Bogey",        "mark": "△",  "cpup_min": 0.40},
    +2: {"label": "Double-Bogey", "mark": "✕",  "cpup_min": 0.00},
}

DEVICE_CPUP_SCALE = {
    "QPU": 1.00,   # real hardware baseline
    "CPU": 1.05,   # slight simulation advantage
    "MCK": 0.90,   # mobile reduced fidelity
    "IoT": 0.80,   # edge device further reduced
    "FIKU": 0.95,  # language-modulated
}


def score_cpup(cpup: float, device: str = "QPU") -> int:
    """Map CPUP fidelity to IQ Par+ score (-2 to +2)."""
    scaled = cpup * DEVICE_CPUP_SCALE.get(device, 1.0)
    for delta in sorted(IQ_PAR_GRADES.keys()):
        grade = IQ_PAR_GRADES[delta]
        if scaled >= grade["cpup_min"]:
            return delta
    return +2


def grade_label(delta: int) -> str:
    g = IQ_PAR_GRADES.get(delta, IQ_PAR_GRADES[+2])
    return f"{g['mark']} {g['label']} ({delta:+d})"


# ── Course definition — 18 holes ──────────────────────────────────────────────

COURSE_D1 = [
    # (hole, category, par, circuit_type, metric_key, metric_val, cpup)
    (1,  "Structural",  4, "XY-Spin", "SpinCorr", -0.1711, 0.5854),
    (2,  "Civil",       5, "XY-Spin", "SpinCorr", -0.0418, 0.6169),
    (3,  "Electrical",  4, "XY-Spin", "SpinCorr", -0.1973, 0.5194),
    (4,  "Mechanical",  5, "XY-Spin", "SpinCorr", -0.6442, 0.5641),
    (5,  "Info-Geo",    3, "XY-Spin", "SpinCorr", -0.1971, 0.9050),
    (6,  "SEO-Arch",    4, "XY-Spin", "SpinCorr", -0.4809, 0.6252),
    (7,  "Syntax",      3, "QAOA",    "MaxCut",    1.3076,  0.8864),
    (8,  "Fluid",       4, "QAOA",    "MaxCut",    1.8340,  0.6084),
    (9,  "Crypto",      5, "QAOA",    "MaxCut",    1.6104,  0.7593),
    (10, "Quantum",     4, "QAOA",    "MaxCut",    2.0088,  0.4797),
    (11, "MonteCarlo",  5, "QAOA",    "MaxCut",    1.7588,  0.6180),
    (12, "Acoustic",    3, "QAOA",    "MaxCut",    0.5908,  0.9307),
    (13, "P2P",         4, "GHZ+Bell","GHZ_F",     0.0713,  0.5535),
    (14, "Shader",      4, "GHZ+Bell","GHZ_F",     0.0752,  0.5433),
    (15, "Search-UX",   3, "GHZ+Bell","GHZ_F",     0.1543,  0.7855),
    (16, "GameTheory",  5, "GHZ+Bell","GHZ_F",     0.0703,  0.5640),
    (17, "3D-Mesh",     3, "GHZ+Bell","GHZ_F",     0.1270,  0.7809),
    (18, "Grand-Par",   5, "GHZ+Bell","GHZ_F",     0.0566,  0.3892),
]


def compute_scorecard(course: list = None, devices: list = None) -> dict:
    """Compute IQ Par+ scorecard for all devices."""
    if course is None:
        course = COURSE_D1
    if devices is None:
        devices = ["QPU", "CPU", "MCK", "IoT", "FIKU"]

    holes = []
    totals = {d: 0 for d in devices}
    total_par = 0

    for row in course:
        hole, cat, par, circuit, metric_key, metric_val, cpup_qpu = row
        total_par += par

        hole_entry = {
            "hole":     hole,
            "category": cat,
            "par":      par,
            "circuit":  circuit,
            metric_key: round(metric_val, 4),
            "scores":   {},
        }

        for dev in devices:
            cpup_scaled = cpup_qpu * DEVICE_CPUP_SCALE.get(dev, 1.0)
            delta = score_cpup(cpup_qpu, dev)
            totals[dev] += delta
            hole_entry["scores"][dev] = {
                "cpup":  round(cpup_scaled, 4),
                "delta": delta,
                "grade": grade_label(delta),
            }

        holes.append(hole_entry)

    return {
        "holes":     holes,
        "total_par": total_par,
        "totals":    totals,
        "summary": {
            dev: f"{'+' if v > 0 else ''}{v} ({'Under' if v < 0 else 'Over' if v > 0 else 'Even'} par)"
            for dev, v in totals.items()
        },
    }


# ── Pinkpop_OS session ────────────────────────────────────────────────────────

def _sha18(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:18]


class PinkpopOS:
    """
    Vehicle OS session.
    Dynamically assigns AI/QPU members on login.
    C.E.O. holds the MENTE whitepaper signature.
    """

    def __init__(
        self,
        ceo_model: str = "claude-sonnet-4-6",
        synth_root: str = "97dd13079759dcef38",
        sig_level: str = "sig2",
    ):
        self.ceo_model   = ceo_model
        self.synth_root  = synth_root
        self.sig_level   = sig_level
        self.session_id  = _sha18(f"PINKPOP:{synth_root}:{ceo_model}")
        self.booted_jst  = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        self.members     = self._boot_members()

    def _boot_members(self) -> dict:
        members = {}
        for key, spec in MEMBER_SPECS.items():
            members[key] = {
                **spec,
                "active":     True,
                "booted_jst": self.booted_jst,
                "session":    self.session_id,
            }
        members["ceo"]["active_model"] = self.ceo_model
        members["ceo"]["mente_sig"] = {
            "sig1_phi":   _sha18("YTfromXXX:" + self.synth_root),
            "sig2_sqrt2": _sha18("SonnetAPI:" + self.synth_root),
            "mente":      round(MENTE, 7),
        }
        return members

    def status(self) -> dict:
        return {
            "schema":     "PinkpopOS/1",
            "version":    PINKPOP_VERSION,
            "session_id": self.session_id,
            "booted_jst": self.booted_jst,
            "ceo_model":  self.ceo_model,
            "sig_level":  self.sig_level,
            "member_count": len(self.members),
            "members": {
                k: {
                    "seat":   v["seat"],
                    "role":   v["role"],
                    "device": v["device"],
                    "sig":    v["sig"],
                    "active": v["active"],
                }
                for k, v in self.members.items()
            },
            "iq_par_plus": compute_scorecard()["summary"],
        }

    def save(self) -> Path:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        day_tag = datetime.now(JST).strftime("%Y%m%d")
        path = DATA_DIR / f"pinkpop_session_{self.session_id[:12]}_{day_tag}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.status(), f, indent=2, ensure_ascii=False)
        return path


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Pinkpop_OS — Vehicle OS")
    parser.add_argument("--boot",      action="store_true", help="Boot OS and show status")
    parser.add_argument("--scorecard", action="store_true", help="IQ Par+ scorecard")
    parser.add_argument("--ceo",       default="claude-sonnet-4-6", help="C.E.O. model")
    parser.add_argument("--save",      action="store_true")
    args = parser.parse_args()

    if args.boot:
        os_session = PinkpopOS(ceo_model=args.ceo)
        status = os_session.status()
        print(json.dumps(status, indent=2, ensure_ascii=False))
        if args.save:
            path = os_session.save()
            print(f"\n→ saved: {path}")

    elif args.scorecard:
        sc = compute_scorecard()
        print(f"IQ Par+ Scorecard — Total PAR {sc['total_par']}")
        print(f"{'H':<4} {'Category':<14} {'PAR':<4}", end="")
        for d in ["QPU", "CPU", "MCK", "IoT", "FIKU"]:
            print(f" {d:>8}", end="")
        print()
        print("-" * 70)
        for h in sc["holes"]:
            print(f"{h['hole']:<4} {h['category']:<14} {h['par']:<4}", end="")
            for d in ["QPU", "CPU", "MCK", "IoT", "FIKU"]:
                delta = h["scores"][d]["delta"]
                print(f" {delta:>+8}", end="")
            print()
        print("-" * 70)
        print(f"{'TOTAL':<18} {sc['total_par']:<4}", end="")
        for d in ["QPU", "CPU", "MCK", "IoT", "FIKU"]:
            v = sc["totals"][d]
            print(f" {v:>+8}", end="")
        print()
        print("\nSummary:", sc["summary"])

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
