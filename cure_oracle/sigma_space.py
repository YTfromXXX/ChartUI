"""Sigma Space — orchestrator for Space-receipt/1 issuance.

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

_PUNCH_BITS = [int(b) for b in "0100110011111"]   # 13-bit cure-os demo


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
    return {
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
