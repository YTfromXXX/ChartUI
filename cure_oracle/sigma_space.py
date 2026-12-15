"""Sigma Space — orchestrator for Space-receipt/1 issuance.

MENTE integration
-----------------
  metal_slot_to_mente_triangle(result)
      Converts an issue_sigma_space() result into {q, label} for check_mente().
      Sensor tiers map to triangle labels: MAGNET→A, ACCEL→B, GYRO→C,
      GRAVITY→D, ATOMIC→A (highest fidelity, treated as the seed triangle).

  check_sigma_mente(results)
      Accepts 1–4 issue_sigma_space() results and runs check_mente() on them.
      Returns a serialisable dict of the MenteCheckResult (slots, mente_total,
      mente_achieved, missing_kings).  Useful for assembling the 四天王 batch
      from several sensors before the full METAL_SLOT distribution.


Flow
----
  1. make_space_ticket(email)              — build ticket (sha72, uuid, rsi…)
  2. check_quota(sha72)                    — 1/day gate
  3. make_space_receipt(sensor_params…)    — 11-claim Keccak-256 Merkle receipt
  4. verify_with_marrakesh(punch_bits)     — QPU sanity check (ibm_marrakesh 27q)
  5. issue_with_fez(punch_bits)            — final issuance (ibm_fez 156q)
  6. record_receipt(…)                     — persist quota
  7. Return full result with METAL_SLOT URL

Backend selection
-----------------
  ibm_marrakesh (27q)  → validation pass (fast, cheap)
  ibm_fez      (156q)  → production issuance (high fidelity)

Both share the channel="ibm_quantum_platform" fix applied to qiskit_runner.
"""
from __future__ import annotations

import os
import sys
import json
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "fairy_life" / "launcher"))

import math

from cure_oracle.space_ticket import make_space_ticket, metal_slot_url
from cure_oracle.space_receipt_gate import check_quota, record_receipt
from cure_oracle.space_sensor import (
    make_space_receipt,
    synthetic_telemetry_segment,
    compute_cal_sig,
    SPACE_RECEIPT_VERSION,
)


# ── default sensor params for sigma space ────────────────────────────────────

_DEFAULT_SENSOR = {
    "sensor_id":        "sig2-atomic-clock-SN00001",
    "cross_cal_q":      0.80,       # → φ.618 (excellent)
    "thermal_noise_db": -122.0,     # → ε.001 (cryogenic)
    "integration_s":    60.0,
    "orbit_id":         "NORAD-00000/TLE-2026-12-14T00:00:00Z/orbit-0001",
    "ground_station":   "Sig2-GS-01",
}

# ── 四天王 q-band presets ──────────────────────────────────────────────────────
# cross_cal_q must fall in the backend band to obtain the target slot:
#   S1 多聞天  q ∈ [0.50, 0.75)  ibm_sherbrooke  φ.618
#   S2 増長天  q ∈ [0.00, 0.25)  ibm_brisbane    √.414
#   S3 持国天  q ∈ [0.25, 0.50)  ibm_kyoto       π.785
#   S4 広目天  q ∈ [0.75, 1.00]  ibm_marrakesh   π.785
FOUR_KINGS_SENSORS: dict[str, dict] = {
    "S1": {
        "sensor_id":        "sig2-magnet-SN001",
        "cross_cal_q":      0.62,    # 多聞天  q ∈ [0.50, 0.75)
        "thermal_noise_db": -105.0,
        "integration_s":    60.0,
        "orbit_id":         "NORAD-00000/TLE-2026-12-14T00:00:00Z/orbit-0001",
        "ground_station":   "Sig2-GS-01",
    },
    "S2": {
        "sensor_id":        "sig2-accel-SN001",
        "cross_cal_q":      0.18,    # 増長天  q ∈ [0.00, 0.25)
        "thermal_noise_db": -102.0,
        "integration_s":    60.0,
        "orbit_id":         "NORAD-00000/TLE-2026-12-14T00:00:00Z/orbit-0001",
        "ground_station":   "Sig2-GS-01",
    },
    "S3": {
        "sensor_id":        "sig2-gyro-SN001",
        "cross_cal_q":      0.38,    # 持国天  q ∈ [0.25, 0.50)
        "thermal_noise_db": -98.0,
        "integration_s":    60.0,
        "orbit_id":         "NORAD-00000/TLE-2026-12-14T00:00:00Z/orbit-0001",
        "ground_station":   "Sig2-GS-01",
    },
    "S4": {
        "sensor_id":        "sig2-gravity-SN001",
        "cross_cal_q":      0.82,    # 広目天  q ∈ [0.75, 1.00]
        "thermal_noise_db": -115.0,
        "integration_s":    60.0,
        "orbit_id":         "NORAD-00000/TLE-2026-12-14T00:00:00Z/orbit-0001",
        "ground_station":   "Sig2-GS-01",
    },
}

