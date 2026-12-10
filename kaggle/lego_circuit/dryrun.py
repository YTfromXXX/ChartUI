"""Dry run: show what WOULD be sent, how big it is, and why it would be refused, without a ticket, a proof or any network call. Logs a `dry_run` digest entry."""
import importlib.util
from pathlib import Path

_here = Path(__file__).parent


def _load(name):
    s = importlib.util.spec_from_file_location(name, _here / f"{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


SL = _load("slots")
MAX_BYTES = {"gemini-flash": 20_000, "sonnet-score-api": 8_000}
NEEDS = {"chambers": "summary", "counts": "summary", "curves": "curves", "meshmeta": "scene"}


def tier_needed(fields) -> str:
    return max((NEEDS[f] for f in fields), key=lambda t: SL.TIER_RANK[t], default="none")


def preview(manifest: dict, slots_owned: set[str], catalog: dict | None = None, log=None, now=None) -> dict:
    cat = catalog or SL.CATALOG
    e, problems = cat.get(manifest["audience"]), []
    if e is None or not e["enabled"]:
        problems.append("this API is not enabled")
    else:
        if SL.TIER_RANK[tier_needed(manifest["fields"])] > SL.TIER_RANK[e["tier"]]:
            problems.append(f"this API may receive at most '{e['tier']}' data")
        if e["slot"] and e["slot"] not in slots_owned:
            problems.append(f"needs a {e['slot']} slot")
    if manifest["bytes"] > MAX_BYTES.get(manifest["audience"], 0):
        problems.append("payload is over the size cap")
    out = {"audience": manifest["audience"], "fields": manifest["fields"], "bytes": manifest["bytes"], "approx_tokens": manifest["bytes"] // 4,
           "digest": manifest["digest"], "would_send": manifest["payload"], "allowed": not problems, "problems": problems}
    if log is not None:
        log.add(now, manifest, "dry_run", "; ".join(problems)[:60])
    return out
