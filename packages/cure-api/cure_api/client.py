"""CureClient — top-level HTTP client wrapping all Cure-API sub-clients."""
from __future__ import annotations

import httpx

from .sigma_space import SigmaSpaceClient
from .fiku import FIKUClient


class CureClient:
    """REST client for the Cure-API backend.

    Parameters
    ----------
    base_url : str
        Root URL of the deployed API (e.g. https://api.sig2.example.com)
    token : str | None
        Bearer token for authenticated endpoints (optional for public routes)
    timeout : float
        Request timeout in seconds (default 30)
    """

    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
        )

        self.sigma_space = SigmaSpaceClient(self._http)
        self.fiku        = FIKUClient(self._http)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "CureClient":
        return self

    def __exit__(self, *_) -> None:
        self.close()