_PUNCH_BITS = [int(b) for b in "0100110011111"]   # 13-bit cure-os demo


# Sensor name → triangle label (A/B/C/D) for the 四天王 Mente batch.
# ATOMIC is the highest-fidelity tier and seeds the A (S1 多聞天) slot.
_SENSOR_LABEL: dict[str, str] = {
    "MAGNET":  "A",
    "ACCEL":   "B",
    "GYRO":    "C",
    "GRAVITY": "D",
    "ATOMIC":  "A",
}

_MENTE_CONST = 1.618 * math.sqrt(2)   # φ×√2 ≈ 2.2882


def metal_slot_to_mente_triangle(result: dict) -> dict:
    """Convert an issue_sigma_space() result into a {q, label} triangle dict.

    ``cross_cal_score = cross_cal_q × sensor_pts × MENTE_CONST``
    so we recover  q = score / (pts × MENTE_CONST)  to stay in [0, 1].

    Parameters
    ----------
    result : dict returned by issue_sigma_space()

    Returns
    -------
    {"q": float, "label": str}  ready for check_mente()
    """
    sensor = result.get("sensor", {})
    score  = float(sensor.get("score", 0.0))
    pts    = int(sensor.get("pts", 1))
    name   = str(sensor.get("name", "ATOMIC")).upper()

    q     = round(score / (pts * _MENTE_CONST), 6) if pts else 0.0
    q     = max(0.0, min(1.0, q))
    label = _SENSOR_LABEL.get(name, "A")

    return {"q": q, "label": label}


def check_sigma_mente(results: list[dict]) -> dict:
    """Run check_mente() across 1–4 issue_sigma_space() results.

    Assembles the 四天王 Mente batch and returns a serialisable dict.

    Parameters
    ----------
    results : list of dicts returned by issue_sigma_space()

    Returns
    -------
    {
        "slots":          list of slot dicts,
        "mente_total":    float,
        "mente_achieved": bool,
        "mente_const":    float,
        "missing_kings":  list[str],
    }
    """
    from cure_oracle.mente import check_mente

    triangles = [metal_slot_to_mente_triangle(r) for r in results if r.get("ok")]
    if not triangles:
        return {
            "slots":          [],
            "mente_total":    0.0,
            "mente_achieved": False,
            "mente_const":    round(_MENTE_CONST, 6),
            "missing_kings":  ["S1", "S2", "S3", "S4"],
        }

    check = check_mente(triangles)
    return {
        "slots": [
            {
                "label": sl.label,
                "slot":  sl.slot,
                "king":  sl.king,
                "sig":   sl.sig,
                "mente": sl.mente,
                "shape": sl.shape,
            }
            for sl in check.slots
        ],
        "mente_total":    check.mente_total,
        "mente_achieved": check.mente_achieved,
        "mente_const":    check.mente_const,
        "missing_kings":  check.missing_kings,
    }


def _run_qpu(backend_name: str, shots: int = 512) -> dict:
    """Run cure-os circuit on the specified IBM backend."""
    token = os.environ.get("IBM_QUANTUM_TOKEN", "").strip()
    if not token:
        raise EnvironmentError("IBM_QUANTUM_TOKEN not set")

    from qiskit_runner import run_cure_os

    orig = os.environ.get("IBM_QUANTUM_BACKEND", "")
    try:
        os.environ["IBM_QUANTUM_BACKEND"] = backend_name
        result = run_cure_os(_PUNCH_BITS, shots=shots, backend_name=backend_name)
    finally:
        os.environ["IBM_QUANTUM_BACKEND"] = orig
    return result


