"""
FairyLife_OS — Cure Bridge  (420q edition)
Aggregates cure-api (:8700) + GTA bridge (:7331) + Genshin proxy (:7332)
into a single lightweight HTTP endpoint at :7333.

420q PopKivy-OS pipeline:
  Cure-BMI (256q) → per-FIKU auth_sign
  a_popkivy_os (256q) 4D量子ウォーク × b_popkivy_os (164q) 4chシグマ
  → popkivy_mod → MENTE第4層

Endpoints:
  GET /state        全状態スナップショット
  GET /mente        MENTE 4-layer スコア (420q popkivy_mod込み)
  GET /bmi          Cure-BMI バンド情報
  GET /420q         420q PopKivy-OS 詳細結果
  GET /fiku/<id>    FIKU IDカード (soul_mark / tier / bmi_profile)
  GET /oracle       Cure-API oracle予測
  GET /health       ヘルスチェック
"""

from __future__ import annotations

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

# ibm_marrakesh パンチカード (FIKU-0 デフォルト)
_DEFAULT_PUNCH_BITS = [int(b) for b in "0100110011111"]
_DEFAULT_FIKU_ID    = "FIKU-0"

_state: dict[str, Any] = {
    "gta":          {},
    "genshin":      {},
    "bmi":          {},
    "oracle":       {},
    "mente":        {},
    "popkivy_420q": {},
    "fiku":         {},
    "ts":           0,
}


# ── BMI demo receipt (no EEG hardware → synthetic) ───────────────────────────
def _bmi_demo() -> dict:
    try:
        from cure_oracle.bmi import make_demo_receipt  # type: ignore
        receipt = make_demo_receipt()
        claims  = receipt.get("claims", [])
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


# ── 420q PopKivy pipeline ─────────────────────────────────────────────────────
def _run_420q(
    mente_3layer: float,
    auth_sign:    list[float],
    soul_mark:    str,
    punch_bits:   list[int],
) -> dict:
    """
    a_popkivy (256q) + b_popkivy (164q) = 420q を実行し popkivy_mod を返す。
    失敗時は安全なデフォルト値 (mod=1.0) にフォールバック。
    """
    try:
        from b_popkivy_os import run_420q
        result = run_420q(
            punch_bits   = punch_bits,
            mente_3layer = mente_3layer,
            auth_sign    = auth_sign,
            soul_mark    = soul_mark,
        )
        return result
    except Exception as e:
        return {
            "popkivy_mod":        1.0,
            "error":              str(e),
            "total_qubit_config": "420q (fallback)",
        }


def _load_fiku(fiku_id: str) -> dict:
    """FIKU IDカードを取得。未登録の場合は空辞書。"""
    try:
        from fiku_identity import export_identity_card
        return export_identity_card(fiku_id) or {}
    except Exception:
        return {}


def _get_auth_sign(fiku_id: str, bmi: dict) -> list[float]:
    """
    per-FIKU VQCプロファイルから auth_sign を取得。
    未キャリブレーション時は cure_os でオンザフライ生成。
    """
    try:
        from fiku_identity import get_vqc_profile, get_identity
        profile = get_vqc_profile(fiku_id)
        if profile and profile.get("auth_sign"):
            return profile["auth_sign"]
        # プロファイル未設定 → 一時生成 (保存はしない)
        from cure_os import vqc_profile
        entry = get_identity(fiku_id)
        sm = entry["soul_mark"] if entry else ""
        result = vqc_profile(fiku_id=fiku_id, soul_mark=sm)
        return result["auth_sign"]
    except Exception:
        return [0.18, -0.23, -0.16, -0.02, -0.47, -0.61]  # cure_os デフォルト


def _get_soul_mark(fiku_id: str) -> str:
    try:
        from fiku_identity import get_identity
        entry = get_identity(fiku_id)
        return entry["soul_mark"] if entry else ""
    except Exception:
        return ""


# ── リフレッシュループ ────────────────────────────────────────────────────────
def _refresh_loop(
    interval:   float     = 5.0,
    fiku_id:    str       = _DEFAULT_FIKU_ID,
    punch_bits: list[int] = _DEFAULT_PUNCH_BITS,
) -> None:
    while True:
        gta    = _fetch(f"{GTA_BRIDGE_URL}/state") or {}
        gs_raw = _fetch(f"{GENSHIN_URL}/resin") or {}
        oracle = _fetch(f"{CURE_API_URL}/oracle/predict/BTCUSD") or {}

        genshin = {
            "resin":     gs_raw.get("current_resin", 0),
            "max_resin": gs_raw.get("max_resin", 160),
        }

        bmi = _bmi_demo()

        # ── 3-layer MENTE (ベース計算) ──────────────────────────────────────
        mente_3layer_result = calc_mente(gta=gta, genshin=genshin, bmi=bmi)
        m3 = mente_3layer_result["value_3layer"]

        # ── 420q PopKivy pipeline ───────────────────────────────────────────
        auth_sign  = _get_auth_sign(fiku_id, bmi)
        soul_mark  = _get_soul_mark(fiku_id)
        q420_result = _run_420q(m3, auth_sign, soul_mark, punch_bits)

        # ── 4-layer MENTE (420q popkivy_mod 込み) ──────────────────────────
        mente = calc_mente(
            gta=gta,
            genshin=genshin,
            bmi=bmi,
            popkivy=q420_result,   # popkivy_mod を直接渡す
        )

        fiku_card = _load_fiku(fiku_id)

        _state.update(
            gta          = gta,
            genshin      = genshin,
            bmi          = bmi,
            oracle       = oracle,
            mente        = mente,
            popkivy_420q = q420_result,
            fiku         = fiku_card,
            ts           = int(time.time() * 1000),
        )
        time.sleep(interval)


# ── Tiny HTTP server ──────────────────────────────────────────────────────────
class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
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
        elif path == "/420q":
            self._send_json(_state["popkivy_420q"])
        elif path.startswith("/fiku/"):
            fiku_id = path[6:]  # "/fiku/FIKU-0" → "FIKU-0"
            if fiku_id == _state.get("fiku", {}).get("fiku_id"):
                self._send_json(_state["fiku"])
            else:
                # オンデマンドで取得
                card = _load_fiku(fiku_id)
                if card:
                    self._send_json(card)
                else:
                    self._send_json({"error": f"FIKU '{fiku_id}' not found"}, 404)
        elif path == "/fiku":
            self._send_json(_state["fiku"])
        elif path == "/oracle":
            self._send_json(_state["oracle"])
        elif path == "/health":
            self._send_json({
                "ok":           True,
                "port":         BRIDGE_PORT,
                "420q":         bool(_state["popkivy_420q"]),
                "fiku_active":  _state["fiku"].get("fiku_id", None),
                "mente_tier":   _state["mente"].get("tier", "unknown"),
            })
        else:
            self._send_json({"error": "not found"}, 404)


def start(
    port:       int       = BRIDGE_PORT,
    fiku_id:    str       = _DEFAULT_FIKU_ID,
    punch_bits: list[int] = _DEFAULT_PUNCH_BITS,
) -> None:
    Thread(
        target=_refresh_loop,
        kwargs={"fiku_id": fiku_id, "punch_bits": punch_bits},
        daemon=True,
    ).start()
    server = HTTPServer(("127.0.0.1", port), _Handler)
    print(f"[cure-bridge] 420q edition — http://127.0.0.1:{port}")
    print(f"  FIKU: {fiku_id}  punch_bits: {''.join(str(b) for b in punch_bits)}")
    server.serve_forever()


if __name__ == "__main__":
    start()
