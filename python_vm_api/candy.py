"""CandyMode: an optional provider route with luna-6 as the always-available fallback.

Rules (docs/plans/2026-12-26_gemini_candy_api_spec.md):
- The key is read from the server environment (GEMINI_FLASH_API_KEY) at call time. It is never stored, logged, returned or put in an exception text.
- Only the query text is handed to the transport. The transport is pluggable (`set_transport`); none is installed by default, so with no transport
  the provider route is "unavailable" and the answer falls back to luna-6.
- A provider answer always ends with LABEL, and nothing here touches signature status or door states.
- Any provider failure (quota, network, error, empty answer) -> luna-6 answer, with a short reason that never includes the failure's own text.
"""
import os

KEY_ENV = "GEMINI_FLASH_API_KEY"
LABEL = "[mode: provider / not verified / PROVISIONAL]"
MODES = ("AUTO", "OFFLINE", "PROVIDER")

_TRANSPORT = None   # callable(query: str, key: str) -> str


def set_transport(fn):
    """Install (or, with None, remove) the provider transport. The owner's deployment provides one; tests install a mock."""
    global _TRANSPORT
    _TRANSPORT = fn


def _redact(text, key):
    return text.replace(key, "[redacted]") if key and text else text


def _offline(luna6_answer, query, reason=None):
    a = dict(luna6_answer(query))
    a["fallbackReason"] = reason
    return a


def candy_answer(query, mode, luna6_answer):
    """mode is one of MODES. Returns the Luna6Answer-shaped dict plus fallbackReason (None when nothing fell back)."""
    if mode not in MODES:
        raise ValueError("mode must be one of AUTO, OFFLINE, PROVIDER")
    if mode == "OFFLINE":
        return _offline(luna6_answer, query)
    key = os.environ.get(KEY_ENV, "")
    if not key:
        return _offline(luna6_answer, query, "no provider key set" if mode == "PROVIDER" else None)
    if _TRANSPORT is None:
        return _offline(luna6_answer, query, "no provider transport installed")
    try:
        text = _TRANSPORT(query, key)
    except BaseException as e:                   # quota, network, anything: the failure's own text is never kept
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        return _offline(luna6_answer, query, "provider unavailable (%s)" % type(e).__name__)
    if not isinstance(text, str) or not text.strip():
        return _offline(luna6_answer, query, "provider returned no text")
    text = _redact(text, key).strip()
    return {"text": text + "\n" + LABEL, "footer": LABEL, "mode": "provider", "network": True, "noSource": True, "fallbackReason": None}
