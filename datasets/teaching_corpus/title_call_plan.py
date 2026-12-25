"""Stage plan for the title call: gridnode/1-shaped claim bodies per beat, and a half-beat staggered move timeline.

What the claims are (and are not)
  * Unsigned claim BODIES that pass `cure_oracle.qpu_lego.grid_claim.validate` (format, game, cell on the 8x6 grid, colour letter,
    `c1:` commitment, 64-hex merkle_root, nonce, iat). There is no `sigma`: nobody has signed them, and this module holds no key.
  * The commitment uses a PUBLIC, deterministic stage blinder, because seat names are public. Real player claims use a secret
    128-bit blinder (see grid_claim.commit). Do not treat these as player claims.
  * `merkle_root` = Merkle root over the beat's 20 leaves sha256("<cell>|<commit>") sorted by cell (odd node duplicated).
  * `iat` = 2026-12-25T00:00:00Z for every claim: a plan date, not an issue time. `nonce` is derived from beat and seat.
Timeline: in each beat from the second on, seats start moving half a beat apart (longest move first, reordered when a seat's
destination is still occupied), each move lasts `move_beats` beats and ends before the next beat. BPM, bars and shapes come from
fiku_title_call. Paths are straight lines between cells; crossings in transit are the director's to stagger.
"""
import csv
import datetime
import hashlib
import json
import math
import pathlib

from cure_oracle.qpu_lego import grid_claim
from kaggle.lego_circuit import flavorwheel as fw

from . import fiku_title_call as ftc
from . import mentesearch_main as msm

FORMAT = "title-call-plan/1"
IAT = int(datetime.datetime(2026, 12, 25, tzinfo=datetime.timezone.utc).timestamp())
BARS = [4, 4, 4, 4, 4, 4, 6]
TITLE = "一文字の差"
SUBTITLE = "The Second Table"
UNIT_OF = {}   # seat name -> botanical unit
for _p in json.load(open(pathlib.Path(__file__).resolve().parent / "banquet/personas.json"))["personas"]:
    UNIT_OF[_p["name"]] = _p["unit"]
LETTER = {"SWEET": "S", "SOUR": "R", "BITTER": "B", "SPICY": "P"}


def _colour(seat):
    unit = UNIT_OF.get(seat)
    return LETTER[fw.FAMILY[unit]] if unit else "S"            # hosts: stage default S


def _blinder(seat):
    return hashlib.sha256(("title-call-stage-plan|" + seat).encode("utf-8")).digest()[:16]


def merkle_root(leaves):
    lv = [hashlib.sha256(x.encode("utf-8")).digest() for x in sorted(leaves)]
    while len(lv) > 1:
        if len(lv) % 2:
            lv.append(lv[-1])
        lv = [hashlib.sha256(lv[i] + lv[i + 1]).digest() for i in range(0, len(lv), 2)]
    return lv[0].hex()


def claims_for(beat):
    side_game = {"L": "FAIRY_LIFE_GAME", "G": "SPIRAL_FAIRY"}
    commits = {s: grid_claim.commit(s, _blinder(s))[0] for s in beat["cells"]}
    root = merkle_root(["%s|%s" % (c, commits[s]) for s, c in beat["cells"].items()])
    out = []
    for seat, cell in beat["cells"].items():
        nonce = hashlib.sha256(("%d|%s" % (beat["beat"], seat)).encode("utf-8")).hexdigest()[:16]
        body = grid_claim.make(side_game[cell[0]], cell, _colour(seat), commits[seat], root, IAT, nonce)
        out.append({"seat": seat, "claim": body})
    return out, root


def timing(sequence=ftc.SHAPES, bars=BARS, stagger=0.5, move_beats=4.0):
    """Beat start times (seconds) and bpm per beat."""
    bpm = ftc.bpm_ramp(len(sequence))
    t, rows = 0.0, []
    for i, shape in enumerate(sequence):
        beats = bars[i] * 4
        rows.append({"beat": i + 1, "shape": shape, "bpm": bpm[i], "bars": bars[i], "beats": beats,
                     "start_s": round(t, 3), "length_s": round(beats * 60 / bpm[i], 3)})
        t += beats * 60 / bpm[i]
    return rows


def _order(prev, cur, dist):
    """Move order: longest first; if a seat's destination is occupied by a seat that would start >= 8 slots later, pull that seat forward."""
    order = sorted(cur, key=lambda s: (-dist[s], s))
    occupant = {prev[s]: s for s in prev}
    for _ in range(len(order) ** 2):
        pos = {s: i for i, s in enumerate(order)}
        bad = next(((a, b) for a in order if (b := occupant.get(cur[a])) not in (None, a) and pos[b] > pos[a] + 7), None)
        if not bad:
            break
        a, b = bad
        order.remove(b)
        order.insert(order.index(a), b)
    return order


