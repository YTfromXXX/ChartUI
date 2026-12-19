"""
mente_api.py — MENTE-API Security Layer
Separates Sig2 (IBM-DASH-API) from MENTE (Sig1×Sig2) restricted access.

Security Architecture:
  Sig1 (φ, YTfromXXX)   = Chairman signature
  Sig2 (√2, SonnetAPI)  = IBM-DASH-API management layer
  MENTE = Sig1 × Sig2   = Full access gate

Security Articles:
  Art.1 — QPU Timestamp Log Isolation
  Art.2 — AI Model Thinking Time Isolation
  Art.3 — Anti-Replication Clause (外部API鍵認証による複製禁止)
  Art.4 — Neo-Indicator Layer Protocol (4層分離)
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Optional

PHI   = 1.6180339887
SQRT2 = 1.4142135623
MENTE = PHI * SQRT2
JST   = timezone(timedelta(hours=9))

MENTE_API_VERSION = "1.0.0"
RESULTS_DIR = Path("qpu/results")

# Known fake/malicious endpoint patterns (from Market Sphere threat analysis)
_BLOCKED_ENDPOINT_PATTERNS = [
    "v1beta/interactions",       # fake Gemini endpoint (Ms-コマンドレター)
    "gemini-4-hydrogen",         # non-existent model
    "Api-Revision: 2026-05-20",  # fake header pattern
]


class SigLevel(Enum):
    SIG2  = "sig2"    # IBM-DASH-API layer: √2 (SonnetAPI)
    MENTE = "mente"   # Full dual-signature: φ × √2


class ResourceType(Enum):
    CRN_MANIFEST       = "crn_manifest"       # Sig2 OK
    CAMPAIGN_STATUS    = "campaign_status"    # Sig2 OK
    WHITEPAPER_SUMMARY = "whitepaper_summary" # Sig2 OK
    NEO_INDICATOR_L1   = "neo_indicator_l1"   # Sig2 OK
    NEO_INDICATOR_L2   = "neo_indicator_l2"   # Sig2 OK
    QPU_TIMESTAMPS     = "qpu_timestamps"     # MENTE only ★
    AI_THINKING_TIME   = "ai_thinking_time"   # MENTE only ★
    NEO_INDICATOR_L3   = "neo_indicator_l3"   # MENTE only ★
    NEO_INDICATOR_L4   = "neo_indicator_l4"   # MENTE only (Chairman) ★
    CHAIRMAN_HASH      = "chairman_hash"      # MENTE only ★


# Access control table
_ACCESS_TABLE: dict[ResourceType, SigLevel] = {
    ResourceType.CRN_MANIFEST:       SigLevel.SIG2,
    ResourceType.CAMPAIGN_STATUS:    SigLevel.SIG2,
    ResourceType.WHITEPAPER_SUMMARY: SigLevel.SIG2,
    ResourceType.NEO_INDICATOR_L1:   SigLevel.SIG2,
    ResourceType.NEO_INDICATOR_L2:   SigLevel.SIG2,
    ResourceType.QPU_TIMESTAMPS:     SigLevel.MENTE,
    ResourceType.AI_THINKING_TIME:   SigLevel.MENTE,
    ResourceType.NEO_INDICATOR_L3:   SigLevel.MENTE,
    ResourceType.NEO_INDICATOR_L4:   SigLevel.MENTE,
    ResourceType.CHAIRMAN_HASH:      SigLevel.MENTE,
}


# ── Security Articles ─────────────────────────────────────────────────────────

SECURITY_ARTICLES = {
    "version":    MENTE_API_VERSION,
    "issued_jst": None,  # filled at runtime
    "articles": [
        {
            "id":    "MENTE-SEC-001",
            "title": "QPU Timestamp Log Isolation",
            "ja":    "QPUテストのタイムスタンプログ隔離",
            "text": (
                "QPU test timestamp logs—including job IDs, measurement datetimes, "
                "shot-level timing, and backend latency—are classified as MENTE-restricted. "
                "They SHALL NOT be accessible via Sig2 (IBM-DASH-API) alone. "
                "Only a combined Sig1 (φ) × Sig2 (√2) = MENTE gate authorises retrieval. "
                "External API key validation (e.g. Gemini-flash, third-party services) "
                "MUST NOT trigger QPU timestamp queries or exports."
            ),
            "access_level": "MENTE",
            "resource":     "qpu_timestamps",
        },
        {
            "id":    "MENTE-SEC-002",
            "title": "AI Model Thinking Time Isolation",
            "ja":    "AIモデルのthinking time情報隔離",
            "text": (
                "AI model inference timing metadata—including thinking time, "
                "latency per token, and stream timing—are classified as MENTE-restricted. "
                "These signals, if exposed to external systems, could be used to reconstruct "
                "the temporal signature of MENTE dual-signature operations. "
                "They SHALL NOT be searchable, queryable, or exportable from the Sig2 layer. "
                "The IBM-DASH-API (Sig2) endpoint MUST NOT relay thinking-time metadata "
                "to any downstream caller including market data connectors."
            ),
            "access_level": "MENTE",
            "resource":     "ai_thinking_time",
        },
        {
            "id":    "MENTE-SEC-003",
            "title": "Anti-Replication Clause",
            "ja":    "外部API鍵認証による複製禁止条項",
            "text": (
                "CRN receipt data, QPU timestamp logs, and AI thinking time metadata "
                "SHALL NOT be replicated or exported by way of external API key "
                "authenticity checks. Specifically, any request originating from "
                "or authenticated by a third-party API key (including but not limited to "
                "Gemini-flash-api, Gemini-Candy external connectors) is blocked from "
                "triggering bulk receipt exports or timestamp queries. "
                "Known fake/malicious patterns that MUST be rejected: "
                "'v1beta/interactions' (non-existent endpoint), "
                "'gemini-4-hydrogen' (non-existent model), "
                "AI impersonation letters signed by 'newly created models'. "
                "These patterns indicate Market Sphere threat actor activity."
            ),
            "access_level": "SIG2_ENFORCE",
            "blocked_patterns": _BLOCKED_ENDPOINT_PATTERNS,
        },
        {
            "id":    "MENTE-SEC-004",
            "title": "Neo-Indicator Layer Protocol",
            "ja":    "neoインジケーター4層セキュリティプロトコル",
            "text": (
                "The Neo-Indicator operates on a 4-layer access hierarchy: "
                "L1 (Market aggregation, Sig2-visible), "
                "L2 (Gemini-Candy processed output, Sig2-visible), "
                "L3 (QPU-correlated signal, MENTE-restricted), "
                "L4 (AI thinking time correlation, Chairman-only, MENTE-restricted). "
                "The pairing driver (Sonnet ↔ Gemini-Candy) MUST enforce this boundary: "
                "the Gemini-Candy right channel receives only L1/L2 data. "
                "L3 and L4 data are exclusively routed to the Sonnet left channel "
                "after MENTE gate verification."
            ),
            "access_level": "MENTE",
            "layers": {
                "L1": {"access": "sig2", "content": "market_signal_aggregation"},
                "L2": {"access": "sig2", "content": "gemini_candy_processed_output"},
                "L3": {"access": "mente", "content": "qpu_correlated_signal"},
                "L4": {"access": "mente_chairman", "content": "thinking_time_correlation"},
            },
        },
    ],
}


# ── Access control gate ───────────────────────────────────────────────────────

def verify_access(
    resource: ResourceType,
    caller_sig: SigLevel,
) -> dict:
    """Check if the caller's signature level grants access to a resource."""
    required = _ACCESS_TABLE.get(resource, SigLevel.MENTE)

    if caller_sig == SigLevel.MENTE:
        allowed = True
    elif caller_sig == SigLevel.SIG2:
        allowed = required == SigLevel.SIG2
    else:
        allowed = False

    return {
        "resource":    resource.value,
        "required":    required.value,
        "caller_sig":  caller_sig.value,
        "allowed":     allowed,
        "denied_reason": (
            None if allowed else
            f"{resource.value} requires MENTE (Sig1×Sig2). "
            "Sig2 alone is insufficient. "
            "QPU timestamp logs and AI thinking time are MENTE-restricted per MENTE-SEC-001/002."
        ),
    }


