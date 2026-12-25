"""The chair (議長): routes a question, watches the paid quota, falls back to luna-6, and forces provisional badges on unsigned work.

This is plain control logic. It makes no network call itself: a paid model is an injected callable (the caller supplies it, with
its own key from the environment or from Codespaces Secrets; this module never reads or stores a key). The chair NEVER signs:
it imports no signing function and holds no private key. It only reports which public key ids are present.
"""
import hashlib
import json

from datasets.teaching_corpus import luna6_offline_engine as l6
from datasets.teaching_corpus import whitepaper as wp

QUOTA_STATUS = (402, 429)
QUOTA_WORDS = ("insufficient_quota", "quota", "billing", "credit", "rate limit exceeded", "exceeded your current")


class QuotaExhausted(Exception):
    """A paid call failed because the monthly quota or billing limit is used up."""


def is_quota_error(exc):
    if isinstance(exc, QuotaExhausted):
        return True
    if getattr(exc, "status_code", None) in QUOTA_STATUS:
        return True
    return any(w in str(exc).lower() for w in QUOTA_WORDS)


def badge_for(status):
    """The badge shown for a signature status. Unsigned and single-signed work always reads PROVISIONAL / DEMO."""
    return "DUAL_SIGNED" if status == "DUAL_SIGNED" else "PROVISIONAL / DEMO"


def key_pair_state(bundle):
    ids = wp.status(bundle)["signers"]
    pair = (ids + [None, None])[:2]
    return {"Key_A": pair[0], "Key_B": pair[1], "complete": len(ids) >= 2, "signer_count": len(ids)}


class Chair:
    def __init__(self, paid=None, luna=None):
        self.paid, self.luna = paid, luna or l6.Luna6()
        self.quota_exhausted = False
        self.log = []

    def search(self, query):
        """Step 1, always offline: collect facts and their sources from the project's own files."""
        return self.luna.answer(query)

    def ask(self, query):
        found = self.search(query)
        reason = None
        if self.paid is not None and not self.quota_exhausted:
            try:
                text = self.paid(query, found["facts"])
                self.log.append(("paid", None))
                return {"mode": "paid-chair", "text": text, "facts": found["facts"], "badge": "PROVISIONAL / DEMO", "fallback_reason": None}
            except Exception as exc:                      # a failed paid call must never stop the chair
                if is_quota_error(exc):
                    self.quota_exhausted, reason = True, "quota_exhausted"
                else:
                    reason = "provider_error"
        elif self.paid is not None:
            reason = "quota_exhausted"
        else:
            reason = "no_paid_provider"
        self.log.append(("luna-6", reason))
        return {"mode": "luna-6", "text": found["text"], "facts": found["facts"], "badge": "PROVISIONAL / DEMO", "fallback_reason": reason}