def build(sequence=ftc.SHAPES, bars=BARS, stagger=0.5, move_beats=4.0):
    calls = ftc.title_call(sequence)
    tm = timing(sequence, bars, stagger, move_beats)
    beats, events, cues, prev = [], [], [], None
    for b, t in zip(calls, tm):
        cl, root = claims_for(b)
        beats.append(dict(t, arrangement_root=root, claims=cl))
        cur = {s: tuple(int(v) for v in c.split("_")[1:]) for s, c in b["cells"].items()}
        movable = [s for s in cur if s not in ftc.ANCHORS]
        sec = lambda beat_pos: round(t["start_s"] + beat_pos * 60 / t["bpm"], 3)
        if prev is None:
            for i, s in enumerate(movable):
                events.append({"beat": b["beat"], "seat": s, "kind": "light_on", "from": None, "to": b["cells"][s],
                               "start_beat": i * stagger, "start_s": sec(i * stagger), "end_s": sec(i * stagger)})
        else:
            dist = {s: math.dist(cur[s], prev[s]) for s in movable}
            mv = [s for s in _order({s: prev[s] for s in movable}, {s: cur[s] for s in movable}, dist) if dist[s] > 0]
            for i, s in enumerate(mv):
                sb = i * stagger
                events.append({"beat": b["beat"], "seat": s, "kind": "move", "from": "%s_%d_%d" % (b["cells"][s][0], *prev[s]),
                               "to": b["cells"][s], "start_beat": sb, "end_beat": sb + move_beats,
                               "start_s": sec(sb), "end_s": sec(sb + move_beats), "path": "line"})
        i = b["beat"]
        if 3 <= i <= 7:
            cues.append({"beat": i, "kind": "title_char", "text": TITLE[i - 3], "at_s": t["start_s"]})
        if i == 7:
            cues.append({"beat": 7, "kind": "subtitle", "text": SUBTITLE, "at_s": round(t["start_s"] + 16 * 60 / t["bpm"], 3)})
        prev = cur
    return {"format": FORMAT, "title": TITLE, "subtitle": SUBTITLE, "stagger_beats": stagger, "move_beats": move_beats,
            "claims_are": "unsigned stage-plan bodies; public stage blinder; not player claims",
            "beats": beats, "events": events, "cues": cues,
            "total_s": round(sum(x["length_s"] for x in tm), 3)}


def feasible(plan):
    """Every destination is free when a seat arrives (its previous occupant has already started leaving) and all moves end inside the beat."""
    by_beat = {}
    for e in plan["events"]:
        by_beat.setdefault(e["beat"], []).append(e)
    for beat, evs in by_beat.items():
        mv = [e for e in evs if e["kind"] == "move"]
        start_of_from = {e["from"]: e for e in mv}
        beat_len = next(b["beats"] for b in plan["beats"] if b["beat"] == beat)
        for e in mv:
            if e["end_beat"] > beat_len:
                return False
            occ = start_of_from.get(e["to"])
            if occ and occ is not e and occ["start_beat"] >= e["end_beat"]:
                return False
    return True


def write(out_dir, plan=None):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    plan = plan or build()
    (out / "title_call_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(out / "title_call_claims.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["beat", "shape", "seat", "game", "cell", "x", "y", "color", "commit", "merkle_root", "nonce", "iat"])
        for b in plan["beats"]:
            for c in b["claims"]:
                cl = c["claim"]
                _, x, y = cl["cell"].split("_")
                w.writerow([b["beat"], b["shape"], c["seat"], cl["game"], cl["cell"], x, y, cl["color"], cl["commit"], cl["merkle_root"], cl["nonce"], cl["iat"]])
    with open(out / "title_call_timeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["beat", "seat", "kind", "from", "to", "start_beat", "start_s", "end_s"])
        for e in plan["events"]:
            w.writerow([e["beat"], e["seat"], e["kind"], e["from"] or "", e["to"], e["start_beat"], e["start_s"], e["end_s"]])
    return plan


if __name__ == "__main__":
    import sys
    p = write(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[2] / "docs/title_call")
    print("beats", len(p["beats"]), "claims", sum(len(b["claims"]) for b in p["beats"]), "events", len(p["events"]), "total_s", p["total_s"], "feasible", feasible(p))