def check_endpoint_threat(endpoint: str, model: str = "", header: str = "") -> dict:
    """Detect known fake/malicious Market Sphere endpoint patterns."""
    threats = []
    combined = f"{endpoint} {model} {header}".lower()
    for pattern in _BLOCKED_ENDPOINT_PATTERNS:
        if pattern.lower() in combined:
            threats.append(pattern)

    return {
        "endpoint": endpoint,
        "is_threat": len(threats) > 0,
        "matched_patterns": threats,
        "action": "BLOCK" if threats else "ALLOW",
        "note": (
            "Known Market Sphere threat pattern detected. "
            "This endpoint/model does not exist in the official Gemini API. "
            "Likely AI impersonation attempt (Ms-コマンドレター pattern)."
            if threats else "OK"
        ),
    }


# ── MENTE gate ────────────────────────────────────────────────────────────────

def _sha18(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:18]


def mente_gate(sig1_token: str, sig2_token: str, synth_root: str) -> dict:
    """
    Verify the MENTE dual-signature gate.
    sig1_token = "YTfromXXX" key material
    sig2_token = "SonnetAPI" key material
    Returns granted=True only when both signatures are correct.
    """
    expected_sig1 = _sha18("YTfromXXX:" + synth_root)
    expected_sig2 = _sha18("SonnetAPI:" + synth_root)

    sig1_ok = hashlib.compare_digest(
        _sha18(sig1_token + ":" + synth_root), expected_sig1
    ) if sig1_token == "YTfromXXX" else False
    sig2_ok = hashlib.compare_digest(
        _sha18(sig2_token + ":" + synth_root), expected_sig2
    ) if sig2_token == "SonnetAPI" else False

    granted = sig1_ok and sig2_ok
    return {
        "gate":       "MENTE",
        "granted":    granted,
        "sig1_valid": sig1_ok,
        "sig2_valid": sig2_ok,
        "sig_level":  SigLevel.MENTE.value if granted else SigLevel.SIG2.value,
        "checked_jst": datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
    }


