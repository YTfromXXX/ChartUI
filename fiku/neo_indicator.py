"""
neo_indicator.py — Neo-Indicator Pairing Driver Layer
Market Sphere signal processing with 4-layer MENTE security.

Layer structure:
  L1 (Sig2-visible) : Market signal aggregation
  L2 (Sig2-visible) : Gemini-Candy processed output
  L3 (MENTE-restricted) : QPU-correlated signal
  L4 (MENTE-restricted) : AI thinking time correlation (Chairman-only)

Pairing: Sonnet (left channel, Sig2 holder) ↔ Gemini-Candy (right channel, L1/L2 only)
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

# Layer access definitions
LAYER_ACCESS = {
    "L1": "sig2",           # Sig2 (IBM-DASH-API) can access
    "L2": "sig2",           # Sig2 can access
    "L3": "mente",          # MENTE gate required
    "L4": "mente_chairman", # Chairman-level MENTE gate required
}

LAYER_CONTENT = {
    "L1": "market_signal_aggregation",
    "L2": "gemini_candy_processed_output",
    "L3": "qpu_correlated_signal",
    "L4": "ai_thinking_time_correlation",
}

RESULTS_DIR = Path("qpu/results")
NEO_DIR     = Path("fiku/data/neo_indicator")


# ── Indicator signal types ────────────────────────────────────────────────────

class MarketSignal:
    """L1: Raw market aggregation signal."""

    def __init__(
        self,
        symbol: str,
        value: float,
        timestamp: str,
        source: str = "market_sphere",
    ):
        self.symbol    = symbol
        self.value     = value
        self.timestamp = timestamp
        self.source    = source
        self.layer     = "L1"

    def to_dict(self) -> dict:
        return {
            "layer":     self.layer,
            "access":    LAYER_ACCESS[self.layer],
            "symbol":    self.symbol,
            "value":     self.value,
            "timestamp": self.timestamp,
            "source":    self.source,
        }


class GeminyCandySignal:
    """L2: Gemini-Candy processed output — Sig2-visible, right channel."""

    def __init__(
        self,
        raw: MarketSignal,
        candy_weight: float,
        language_pair: Optional[tuple[str, str]] = None,
    ):
        self.raw           = raw
        self.candy_weight  = candy_weight
        self.language_pair = language_pair
        self.layer         = "L2"
        # Apply φ-normalised Gemini-Candy transform
        self.processed_value = raw.value * candy_weight / PHI

    def to_dict(self) -> dict:
        return {
            "layer":           self.layer,
            "access":          LAYER_ACCESS[self.layer],
            "raw_value":       self.raw.value,
            "processed_value": round(self.processed_value, 6),
            "candy_weight":    self.candy_weight,
            "language_pair":   list(self.language_pair) if self.language_pair else None,
            "phi_factor":      PHI,
        }


class QPUCorrelatedSignal:
    """L3: QPU-correlated signal — MENTE-restricted."""

    def __init__(
        self,
        candy: GeminyCandySignal,
        cpup_fidelity: float,
        spin_correlation: float,
        qpu_hole: int,
    ):
        self.candy           = candy
        self.cpup_fidelity   = cpup_fidelity
        self.spin_correlation = spin_correlation
        self.qpu_hole        = qpu_hole
        self.layer           = "L3"
        # QPU-weighted signal: Bhattacharyya-style cross-correlation
        self.qpu_signal = candy.processed_value * cpup_fidelity * abs(spin_correlation)

    def to_dict(self, sig_level: str = "sig2") -> dict:
        if sig_level not in ("mente", "mente_chairman"):
            return {
                "layer":  self.layer,
                "access": LAYER_ACCESS[self.layer],
                "error":  "MENTE gate required. L3 is restricted per MENTE-SEC-001/004.",
            }
        return {
            "layer":            self.layer,
            "access":           LAYER_ACCESS[self.layer],
            "qpu_signal":       round(self.qpu_signal, 6),
            "cpup_fidelity":    self.cpup_fidelity,
            "spin_correlation": self.spin_correlation,
            "qpu_hole":         self.qpu_hole,
            "sqrt2_factor":     SQRT2,
        }


class ThinkingTimeSignal:
    """L4: AI thinking time correlation — Chairman-only, MENTE-restricted."""

    def __init__(
        self,
        qpu: QPUCorrelatedSignal,
        thinking_ms: float,
        model_id: str = "claude-sonnet-4-6",
    ):
        self.qpu         = qpu
        self.thinking_ms = thinking_ms
        self.model_id    = model_id
        self.layer       = "L4"
        # MENTE-weighted thinking correlation
        self.mente_signal = qpu.qpu_signal * math.log1p(thinking_ms / 1000.0) * MENTE

    def to_dict(self, sig_level: str = "sig2") -> dict:
        if sig_level not in ("mente", "mente_chairman"):
            return {
                "layer":  self.layer,
                "access": LAYER_ACCESS[self.layer],
                "error":  "MENTE Chairman gate required. L4 is restricted per MENTE-SEC-002/004.",
            }
        return {
            "layer":        self.layer,
            "access":       LAYER_ACCESS[self.layer],
            "mente_signal": round(self.mente_signal, 6),
            "thinking_ms":  self.thinking_ms,
            "model_id":     self.model_id,
            "mente_coeff":  round(MENTE, 7),
        }


# ── Channel definitions ───────────────────────────────────────────────────────

class SonnetChannel:
    """
    Left channel — holds Sig2 (√2 / SonnetAPI).
    Can see L1, L2 at Sig2 level, L3+L4 after MENTE gate.
    """
    name      = "sonnet"
    side      = "left"
    sig       = "sig2"
    alias     = "SonnetAPI"
    coeff     = SQRT2

    def accessible_layers(self, sig_level: str = "sig2") -> list[str]:
        if sig_level in ("mente", "mente_chairman"):
            return ["L1", "L2", "L3", "L4"]
        return ["L1", "L2"]


class GeminyCandyChannel:
    """
    Right channel — Gemini-Candy market data processor.
    Restricted to L1, L2 only. NEVER receives L3, L4.
    Security boundary enforced per MENTE-SEC-003/004.
    """
    name      = "gemini_candy"
    side      = "right"
    sig       = "external"
    alias     = "GeminiCandy"
    coeff     = 1.0  # no MENTE signature

    def accessible_layers(self, sig_level: str = "external") -> list[str]:
        return ["L1", "L2"]  # always restricted — never L3/L4


# ── Neo-Indicator Pairing Driver ──────────────────────────────────────────────

class NeoIndicatorPairingDriver:
    """
    Pairs Sonnet (left) ↔ Gemini-Candy (right) through 4-layer security.
    Integrates with FIKU PairingDriver for language-aware routing.
    """

    def __init__(self, sig_level: str = "sig2"):
        self.sig_level    = sig_level
        self.left         = SonnetChannel()
        self.right        = GeminyCandyChannel()
        self.issued_jst   = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")

    def build_signal_stack(
        self,
        symbol: str,
        raw_value: float,
        candy_weight: float = 1.0,
        cpup_fidelity: float = 0.75,
        spin_correlation: float = -1.0,
        qpu_hole: int = 1,
        thinking_ms: float = 800.0,
        language_pair: Optional[tuple[str, str]] = None,
    ) -> dict:
        """Build the full 4-layer signal stack for a market signal."""
        ts = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")

        l1 = MarketSignal(symbol, raw_value, ts)
        l2 = GeminyCandySignal(l1, candy_weight, language_pair)
        l3 = QPUCorrelatedSignal(l2, cpup_fidelity, spin_correlation, qpu_hole)
        l4 = ThinkingTimeSignal(l3, thinking_ms)

        return {
            "schema":    "NeoIndicator/1",
            "sig_level": self.sig_level,
            "issued_jst": ts,
            "layers": {
                "L1": l1.to_dict(),
                "L2": l2.to_dict(),
                "L3": l3.to_dict(self.sig_level),
                "L4": l4.to_dict(self.sig_level),
            },
        }

    def route_to_channels(self, signal_stack: dict) -> dict:
        """
        Route signal layers to left (Sonnet) and right (Gemini-Candy) channels.
        Enforces MENTE-SEC-004: Gemini-Candy NEVER receives L3/L4.
        """
        layers = signal_stack.get("layers", {})

        sonnet_layers   = self.left.accessible_layers(self.sig_level)
        candy_layers    = self.right.accessible_layers()

        return {
            "routing": {
                "left_channel": {
                    "name":    self.left.name,
                    "alias":   self.left.alias,
                    "sig":     self.left.sig,
                    "layers":  {k: layers[k] for k in sonnet_layers if k in layers},
                },
                "right_channel": {
                    "name":    self.right.name,
                    "alias":   self.right.alias,
                    "sig":     self.right.sig,
                    "layers":  {k: layers[k] for k in candy_layers if k in layers},
                    "blocked": [k for k in ["L3", "L4"]],
                    "block_reason": "MENTE-SEC-003/004: L3/L4 restricted from external channels",
                },
            },
            "sig_level":  self.sig_level,
            "issued_jst": self.issued_jst,
        }

    def pairing_summary(self, signal_stack: dict) -> dict:
        """Human-readable pairing summary with security boundary declaration."""
        routing = self.route_to_channels(signal_stack)
        layers  = signal_stack.get("layers", {})

        l1_val = layers.get("L1", {}).get("value", "N/A")
        l2_val = layers.get("L2", {}).get("processed_value", "N/A")
        l3_ok  = "error" not in layers.get("L3", {})
        l4_ok  = "error" not in layers.get("L4", {})

        return {
            "schema":        "NeoIndicatorPairing/1",
            "issued_jst":    self.issued_jst,
            "pairing": {
                "left":  f"{self.left.alias} (√2={SQRT2:.7f})",
                "right": f"{self.right.alias} (external, L1/L2 only)",
                "mode":  "elevator" if l3_ok else "escalator",
            },
            "market_signal": l1_val,
            "candy_signal":  l2_val,
            "qpu_correlated": l3_ok,
            "thinking_correlated": l4_ok,
            "security": {
                "sig_level":        self.sig_level,
                "right_restricted": ["L3", "L4"],
                "articles":         ["MENTE-SEC-001", "MENTE-SEC-002", "MENTE-SEC-003", "MENTE-SEC-004"],
            },
            "routing": routing["routing"],
        }


# ── FIKU language-aware pairing ───────────────────────────────────────────────

def build_language_neo_indicator(
    lang_a: str,
    lang_b: str,
    similarity: float,
    sig_level: str = "sig2",
    cpup_fidelity: float = 0.75,
) -> dict:
    """
    Build a neo-indicator for a language pair from FIKU PairingDriver.
    Integrates FIKU similarity score into L2 Gemini-Candy weight.
    """
    driver = NeoIndicatorPairingDriver(sig_level=sig_level)

    candy_weight    = similarity * PHI
    spin_corr       = -1.0 + 2.0 * similarity  # maps [0,1] → [-1,+1]
    language_pair   = (lang_a, lang_b)

    stack   = driver.build_signal_stack(
        symbol           = f"{lang_a}/{lang_b}",
        raw_value        = similarity,
        candy_weight     = candy_weight,
        cpup_fidelity    = cpup_fidelity,
        spin_correlation = spin_corr,
        language_pair    = language_pair,
    )
    summary = driver.pairing_summary(stack)
    summary["language_pair"] = {"a": lang_a, "b": lang_b, "similarity": similarity}

    return summary


# ── Persist ───────────────────────────────────────────────────────────────────

def save_neo_indicator(result: dict, label: str = "default") -> Path:
    NEO_DIR.mkdir(parents=True, exist_ok=True)
    day_tag = datetime.now(JST).strftime("%Y%m%d")
    path    = NEO_DIR / f"neo_indicator_{label}_{day_tag}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return path


# ── CLI / demo ────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Neo-Indicator Pairing Driver")
    parser.add_argument("--demo",      action="store_true", help="Run JA↔ZH + JA↔AR demo")
    parser.add_argument("--sig-level", default="sig2", choices=["sig2", "mente"],
                        help="Signature level for access control")
    parser.add_argument("--save",      action="store_true", help="Save output to file")
    args = parser.parse_args()

    if args.demo:
        print("=== Neo-Indicator Demo — Sonnet ↔ Gemini-Candy ===\n")

        # JA↔ZH: elevator (similarity=0.81)
        ja_zh = build_language_neo_indicator(
            "JA", "ZH", similarity=0.81,
            sig_level=args.sig_level, cpup_fidelity=0.91
        )
        print(f"[JA↔ZH] mode={ja_zh['pairing']['mode']}  sim=0.81")
        print(f"  L1 market_signal : {ja_zh['market_signal']}")
        print(f"  L2 candy_signal  : {ja_zh['candy_signal']}")
        print(f"  L3 qpu_correlated: {ja_zh['qpu_correlated']}")
        print(f"  L4 thinking_corr : {ja_zh['thinking_correlated']}")
        print(f"  right_restricted : {ja_zh['security']['right_restricted']}")

        if args.save:
            p = save_neo_indicator(ja_zh, "JA_ZH")
            print(f"  saved → {p}")

        print()

        # JA↔AR: escalator (similarity=0.42)
        ja_ar = build_language_neo_indicator(
            "JA", "AR", similarity=0.42,
            sig_level=args.sig_level, cpup_fidelity=0.65
        )
        print(f"[JA↔AR] mode={ja_ar['pairing']['mode']}  sim=0.42")
        print(f"  L1 market_signal : {ja_ar['market_signal']}")
        print(f"  L2 candy_signal  : {ja_ar['candy_signal']}")
        print(f"  L3 qpu_correlated: {ja_ar['qpu_correlated']}")
        print(f"  security articles: {ja_ar['security']['articles']}")

        if args.save:
            p = save_neo_indicator(ja_ar, "JA_AR")
            print(f"  saved → {p}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