def issue_sigma_space(
    email: str,
    *,
    sensor_params: dict | None = None,
    shots_verify:  int = 256,
    shots_issue:   int = 512,
    skip_qpu:      bool = False,
) -> dict:
    """Issue a Space-receipt/1 Sigma Space receipt for an email address.

    Parameters
    ----------
    email          : subscriber's email address
    sensor_params  : override default sensor parameters (optional)
    shots_verify   : shots for marrakesh validation pass
    shots_issue    : shots for fez issuance pass
    skip_qpu       : use local statevector fallback (no IBM token needed)

    Returns
    -------
    Full result dict including ticket, receipt, METAL_SLOT URL, QPU results.
    """
    sp = {**_DEFAULT_SENSOR, **(sensor_params or {})}
    now = datetime.now(timezone.utc)

    # ── 1. ticket ─────────────────────────────────────────────────────────────
    ticket = make_space_ticket(email, issued_at=now)
    sha72  = ticket["sha72"]

    # ── 2. quota check ────────────────────────────────────────────────────────
    quota = check_quota(sha72)
    if not quota["available"]:
        return {
            "ok":          False,
            "reason":      "daily_quota_exceeded",
            "quota":       quota,
            "ticket":      ticket,
        }

    # ── 3. Merkle receipt ─────────────────────────────────────────────────────
    tel_seg  = synthetic_telemetry_segment(sensor_type=sp["sensor_id"])
    cal_file = json.dumps(sp, sort_keys=True).encode()

    receipt = make_space_receipt(
        measured_at       = now.isoformat(),
        sensor_id         = sp["sensor_id"],
        cross_cal_q       = sp["cross_cal_q"],
        thermal_noise_db  = sp["thermal_noise_db"],
        integration_s     = sp["integration_s"],
        telemetry_segment = tel_seg,
        calibration_file  = cal_file,
        orbit_id          = sp["orbit_id"],
        ground_station    = sp["ground_station"],
    )

    cal_sig    = receipt["cal_sig"]
    metal_slot = metal_slot_url(cal_sig)
    merkle_root = receipt["merkle"]["root"]

    # ── 4 & 5. QPU passes ────────────────────────────────────────────────────
    qpu_verify = qpu_issue = None
    backend_used = "local_statevector"

    if not skip_qpu and os.environ.get("IBM_QUANTUM_TOKEN", "").strip():
        try:
            qpu_verify   = _run_qpu("ibm_marrakesh", shots=shots_verify)
            backend_used = "ibm_marrakesh→ibm_fez"
            qpu_issue    = _run_qpu("ibm_fez",        shots=shots_issue)
        except Exception as exc:
            backend_used = f"local_fallback:{exc}"

    # ── 6. persist receipt ────────────────────────────────────────────────────
    gate = record_receipt(
        sha72       = sha72,
        ticket_id   = ticket["ticket_id"],
        merkle_root = merkle_root,
        cal_sig     = cal_sig,
        metal_slot  = metal_slot,
        backend     = backend_used,
    )

    # ── 7. result ─────────────────────────────────────────────────────────────
    partial = {
        "ok":          True,
        "version":     SPACE_RECEIPT_VERSION,
        "metal_slot":  metal_slot,
        "cal_sig":     cal_sig,
        "ticket":      ticket,
        "gate":        gate,
        "merkle": {
            "root":    merkle_root,
            "claims":  receipt["merkle"]["claims"],
            "proof":   receipt["proof"],
        },
        "qpu_verify":  qpu_verify,
        "qpu_issue":   qpu_issue,
        "backend":     backend_used,
        "sensor":      {
            "name":   receipt["sensor_name"],
            "pts":    receipt["sensor_pts"],
            "theta":  receipt["theta_disp"],
            "eps":    receipt["thermal_noise_db"],
            "score":  receipt["cross_cal_score"],
        },
    }

    # ── 8. single-slot Mente check ────────────────────────────────────────────
    partial["mente"] = check_sigma_mente([partial])
    return partial


def issue_four_kings(
    emails: list[str],
    *,
    sensor_overrides: dict[str, dict] | None = None,
    shots_verify: int = 256,
    shots_issue:  int = 512,
    skip_qpu:     bool = False,
) -> dict:
    """Issue Space-receipt/1 for all four 四天王 slots and run check_sigma_mente().

    Parameters
    ----------
    emails           : exactly 4 email addresses [S1, S2, S3, S4]
    sensor_overrides : per-slot overrides keyed by S1/S2/S3/S4
    shots_verify     : shots for marrakesh validation pass
    shots_issue      : shots for fez issuance pass
    skip_qpu         : use local statevector fallback

    Returns
    -------
    {
        "receipts": {S1: result, S2: result, S3: result, S4: result},
        "mente":    check_sigma_mente() result,
    }
    """
    if len(emails) != 4:
        raise ValueError("exactly 4 emails required (one per 四天王 slot)")

    slots   = ["S1", "S2", "S3", "S4"]
    results = {}

    for slot, email in zip(slots, emails):
        sp = {**FOUR_KINGS_SENSORS[slot], **(sensor_overrides or {}).get(slot, {})}
        results[slot] = issue_sigma_space(
            email,
            sensor_params = sp,
            shots_verify  = shots_verify,
            shots_issue   = shots_issue,
            skip_qpu      = skip_qpu,
        )

    mente = check_sigma_mente(list(results.values()))
    return {"receipts": results, "mente": mente}


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Issue a Sigma Space receipt")
    parser.add_argument("email", help="subscriber email address")
    parser.add_argument("--skip-qpu", action="store_true", help="use local statevector")
    parser.add_argument("--shots-verify", type=int, default=256)
    parser.add_argument("--shots-issue",  type=int, default=512)
    args = parser.parse_args()

    result = issue_sigma_space(
        args.email,
        skip_qpu      = args.skip_qpu,
        shots_verify  = args.shots_verify,
        shots_issue   = args.shots_issue,
    )
    # omit verbose Merkle proof from CLI output
    out = {k: v for k, v in result.items() if k not in ("merkle",)}
    print(json.dumps(out, indent=2, default=str))
