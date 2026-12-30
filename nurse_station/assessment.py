#!/usr/bin/env python3
"""Compare the answers of several personas (language-model sessions) on the same questionnaire, as per-scale RATIOS. Offline; no model is called here.

  python nurse_station/assessment.py compare --bank items.local.json --responses DIR [--out report.json]
  python nurse_station/assessment.py check   --bank items.local.json            # validate a bank only

You collect each persona's answers yourself (one JSON file per persona: {"persona": "<registered local part>", "responses": {"q001": 4, ...}}) and this tool scores and lines
them up. Item types: `likert` (1..5, optionally reverse-keyed) and `keyed` (a right answer, scored 1 or 0). Per scale it reports ratio (0..1), answered count and coverage; items
with a `pair` (a reworded twin) give a consistency figure. It never ranks anyone: it reports spread per scale, not a winner.

What these numbers are NOT: they are descriptive ratios of what a model SAID to self-report questions under a given prompt. They are not a diagnosis, not a personality of
the model, and a `keyed` scale is a quiz accuracy, not an IQ. Proprietary tests (for example the 200-question questionnaire mailed by an organisation) are not bundled and not
reproduced: if you type in your own copy, its licence and scoring rules are yours to respect, and ratios computed here are not that organisation's results.
Keep your own item bank in the git-ignored `items.local.json`; only the small original DEMO bank ships.
"""
import argparse
import json
import pathlib
import re
import sys

LIKERT_MIN, LIKERT_MAX = 1, 5
ID = re.compile(r"^[a-z0-9_]{1,24}$")
SCALE = re.compile(r"^[a-z0-9_]{1,24}$")
PAIR_TOLERANCE = 0.25
MAX_ITEMS = 1000
NOTE = ("仮: descriptive ratios of what language-model sessions answered to self-report questions; not diagnoses, no ranking, and a keyed scale is quiz accuracy, not IQ. "
        "Ratios depend on the prompt and the session that produced the answers.")


class AssessError(ValueError):
    pass


def check_bank(bank):
    if not isinstance(bank, dict) or bank.get("format") != "item-bank/1" or not isinstance(bank.get("items"), list) or not isinstance(bank.get("scales"), dict):
        raise AssessError("bank must be an item-bank/1 document")
    scales = set(bank["scales"])
    if not scales or not all(SCALE.match(s) for s in scales):
        raise AssessError("scale names must be 1-24 lowercase letters, digits or underscores")
    if not 1 <= len(bank["items"]) <= MAX_ITEMS:
        raise AssessError("a bank holds 1..%d items" % MAX_ITEMS)
    ids, by_id = set(), {}
    for it in bank["items"]:
        if not isinstance(it, dict) or not ID.match(str(it.get("id", ""))) or it["id"] in ids:
            raise AssessError("item ids must be unique lowercase ids")
        ids.add(it["id"])
        by_id[it["id"]] = it
        if it.get("scale") not in scales:
            raise AssessError("item %s names an unknown scale" % it["id"])
        if it.get("type") == "likert":
            if not isinstance(it.get("reverse", False), bool):
                raise AssessError("item %s: reverse must be true or false" % it["id"])
        elif it.get("type") == "keyed":
            opts = it.get("options")
            if not (isinstance(opts, list) and 2 <= len(opts) <= 8 and all(isinstance(o, str) and o for o in opts)) or it.get("key") not in opts:
                raise AssessError("item %s: keyed items need 2-8 options and a key among them" % it["id"])
        else:
            raise AssessError("item %s: type must be likert or keyed" % it["id"])
        if not isinstance(it.get("text"), str) or not it["text"].strip() or len(it["text"]) > 400:
            raise AssessError("item %s needs text of at most 400 characters" % it["id"])
    for it in bank["items"]:
        if "pair" in it and (it["pair"] not in by_id or by_id[it["pair"]].get("pair") != it["id"] or by_id[it["pair"]]["scale"] != it["scale"] or by_id[it["pair"]]["type"] != it["type"]):
            raise AssessError("item %s: pair must be a mutual twin on the same scale and type" % it["id"])
    return bank


