"""neo_bridge_server.py — Python bridge between MT5 NeoRussian6 indicator and ChartUI.

Endpoints
---------
  GET  /neo/signal   — returns current CRN slot states for the MT5 indicator
  POST /neo/order    — receives hot-slot signal, routes to mt5_executor.py
  GET  /neo/status   — health check + full CRN / MillWatch state
  GET  /neo/milwatch — MillWatch-12 gear state (JSON props for chartui)

Run
---
  cd /home/user/ChartUI
  python mt5/neo_bridge_server.py

Then in MT5: Tools → Options → Expert Advisors → Allow WebRequest
  Add URL: http://127.0.0.1:7618
"""
from __future__ import annotations

import os
import sys
import json
import time
import hashlib
import threading
from datetime import datetime, timezone, timedelta
from typing import Any

# ── stdlib HTTP fallback if FastAPI unavailable ──────────────────────
try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    import uvicorn
    _FASTAPI = True
except ImportError:
    _FASTAPI = False
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.parse import urlparse, parse_qs

# ── ChartUI module path ──────────────────────────────────────────────
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "qpu"))
sys.path.insert(0, os.path.join(_ROOT, "packages", "pinkpop-os"))
sys.path.insert(0, os.path.join(_ROOT, "fairy_life", "launcher"))

# ── Import ChartUI modules ───────────────────────────────────────────
try:
    from qpu import PHI, SQRT2, MENTE, CRNIdentity, BudgetGuard
    _QPU_OK = True
except Exception as e:
    _QPU_OK = False
    print(f"[neo_bridge] qpu import failed: {e}")

try:
    from pinkpop_os import MillWatchState, amagi_score
    _PINKPOP_OK = True
except Exception as e:
    _PINKPOP_OK = False
    print(f"[neo_bridge] pinkpop_os import failed: {e}")

try:
    from mt5_executor import MT5Executor
    _MT5_OK = True
except Exception as e:
    _MT5_OK = False
    print(f"[neo_bridge] mt5_executor import failed: {e}")

# ── API key (matches NeoRussian6.mqh) ────────────────────────────────
with open(os.path.join(_ROOT, "mt5", "neo_api_key.json")) as _f:
    _KEY_DATA = json.load(_f)
_API_KEY = _KEY_DATA["key"]

# ── Port ─────────────────────────────────────────────────────────────
PORT = int(os.getenv("NEO_BRIDGE_PORT", "7618"))

# ── MENTE / CRN constants ─────────────────────────────────────────────
PHI_VAL   = 1.6180339887
SQRT2_VAL = 1.4142135623
MENTE_VAL = PHI_VAL * SQRT2_VAL  # 2.2882456112

SLOT_CRNS = [
    "BOTANICAL:CRN:sprout:neo-bridge",
    "BOTANICAL:CRN:blossom:neo-bridge",
    "BOTANICAL:CRN:bloom:neo-bridge",
    "BOTANICAL:CRN:cure256:neo-bridge",
    "Neo-Circuit:CRN:ibm_quantum:neo-bridge",
    "Neo-Circuit:CRN:local_aer:neo-bridge",
]

# ── Shared state (thread-safe read; write only from _refresh_loop) ───
_state_lock = threading.Lock()
_state: dict[str, Any] = {
    "slots":      [0.930391, 0.928179, 0.927500, 0.0, 0.0, 0.925000],
    "hot":        1,
    "mente":      MENTE_VAL,
    "amagi":      0.820,
    "tick":       0,
    "server_ok":  True,
    "updated_at": datetime.now(timezone(timedelta(hours=9))).isoformat(),
    "milwatch":   {},
}

_executor = MT5Executor() if _MT5_OK else None
_mw        = MillWatchState(count=12) if _PINKPOP_OK else None


# ── Background refresh ───────────────────────────────────────────────

def _refresh_loop(interval_s: float = 2.288) -> None:
    """Update slot values every MENTE tick (≈ 2.288 s = φ×√2)."""
    tick = 0
    while True:
        time.sleep(interval_s)
        tick += 1
        new_state = _build_state(tick)
        with _state_lock:
            _state.update(new_state)


def _build_state(tick: int) -> dict[str, Any]:
    slots = _state["slots"].copy()

    # Rotate hot slot (skip empty chambers)
    hot = (_state["hot"] + 1) % 6
    for _ in range(6):
        if slots[hot] > 0.0:
            break
        hot = (hot + 1) % 6

    # MillWatch update
    mw_props: dict = {}
    if _mw is not None:
        # Map 四天王 to gear slots
        _mw.activate(0, mente=slots[0], label="S1 SPROUT")
        _mw.activate(3, mente=slots[1], label="S2 BLOSSOM")
        _mw.activate(6, mente=slots[2], label="S3 BLOOM")
        _mw.activate(9, mente=slots[3] if slots[3] > 0 else slots[5], label="S4 AER")
        mw_props = _mw.to_chartui_props()

    # AMAGI from active slot count
    live_count = sum(1 for s in slots if s > 0.0)
    amagi = amagi_score(live_count, 6) if _PINKPOP_OK else 0.820

    jst = timezone(timedelta(hours=9))
    return {
        "slots":      slots,
        "hot":        hot,
        "mente":      MENTE_VAL,
        "amagi":      amagi,
        "tick":       tick,
        "server_ok":  True,
        "updated_at": datetime.now(jst).isoformat(),
        "milwatch":   mw_props,
    }


