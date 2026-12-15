"""SigmaSpaceClient — Space-receipt/1 / Sigma Space endpoints.

Also provides SigmaSpaceLocal for direct in-process usage (no HTTP).
"""
from __future__ import annotations

import httpx
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class SigmaSpaceClient:
    """HTTP sub-client for /api/space/* endpoints."""

    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def issue(self, email: str, *, skip_qpu: bool = False) -> dict:
        """POST /api/space/ticket — issue a Space-receipt/1 for one email."""
        resp = self._http.post(
            "/api/space/ticket",
            json={"email": email, "skip_qpu": skip_qpu},
        )
        resp.raise_for_status()
        return resp.json()

    def issue_four_kings(self, emails: list[str], *, skip_qpu: bool = False) -> dict:
        """POST /api/space/four-kings — issue all four 四天王 slots."""
        if len(emails) != 4:
            raise ValueError("exactly 4 emails required [S1, S2, S3, S4]")
        resp = self._http.post(
            "/api/space/four-kings",
            json={"emails": emails, "skip_qpu": skip_qpu},
        )
        resp.raise_for_status()
        return resp.json()

    def receipts(self, sha72: str) -> list[dict]:
        """GET /api/space/receipt?sha72=... — list receipts for an identity."""
        resp = self._http.get("/api/space/receipt", params={"sha72": sha72})
        resp.raise_for_status()
        return resp.json()

    def mente(self, results: list[dict]) -> dict:
        """POST /api/space/mente — run check_sigma_mente on supplied results."""
        resp = self._http.post("/api/space/mente", json={"results": results})
        resp.raise_for_status()
        return resp.json()


class SigmaSpaceLocal:
    """In-process Sigma Space client (no HTTP, calls cure_oracle directly).

    Requires the ChartUI repository to be on sys.path and
    fastapi + qiskit packages installed.
    """

    def issue(self, email: str, *, skip_qpu: bool = True, sensor_params: dict | None = None) -> dict:
        from cure_oracle.sigma_space import issue_sigma_space
        return issue_sigma_space(email, sensor_params=sensor_params, skip_qpu=skip_qpu)

    def issue_four_kings(self, emails: list[str], *, skip_qpu: bool = True) -> dict:
        from cure_oracle.sigma_space import issue_four_kings
        return issue_four_kings(emails, skip_qpu=skip_qpu)

    def mente(self, results: list[dict]) -> dict:
        from cure_oracle.sigma_space import check_sigma_mente
        return check_sigma_mente(results)

    def receipts(self, sha72: str) -> list[dict]:
        from cure_oracle.space_receipt_gate import list_receipts
        return list_receipts(sha72)
