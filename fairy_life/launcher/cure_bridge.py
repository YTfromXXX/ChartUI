"""
FairyLife_OS — Cure Bridge
Aggregates cure-api (:8700) + GTA bridge (:7331) + Genshin proxy (:7332)
into a single lightweight HTTP endpoint at :7333.

Also reads Cure-BMI receipt from cure_oracle.bmi (no network — pure Python).
"""

from __future__ import annotations

import asyncio
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

from mente_session import calc_mente

# ── Service addresses ─────────────────────────────────────────────────────────
CURE_API_URL   = "http://localhost:8700"
GTA_BRIDGE_URL = "http://localhost:7331"
GENSHIN_URL    = "http://localhost:7332"
BRIDGE_PORT    = 7333

_state: dict[str, Any] = {
    "gta":     {},
    "genshin": {},
    "bmi":     {},
    "oracle":  {},
    "mente":   {},
    "ts":      0,
}


# ── BMI demo receipt (no EEG hardware → synthetic) ───────────────────────────
def _bmi_demo() -> dict:
    try:
        from cure_oracle.bmi import make_demo_receipt  # type: ignore
        receipt = make_demo_receipt()
        # Pull top-level band sig from first claim
        claims = receipt.get("claims", [])
        band_sig = claims[0].get("value", "ALPHA-π.785-ε.010") if claims else "ALPHA-π.785-ε.010"
        band = band_sig.split("-")[0]
        return {"band": band, "sig": band_sig, "receipt": receipt}
    except ImportError:
        return {"band": "ALPHA", "sig": "ALPHA-π.785-ε.010", "receipt": None}


def _fetch(url: str, timeout: float = 1.5) -> dict | None:
    try:
        with urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except (URLError, Exception):
        return None


def _refresh_loop(interval: float = 5.0) -> None:
    while True:
        gta    = _fetch(f"{GTA_BRIDGE_URL}/state") or {}
        gs_raw = _fetch(f"{GENSHIN_URL}/resin") or {}
        oracle = _fetch(f"{CURE_API_URL}/oracle/predict/BTCUSD") or {}

        genshin = {
            "resin":     gs_raw.get("current_resin", 0),
            "max_resin": gs_raw.get("max_resin", 160),
        }

        bmi = _bmi_demo()

        mente = calc_mente(
            gta=gta,
            genshin=genshin,
            bmi=bmi,
        )

        _state.update(
            gta=gta,
            genshin=genshin,
            bmi=bmi,
            oracle=oracle,
            mente=mente,
            ts=int(time.time() * 1000),
        )
        time.sleep(interval)


# ── Tiny HTTP server ──────────────────────────────────────────────────────────
class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence access log
        pass

    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/state":
            self._send_json(_state)
        elif path == "/mente":
            self._send_json(_state["mente"])
        elif path == "/bmi":
            self._send_json(_state["bmi"])
        elif path == "/oracle":
            self._send_json(_state["oracle"])
        elif path == "/health":
            self._send_json({"ok": True, "port": BRIDGE_PORT})
        else:
            self._send_json({"error": "not found"}, 404)


def start(port: int = BRIDGE_PORT) -> None:
    # Start refresh loop in background
    Thread(target=_refresh_loop, daemon=True).start()
    # Start HTTP server
    server = HTTPServer(("127.0.0.1", port), _Handler)
    print(f"[cure-bridge] listening on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    start()
