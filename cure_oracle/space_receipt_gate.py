"""Space Receipt Gate — daily quota enforcement via SQLite.

One receipt per (sha72, UTC-date) pair.
The sha72 (first 72 bits of SHA-256(email)) is used as the quota key so
the raw email address never touches the database.

Schema
------
  CREATE TABLE space_receipts (
      id           INTEGER PRIMARY KEY AUTOINCREMENT,
      sha72        TEXT NOT NULL,          -- 18-hex quota key
      issue_date   TEXT NOT NULL,          -- 'YYYY-MM-DD' UTC
      ticket_id    TEXT NOT NULL,
      merkle_root  TEXT NOT NULL,
      cal_sig      TEXT NOT NULL,
      metal_slot   TEXT NOT NULL,
      backend      TEXT NOT NULL,
      issued_at    TEXT NOT NULL,
      UNIQUE (sha72, issue_date)
  );
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

_DEFAULT_DB = Path(__file__).parent / "data" / "space_receipts.db"


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS space_receipts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sha72       TEXT NOT NULL,
            issue_date  TEXT NOT NULL,
            ticket_id   TEXT NOT NULL,
            merkle_root TEXT NOT NULL,
            cal_sig     TEXT NOT NULL,
            metal_slot  TEXT NOT NULL,
            backend     TEXT NOT NULL,
            issued_at   TEXT NOT NULL,
            UNIQUE (sha72, issue_date)
        )
    """)
    conn.commit()
    return conn


def check_quota(sha72: str, *, db_path: Path = _DEFAULT_DB) -> dict:
    """Check whether this sha72 key has a receipt today.

    Returns
    -------
    {"available": bool, "issued_at": str|None, "metal_slot": str|None}
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT issued_at, metal_slot FROM space_receipts WHERE sha72=? AND issue_date=?",
            (sha72, today),
        ).fetchone()
    if row:
        return {"available": False, "issued_at": row[0], "metal_slot": row[1]}
    return {"available": True, "issued_at": None, "metal_slot": None}


def record_receipt(
    *,
    sha72:       str,
    ticket_id:   str,
    merkle_root: str,
    cal_sig:     str,
    metal_slot:  str,
    backend:     str,
    db_path:     Path = _DEFAULT_DB,
) -> dict:
    """Record a newly-issued receipt.

    Raises sqlite3.IntegrityError if quota already consumed today.

    Returns
    -------
    {"ok": True, "issue_date": "YYYY-MM-DD", "issued_at": ISO str}
    """
    today     = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    issued_at = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO space_receipts
                (sha72, issue_date, ticket_id, merkle_root, cal_sig, metal_slot, backend, issued_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (sha72, today, ticket_id, merkle_root, cal_sig, metal_slot, backend, issued_at),
        )
        conn.commit()
    return {"ok": True, "issue_date": today, "issued_at": issued_at}


def list_receipts(sha72: str, *, db_path: Path = _DEFAULT_DB) -> list[dict]:
    """Return all receipts for this sha72 key, newest first."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT issue_date, ticket_id, merkle_root, cal_sig, metal_slot, backend, issued_at
            FROM space_receipts WHERE sha72=? ORDER BY issued_at DESC
            """,
            (sha72,),
        ).fetchall()
    return [
        {
            "issue_date":  r[0],
            "ticket_id":   r[1],
            "merkle_root": r[2],
            "cal_sig":     r[3],
            "metal_slot":  r[4],
            "backend":     r[5],
            "issued_at":   r[6],
        }
        for r in rows
    ]
