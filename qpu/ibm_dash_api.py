"""
ibm_dash_api.py — IBM-DASH-API
Chairman-level REST controller for MENTE × IBM Quantum Spin Campaign.
Routine daily spin: schedule, run, archive, receipt.

Endpoints (FastAPI):
  POST /campaign/run/{day}     → trigger Day N campaign
  GET  /campaign/status        → budget + last result summary
  GET  /receipts/{hole}        → FIKU Space-receipt/1 for hole H01-H18
  GET  /whitepaper             → generate MENTE whitepaper JSON
  GET  /crn/manifest           → list all issued CRN files
  POST /crn/issue/{device}     → issue CRN for a specific device type

Usage (standalone, no server needed):
  python qpu/ibm_dash_api.py --status
  python qpu/ibm_dash_api.py --run-day 2
  python qpu/ibm_dash_api.py --receipt h07
  python qpu/ibm_dash_api.py --whitepaper
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

JST         = timezone(timedelta(hours=9))
PHI         = 1.6180339887
SQRT2       = 1.4142135623
MENTE       = PHI * SQRT2
RESULTS_DIR = Path("qpu/results")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _now_jst() -> str:
    return datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def _load_json(path: Path) -> Optional[dict]:
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def _jst_day() -> str:
    return datetime.now(JST).strftime("%Y%m%d")


# ── Status endpoint ───────────────────────────────────────────────────────────

def api_status() -> dict:
    budget = _load_json(RESULTS_DIR / "budget.json") or {}
    ru_total    = budget.get("ru_total", 9.82)
    ru_used     = round(budget.get("ru_used", 0.0), 4)
    jobs_run    = len(budget.get("jobs", []))
    ru_remaining = round(ru_total - ru_used, 4)

    # Latest synth QPU receipt
    latest_synth = None
    for p in sorted(RESULTS_DIR.glob("synth_qpu_d*.json"), reverse=True):
        latest_synth = _load_json(p)
        break

    return {
        "api":          "IBM-DASH-API",
        "version":      "1.0.0",
        "issued_jst":   _now_jst(),
        "mente":        round(MENTE, 7),
        "budget": {
            "ru_total":     ru_total,
            "ru_used":      ru_used,
            "ru_remaining": ru_remaining,
            "jobs_run":     jobs_run,
            "jobs_remaining": int(ru_remaining / 0.03),
        },
        "last_synth_root": latest_synth.get("synth_root") if latest_synth else None,
        "last_dsig":       latest_synth.get("dsig") if latest_synth else None,
    }


# ── Run campaign endpoint ─────────────────────────────────────────────────────

def api_run_campaign(day: int, force_now: bool = True) -> dict:
    token = os.environ.get("IBM_QUANTUM_TOKEN")
    if not token:
        return {
            "error": "IBM_QUANTUM_TOKEN not set",
            "hint":  "export IBM_QUANTUM_TOKEN=<token> && python qpu/ibm_dash_api.py --run-day 2",
        }

    flag = f"--day{day}"
    cmd = [sys.executable, "qpu/synth_qpu_orchestrator.py", flag]
    if force_now:
        cmd.append("--now")

    env = {**os.environ, "IBM_QUANTUM_TOKEN": token}
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)

    return {
        "api":        "IBM-DASH-API",
        "action":     f"run_campaign_day{day}",
        "returncode": result.returncode,
        "stdout":     result.stdout[-3000:],
        "stderr":     result.stderr[-1000:] if result.returncode != 0 else None,
        "issued_jst": _now_jst(),
    }


# ── Receipt endpoint ──────────────────────────────────────────────────────────

def api_get_receipt(hole: str, day: int = 1) -> dict:
    h = hole.lstrip("hH").zfill(2)
    path = RESULTS_DIR / f"d{day}_receipt_h{h}.json"
    receipt = _load_json(path)
    if receipt is None:
        return {"error": f"Receipt not found: d{day}_receipt_h{h}.json"}
    return receipt


# ── Whitepaper endpoint ───────────────────────────────────────────────────────

def api_whitepaper() -> dict:
    from mente_whitepaper import generate_whitepaper
    return generate_whitepaper()


# ── CRN manifest endpoint ─────────────────────────────────────────────────────

def api_crn_manifest() -> dict:
    crn_dir = RESULTS_DIR / "crn"
    files   = sorted(crn_dir.glob("crn_*.json")) if crn_dir.exists() else []
    manifest = []
    for f in files:
        d = _load_json(f)
        if d:
            manifest.append({
                "file":       f.name,
                "device":     d.get("device_type"),
                "hole":       d.get("hole"),
                "day":        d.get("day"),
                "crn_root":   d.get("crn_root"),
                "issued_jst": d.get("issued_jst"),
            })
    return {
        "api":        "IBM-DASH-API",
        "sig2_layer": True,
        "sig2_note":  "CRN manifest accessible at Sig2 layer. QPU timestamps + thinking time are MENTE-restricted.",
        "action":     "crn_manifest",
        "total":      len(manifest),
        "issued_jst": _now_jst(),
        "entries":    manifest,
    }


# ── FastAPI application (optional server mode) ────────────────────────────────

def build_fastapi_app():
    try:
        from fastapi import FastAPI
        from fastapi.responses import JSONResponse
    except ImportError:
        return None

    app = FastAPI(
        title="IBM-DASH-API",
        description="MENTE × IBM Quantum Campaign Controller — Chairman Edition",
        version="1.0.0",
    )

    @app.get("/status")
    def status():
        return JSONResponse(api_status())

    @app.get("/receipts/{hole}")
    def receipts(hole: str, day: int = 1):
        return JSONResponse(api_get_receipt(hole, day))

    @app.get("/crn/manifest")
    def crn_manifest():
        return JSONResponse(api_crn_manifest())

    @app.post("/campaign/run/{day}")
    def run_campaign(day: int, now: bool = True):
        return JSONResponse(api_run_campaign(day, force_now=now))

    @app.get("/whitepaper")
    def whitepaper():
        return JSONResponse(api_whitepaper())

    return app


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="IBM-DASH-API CLI")
    parser.add_argument("--status",    action="store_true")
    parser.add_argument("--run-day",   type=int, metavar="N")
    parser.add_argument("--receipt",   type=str, metavar="H01-H18")
    parser.add_argument("--day",       type=int, default=1)
    parser.add_argument("--whitepaper",action="store_true")
    parser.add_argument("--crn-manifest", action="store_true")
    parser.add_argument("--serve",     action="store_true", help="Start FastAPI server")
    parser.add_argument("--port",      type=int, default=8765)
    args = parser.parse_args()

    if args.status:
        print(json.dumps(api_status(), indent=2, ensure_ascii=False))

    elif args.run_day:
        result = api_run_campaign(args.run_day)
        print(result.get("stdout", ""))
        if result.get("stderr"):
            print("[STDERR]", result["stderr"], file=sys.stderr)

    elif args.receipt:
        print(json.dumps(api_get_receipt(args.receipt, args.day), indent=2, ensure_ascii=False))

    elif args.whitepaper:
        print(json.dumps(api_whitepaper(), indent=2, ensure_ascii=False))

    elif args.crn_manifest:
        print(json.dumps(api_crn_manifest(), indent=2, ensure_ascii=False))

    elif args.serve:
        try:
            import uvicorn
            app = build_fastapi_app()
            if app is None:
                print("[ERROR] fastapi not installed. pip install fastapi uvicorn")
                sys.exit(1)
            uvicorn.run(app, host="0.0.0.0", port=args.port)
        except ImportError:
            print("[ERROR] uvicorn not installed. pip install fastapi uvicorn")
            sys.exit(1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