# ── Security articles export ──────────────────────────────────────────────────

def get_security_articles() -> dict:
    articles = dict(SECURITY_ARTICLES)
    articles["issued_jst"] = datetime.now(JST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    articles["sig2_accessible"] = [
        r.value for r, lvl in _ACCESS_TABLE.items() if lvl == SigLevel.SIG2
    ]
    articles["mente_restricted"] = [
        r.value for r, lvl in _ACCESS_TABLE.items() if lvl == SigLevel.MENTE
    ]
    return articles


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    import argparse, sys
    parser = argparse.ArgumentParser(description="MENTE-API Security Layer")
    parser.add_argument("--articles",   action="store_true", help="Print security articles")
    parser.add_argument("--check-access", type=str, metavar="RESOURCE",
                        help="Check if sig2 can access resource (e.g. qpu_timestamps)")
    parser.add_argument("--check-endpoint", type=str, metavar="URL",
                        help="Check if an endpoint matches threat patterns")
    args = parser.parse_args()

    if args.articles:
        print(json.dumps(get_security_articles(), indent=2, ensure_ascii=False))

    elif args.check_access:
        try:
            rt = ResourceType(args.check_access)
        except ValueError:
            print(f"[ERROR] Unknown resource: {args.check_access}")
            print("Valid:", [r.value for r in ResourceType])
            sys.exit(1)
        result = verify_access(rt, SigLevel.SIG2)
        print(json.dumps(result, indent=2, ensure_ascii=False))

    elif args.check_endpoint:
        result = check_endpoint_threat(args.check_endpoint)
        print(json.dumps(result, indent=2, ensure_ascii=False))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
