"""FIKUClient — FIKU identity / tier / soul-mark endpoints."""
from __future__ import annotations

import httpx


TIER_ORDER = ("sprout", "blossom", "bloom")


class FIKUClient:
    """HTTP sub-client for /api/fiku/* endpoints."""

    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def identity(self, card_id: str) -> dict:
        """GET /api/fiku/identity/{card_id}"""
        resp = self._http.get(f"/api/fiku/identity/{card_id}")
        resp.raise_for_status()
        return resp.json()

    def soul_mark(self, card_id: str, bitstring: str) -> str:
        """POST /api/fiku/soul-mark — derive the soul mark for a card."""
        resp = self._http.post(
            "/api/fiku/soul-mark",
            json={"card_id": card_id, "bitstring": bitstring},
        )
        resp.raise_for_status()
        return resp.json()["soul_mark"]

    def tier(self, mente_total: float) -> str:
        """Derive FIKU tier locally from a Mente total (no HTTP needed).

        sprout   : mente_total < 5.0
        blossom  : 5.0 ≤ mente_total < 15.0
        bloom    : mente_total ≥ 15.0
        """
        if mente_total >= 15.0:
            return "bloom"
        if mente_total >= 5.0:
            return "blossom"
        return "sprout"

    def gates(self, tier: str) -> list[str]:
        """Return service gates available to a FIKU tier (local lookup)."""
        _GATES: dict[str, list[str]] = {
            "sprout":  ["space-receipt/read", "mente/check"],
            "blossom": ["space-receipt/read", "space-receipt/issue",
                        "mente/check", "bmi-receipt/read"],
            "bloom":   ["space-receipt/read", "space-receipt/issue",
                        "mente/check", "bmi-receipt/read", "bmi-receipt/issue",
                        "ibm-quantum/access", "four-kings/issue"],
        }
        return _GATES.get(tier, [])


class FIKULocal:
    """In-process FIKU client."""

    def soul_mark(self, card_id: str, bitstring: str) -> str:
        from cure_oracle.fiku_identity import soul_mark
        return soul_mark(card_id, bitstring)

    def tier(self, mente_total: float) -> str:
        return FIKUClient(None).tier(mente_total)  # type: ignore[arg-type]

    def gates(self, tier: str) -> list[str]:
        return FIKUClient(None).gates(tier)  # type: ignore[arg-type]
