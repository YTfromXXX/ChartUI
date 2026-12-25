"""Portable analytics over the project's evidence: the same SQL runs on DuckDB, SQLite (standard-library fallback) and, with table names
prefixed by a dataset, on BigQuery.

  python python_vm_api/db_analytics.py [--out report.json] [--receipts DIR] [--history FILE] [--backend auto|duckdb|sqlite]

Inputs: mass_evidence.json, the channel dock, the BOOK rack items, simulated nav receipts (*.receipt) and a luna-6 history (JSONL).
No network. Missing optional inputs (receipts, history) simply give empty sections. Nothing here is a verdict about quality:
masses are the provisional stand-in values of manga_mass_search/1.
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datasets.teaching_corpus import luna6_memory as lm  # noqa: E402
from mobile.nav_core import nav_core as nc  # noqa: E402
from python_vm_api import vm_bridge as vb  # noqa: E402

EVIDENCE = ROOT / "datasets/teaching_corpus/ledger/mass_evidence.json"
DEFAULT_RECEIPTS = ROOT / "chartui_local/auto_play"
DEFAULT_HISTORY = DEFAULT_RECEIPTS / "auto_play_history.jsonl"

TABLES = {
    "evidence": "(id VARCHAR, scene_title VARCHAR, speaker VARCHAR, mass DOUBLE, active INTEGER)",
    "items": "(id VARCHAR, category VARCHAR, bubble_mass DOUBLE, signature_status VARCHAR)",
    "channels": "(channel_id INTEGER, label VARCHAR, category VARCHAR, door_online VARCHAR, door_offline VARCHAR)",
    "receipts": "(receipt_id VARCHAR, frames INTEGER, verified INTEGER, reason VARCHAR, locked_frames INTEGER)",
    "receipt_frames": "(receipt_id VARCHAR, seq INTEGER, state VARCHAR, door_state VARCHAR, has_cue INTEGER)",
    "history": "(seq INTEGER, mode VARCHAR, hash VARCHAR)",
}

# Standard SQL only (no dialect functions), so the text is identical on every backend.
QUERIES = {
    "speaker_mass": "SELECT speaker, COUNT(*) AS lines, ROUND(SUM(mass), 4) AS total_mass FROM evidence GROUP BY speaker ORDER BY total_mass DESC, speaker",
    "channel_mass": ("SELECT c.channel_id AS channel_id, c.label AS label, c.category AS category, COUNT(i.id) AS items, "
                     "(SELECT COUNT(*) FROM channels c2 WHERE c2.category = c.category) AS channels_sharing_category, ROUND(COALESCE(SUM(i.bubble_mass), 0), 4) AS total_mass FROM channels c LEFT JOIN items i ON i.category = c.category "
                     "GROUP BY c.channel_id, c.label, c.category ORDER BY total_mass DESC, c.channel_id"),
    "door_counts_online": "SELECT door_online AS door_state, COUNT(*) AS channels FROM channels GROUP BY door_online ORDER BY door_online",
    "door_counts_offline": "SELECT door_offline AS door_state, COUNT(*) AS channels FROM channels GROUP BY door_offline ORDER BY door_offline",
    "receipt_integrity": ("SELECT r.receipt_id AS receipt_id, r.frames AS frames, r.verified AS verified, r.locked_frames AS locked_frames, "
                          "COUNT(f.seq) AS frames_in_table, SUM(CASE WHEN f.state = 'DRIVING' AND f.door_state <> 'DO_NOT_DISTURB' THEN 1 ELSE 0 END) AS unlocked_while_driving "
                          "FROM receipts r LEFT JOIN receipt_frames f ON f.receipt_id = r.receipt_id GROUP BY r.receipt_id, r.frames, r.verified, r.locked_frames ORDER BY r.receipt_id"),
    "history_modes": "SELECT mode, COUNT(*) AS entries FROM history GROUP BY mode ORDER BY mode",
}


def connect(backend="auto"):
    """Returns (name, connection). DuckDB when installed (and not forced off), else sqlite3 from the standard library."""
    if backend in ("auto", "duckdb"):
        try:
            import duckdb
            return "duckdb", duckdb.connect()
        except ImportError:
            if backend == "duckdb":
                raise
    import sqlite3
    return "sqlite", sqlite3.connect(":memory:")


def _create(con, name, rows):
    ddl = TABLES[name]
    if con.__class__.__module__.startswith("sqlite3"):
        ddl = ddl.replace("VARCHAR", "TEXT").replace("DOUBLE", "REAL")
    con.execute("CREATE TABLE %s %s" % (name, ddl))
    if rows:
        con.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * len(rows[0]))), rows)


def load(con, receipts_dir=DEFAULT_RECEIPTS, history=DEFAULT_HISTORY):
    ev = json.loads(EVIDENCE.read_text(encoding="utf-8"))["rows"]
    _create(con, "evidence", [(r["id"], r["scene_title"], r["speaker"], float(r["mass"]), 1 if r["active"] else 0) for r in ev])
    items = vb.book_rack(None, None)
    _create(con, "items", [(i["id"], i["category"], i["bubbleMass"], i["signatureStatus"]) for i in items])
    on, off = vb.channel_dock(False), vb.channel_dock(True)
    _create(con, "channels", [(a["channelId"], a["label"], a["category"], a["doorState"], b["doorState"]) for a, b in zip(on, off)])
    recs, frames = [], []
    for p in sorted(pathlib.Path(receipts_dir).glob("*.receipt")) if pathlib.Path(receipts_dir).is_dir() else []:
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
            ok, why = nc.verify_receipt(r)
            ents = r["entries"]
        except (ValueError, KeyError, TypeError):
            recs.append((p.name, 0, 0, "unreadable", 0))
            continue
        recs.append((p.name, len(ents), 1 if ok else 0, why, sum(1 for e in ents if e.get("doorState") == nc.LOCK_DND)))
        frames += [(p.name, e["seq"], e["state"], e["doorState"], 1 if e.get("cue") else 0) for e in ents]
    _create(con, "receipts", recs)
    _create(con, "receipt_frames", frames)
    hist, hv = [], {"ok": True, "count": 0, "head": lm.GENESIS}
    if history and pathlib.Path(history).exists():
        m = lm.Luna6Memory(history)
        hv = m.verify()
        hist = [(e["seq"], e["mode"], e["hash"]) for e in m.entries()]
    _create(con, "history", hist)
    return hv


def run(con, name):
    cur = con.execute(QUERIES[name])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def bigquery(sql, dataset):
    """The same query text for BigQuery: every table name gets the dataset prefix (`dataset.table`)."""
    return re.sub(r"\b(FROM|JOIN)\s+(%s)\b" % "|".join(TABLES), lambda m: "%s `%s.%s`" % (m.group(1), dataset, m.group(2)), sql)


def report(backend="auto", receipts_dir=DEFAULT_RECEIPTS, history=DEFAULT_HISTORY):
    name, con = connect(backend)
    hv = load(con, receipts_dir, history)
    out = {"format": "db-analytics/1", "backend": name, "provisional": "仮: masses are manga_mass_search/1 stand-ins (area ratio from line length); counts are of this repository's own files, not a quality measure; a channel's mass is its CATEGORY's mass, so channels sharing a category show the same number (not split)",
           "history_chain": {"ok": hv["ok"], "count": hv["count"], "head": hv["head"]}}
    for q in QUERIES:
        out[q] = run(con, q)
    con.close()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--receipts", default=str(DEFAULT_RECEIPTS))
    ap.add_argument("--history", default=str(DEFAULT_HISTORY))
    ap.add_argument("--backend", default="auto", choices=("auto", "duckdb", "sqlite"))
    a = ap.parse_args(argv)
    r = report(a.backend, a.receipts, a.history)
    text = json.dumps(r, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if a.out:
        pathlib.Path(a.out).write_text(text, encoding="utf-8")
    print("[db_analytics] backend=%s receipts=%d history_entries=%d channels=%d" % (r["backend"], len(r["receipt_integrity"]), r["history_chain"]["count"], len(r["channel_mass"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
