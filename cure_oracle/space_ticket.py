"""Space Sigma Ticket — email-to-cipher identity commitment.

Ticket structure
----------------
  ticket_id  UUID4 (public receipt handle)
  uuid       UUID4 hex (internal identity seed)
  sha72      SHA-256(email) first 72 bits → 18-char hex
  sha256     SHA-256(email) full 64-char hex
  rsi        keccak256(sha256_bytes ‖ uuid_bytes) first 32 chars
             (Recursive Signature Index — links email+uuid in sigma space)

METAL_SLOT URL format
---------------------
  URL:(SENSOR) -θ_disp-ε.xxx
  e.g. URL:(MAGNET) -φ.618-ε.001

Receipt daily quota
-------------------
  1 receipt per (sha72, UTC-date) pair — enforced by space_receipt_gate.
  Multiple email addresses or system-side timestamp adjustment needed for
  simultaneous multi-slot issuance.
"""
from __future__ import annotations

import hashlib
import uuid as _uuid
from datetime import datetime, timezone


def _sha256_bytes(email: str) -> bytes:
    return hashlib.sha256(email.strip().lower().encode()).digest()


def _keccak256(data: bytes) -> bytes:
    from cure_oracle.space_sensor import _k256
    return _k256(data)


def make_space_ticket(email: str, *, issued_at: datetime | None = None) -> dict:
    """Create a Space Sigma ticket from an email address.

    Parameters
    ----------
    email      : subscriber email address (normalised to lower-case)
    issued_at  : UTC datetime of issuance (defaults to now)

    Returns
    -------
    dict with keys: ticket_id, uuid, sha72, sha256, rsi, issued_at, email_hash
    """
    if issued_at is None:
        issued_at = datetime.now(timezone.utc)

    sha256_bytes = _sha256_bytes(email)
    sha256_hex   = sha256_bytes.hex()                   # 64 hex chars
    sha72_hex    = sha256_hex[:18]                      # 72 bits = 9 bytes = 18 hex

    uid          = _uuid.uuid4()
    uid_bytes    = uid.bytes

    rsi_raw      = _keccak256(sha256_bytes + uid_bytes)
    rsi_hex      = rsi_raw.hex()[:32]                   # 128-bit display

    return {
        "ticket_id":   str(_uuid.uuid4()),
        "uuid":        str(uid),
        "sha72":       sha72_hex,
        "sha256":      sha256_hex,
        "rsi":         f"rsi-::{rsi_hex}",
        "issued_at":   issued_at.isoformat(),
        "email_hash":  sha256_hex,                      # full hash for quota key
    }


def metal_slot_url(cal_sig: str) -> str:
    """Format a METAL_SLOT URL from a cal_sig string.

    cal_sig  : e.g. 'MAGNET-φ.618-ε.001'
    returns  : 'URL:(MAGNET) -φ.618-ε.001'
    """
    # cal_sig = 'SENSOR-θ_disp-ε.xxx'  →  parts[0]=SENSOR, rest=θ-ε
    parts   = cal_sig.split("-", 1)
    sensor  = parts[0]
    rest    = parts[1] if len(parts) > 1 else ""
    return f"URL:({sensor}) -{rest}"