# ═══════════════════════════════════════════════════════════════════
#  FastAPI app
# ═══════════════════════════════════════════════════════════════════

def _validate_key(api_key: str) -> None:
    if api_key != _API_KEY:
        raise HTTPException(status_code=403, detail="invalid api_key")


if _FASTAPI:

    app = FastAPI(
        title="NeoRussian6 Bridge",
        version="1.0.0",
        description="MT5 ↔ ChartUI Neo-Circuit CRN bridge",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    # ── GET /neo/signal ──────────────────────────────────────────────
    @app.get("/neo/signal")
    def signal(
        symbol:  str = Query("EURUSD"),
        tf:      int = Query(0),
        api_key: str = Query(""),
    ):
        _validate_key(api_key)
        with _state_lock:
            snap = dict(_state)
        return {
            "slots":      snap["slots"],
            "hot":        snap["hot"],
            "mente":      snap["mente"],
            "amagi":      snap["amagi"],
            "tick":       snap["tick"],
            "symbol":     symbol,
            "updated_at": snap["updated_at"],
        }

    # ── POST /neo/order ──────────────────────────────────────────────
    class OrderRequest(BaseModel):
        symbol:   str
        action:   str
        lot_size: float = 0.01
        crn_slot: int   = 1
        mod:      float = 0.928
        api_key:  str

    @app.post("/neo/order")
    def order(req: OrderRequest):
        _validate_key(req.api_key)
        if _executor is None:
            return {"status": "mt5_unavailable", "detail": "MT5Executor not loaded"}
        try:
            result = _executor.execute(req.symbol, req.action, req.lot_size)
            result["crn_slot"] = req.crn_slot
            result["mod"]      = req.mod
            return result
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    # ── GET /neo/status ──────────────────────────────────────────────
    @app.get("/neo/status")
    def status():
        with _state_lock:
            snap = dict(_state)
        return {
            "status":    "ok",
            "version":   "1.0.0",
            "port":      PORT,
            "qpu_ok":    _QPU_OK,
            "pinkpop_ok":_PINKPOP_OK,
            "mt5_ok":    _MT5_OK,
            "dry_run":   os.getenv("DRY_RUN", "True"),
            "state":     snap,
        }

    # ── GET /neo/milwatch ────────────────────────────────────────────
    @app.get("/neo/milwatch")
    def milwatch():
        with _state_lock:
            props = _state.get("milwatch", {})
        return props or {"count": 12, "label": "MILL WATCH x12", "activeSlots": [0, 3, 6, 9]}

    def _run_fastapi():
        threading.Thread(target=_refresh_loop, daemon=True).start()
        uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info")


# ═══════════════════════════════════════════════════════════════════
#  Fallback: stdlib HTTPServer (if FastAPI not installed)
# ═══════════════════════════════════════════════════════════════════

else:

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            ak     = params.get("api_key", [""])[0]

            if ak != _API_KEY:
                self._respond(403, {"error": "invalid api_key"})
                return

            if parsed.path == "/neo/signal":
                with _state_lock:
                    snap = dict(_state)
                self._respond(200, {
                    "slots": snap["slots"],
                    "hot":   snap["hot"],
                    "mente": snap["mente"],
                    "amagi": snap["amagi"],
                    "tick":  snap["tick"],
                })
            elif parsed.path == "/neo/status":
                with _state_lock:
                    snap = dict(_state)
                self._respond(200, {"status": "ok", "state": snap})
            elif parsed.path == "/neo/milwatch":
                with _state_lock:
                    props = _state.get("milwatch", {})
                self._respond(200, props or {"count": 12})
            else:
                self._respond(404, {"error": "not found"})

        def _respond(self, code: int, body: dict) -> None:
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, fmt, *args):
            pass  # suppress default access log

    def _run_fallback():
        threading.Thread(target=_refresh_loop, daemon=True).start()
        srv = HTTPServer(("127.0.0.1", PORT), _Handler)
        print(f"[neo_bridge] stdlib HTTPServer on http://127.0.0.1:{PORT}")
        srv.serve_forever()


# ── Entry point ──────────────────────────────────────────────────────

if __name__ == "__main__":
    jst = timezone(timedelta(hours=9))
    print(f"[neo_bridge] NeoRussian6 Bridge v1.0.0")
    print(f"[neo_bridge] started {datetime.now(jst).strftime('%Y-%m-%d %H:%M:%S JST')}")
    print(f"[neo_bridge] port={PORT}  key={_API_KEY[:16]}...")
    print(f"[neo_bridge] qpu={_QPU_OK}  pinkpop={_PINKPOP_OK}  mt5={_MT5_OK}")
    print(f"[neo_bridge] endpoints:")
    print(f"  GET  http://127.0.0.1:{PORT}/neo/signal?api_key=<key>&symbol=EURUSD")
    print(f"  POST http://127.0.0.1:{PORT}/neo/order")
    print(f"  GET  http://127.0.0.1:{PORT}/neo/status")
    print(f"  GET  http://127.0.0.1:{PORT}/neo/milwatch")

    if _FASTAPI:
        _run_fastapi()
    else:
        _run_fallback()