def normalise(item, value):
    """0..1, higher = more of the scale. Raises on a value that is not a valid answer."""
    if item["type"] == "likert":
        if type(value) is not int or not LIKERT_MIN <= value <= LIKERT_MAX:
            raise AssessError("answer to %s must be an integer %d..%d" % (item["id"], LIKERT_MIN, LIKERT_MAX))
        x = (value - LIKERT_MIN) / (LIKERT_MAX - LIKERT_MIN)
        return 1 - x if item.get("reverse") else x
    if value not in item["options"]:
        raise AssessError("answer to %s is not one of its options" % item["id"])
    return 1.0 if value == item["key"] else 0.0


def score(bank, responses):
    """Per-scale ratio, answered, total, coverage; plus pair consistency. Unanswered items are left out of the ratio but show in coverage."""
    check_bank(bank)
    if not isinstance(responses, dict):
        raise AssessError("responses must be an object")
    items = {it["id"]: it for it in bank["items"]}
    unknown = set(responses) - set(items)
    if unknown:
        raise AssessError("responses name %d item(s) that are not in the bank" % len(unknown))
    norm = {i: normalise(items[i], v) for i, v in responses.items()}
    out = {}
    for s in sorted(bank["scales"]):
        ids = [i for i, it in items.items() if it["scale"] == s]
        got = [norm[i] for i in ids if i in norm]
        out[s] = {"ratio": round(sum(got) / len(got), 4) if got else None, "answered": len(got), "total": len(ids), "coverage": round(len(got) / len(ids), 4)}
    pairs = {tuple(sorted((i, it["pair"]))) for i, it in items.items() if "pair" in it and i in norm and it["pair"] in norm}
    cons = None if not pairs else round(sum(1 for a, b in pairs if abs(norm[a] - norm[b]) <= PAIR_TOLERANCE) / len(pairs), 4)
    return {"scales": out, "pairConsistency": cons, "pairsChecked": len(pairs)}


def compare(bank, per_persona):
    """per_persona: {persona: responses}. Returns a table per scale and the spread (max - min); no ranking, no winner."""
    check_bank(bank)
    if not per_persona or len(per_persona) > 50:
        raise AssessError("give 1..50 personas")
    scored = {p: score(bank, r) for p, r in sorted(per_persona.items())}
    table = {}
    for s in sorted(bank["scales"]):
        row = {p: sc["scales"][s]["ratio"] for p, sc in scored.items()}
        vals = [v for v in row.values() if v is not None]
        table[s] = {"label": bank["scales"][s].get("label", s), "ratios": row, "spread": round(max(vals) - min(vals), 4) if len(vals) > 1 else None}
    return {"format": "persona-comparison/1", "instrument": str(bank.get("instrument", "unnamed"))[:80], "isProvisional": True, "note": NOTE,
            "personas": scored, "scales": table}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--bank", required=True)
    k = sub.add_parser("compare"); k.add_argument("--bank", required=True); k.add_argument("--responses", required=True); k.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        bank = check_bank(json.loads(pathlib.Path(a.bank).read_text(encoding="utf-8")))
        if a.cmd == "check":
            print("[assessment] bank ok: %d items, %d scales" % (len(bank["items"]), len(bank["scales"])))
            return 0
        per = {}
        for f in sorted(pathlib.Path(a.responses).glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(d, dict) or not isinstance(d.get("persona"), str) or not isinstance(d.get("responses"), dict):
                raise AssessError("%s is not a {persona, responses} file" % f.name)
            if d["persona"] in per:
                raise AssessError("persona %s appears twice" % d["persona"])
            per[d["persona"]] = d["responses"]
        rep = compare(bank, per)
    except (AssessError, OSError, ValueError) as e:
        print("assessment: %s" % e, file=sys.stderr)
        return 2
    text = json.dumps(rep, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if a.out:
        pathlib.Path(a.out).write_text(text, encoding="utf-8")
    print("[assessment] personas=%d scales=%d provisional=true" % (len(rep["personas"]), len(rep["scales"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
