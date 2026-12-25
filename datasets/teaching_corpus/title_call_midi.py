"""Draft sound material for the title call: Standard MIDI Files generated from title_call_plan (no randomness, no samples, no network).

Tracks (format 1, 480 ticks per quarter, 4/4, one tempo event per beat following the 90 -> 140 BPM ramp):
  conductor  tempo, time signature, markers (BEAT n SHAPE, TITLE_CHAR n, SUBTITLE)
  CLICK      GM drum channel 10: low wood block (77) on quarters, high wood block (76) on bar starts, claves (75, soft) at every
             seat-move start, cowbell (56) on title characters, crash (49) on the subtitle cue
  LUNA       channel 1, electric piano: IDM-leaning, thinned. Notes come from the silhouette-A seats' moves of 3.5 cells or more (standard; 3.0 dense and 4.0 ambient options exist), or moves that
             start on the head of an even-numbered bar (F lydian, degree = cell x, octave from cell y; the raised fourth, B, is accented),
             plus a long pad whose degree follows the beat number and a ping on B for the fixed anchor L_3_2 (x = 3 is the B degree)
  LENIA      channel 2, saw lead: EDM-leaning. Notes come from the silhouette-B seats' move starts (A natural minor, same white keys as
             F lydian so both sit together), plus an A2 pedal for the fixed anchor G_6_4
  LENIA DRUMS GM drum channel 10: the build is kick on bar starts (beat 2), four on the floor (beat 3), off-beat hats (4), claps on 2 and 4 (5),
             a snare roll in the last bar of beat 6, and silence in the 2-bar hold of beat 7 except the final crash on the subtitle
This is placeholder material for timing and mood, not a finished score. Notes only; nothing here is a recording or a sample.
"""
import csv
import pathlib
import struct

from . import mentesearch_main as msm
from . import title_call_plan as tp

PPQ = 480
LYDIAN_F = [0, 2, 4, 6, 7, 9, 11, 12]      # F lydian, semitones above F (white keys; the raised fourth is B)
MINOR_A = [0, 2, 3, 5, 7, 8, 10, 12]       # A natural minor, semitones above A (same white keys as F lydian)
THIN_DISTANCE = 3.5                         # STANDARD (owner's decision 2026-12-25): LUNA keeps a move only if it is this many cells or longer, or starts on an even bar head
DENSE_DISTANCE, AMBIENT_DISTANCE = 3.0, 4.0  # kept as options: dense (59% of the seat notes) and ambient (39%)
import math
HERB, FLOWER = (set(x) for x in msm.seats())
HERB.discard("ルナ")
FLOWER.discard("レニア・フェアリー")


def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


class Track:
    def __init__(self, name):
        self.name, self.ev, self.notes = name, [], []          # ev: (tick, order, bytes); notes: [start, end, ch, pitch, vel]

    def meta(self, tick, kind, data):
        self.ev.append((tick, 0, b"\xff" + bytes([kind]) + vlq(len(data)) + data))

    def note(self, tick, dur, ch, pitch, vel):
        assert 0 <= pitch <= 127 and 1 <= vel <= 127 and 0 <= ch <= 15 and dur > 0
        self.notes.append([tick, tick + dur, ch, pitch, vel])

    def program(self, tick, ch, prog):
        self.ev.append((tick, 1, bytes([0xC0 | ch, prog])))

    def _materialise(self):
        """Same-pitch notes on one channel never overlap: an earlier note is cut where the next one starts."""
        by = {}
        for n in sorted(self.notes, key=lambda n: (n[0], n[1])):
            by.setdefault((n[2], n[3]), []).append(n)
        ev = list(self.ev)
        for lst in by.values():
            for i, n in enumerate(lst):
                end = n[1]
                if i + 1 < len(lst):
                    end = min(end, lst[i + 1][0])
                if end <= n[0]:
                    continue                                     # a later note starts at the same tick: drop this one
                ev.append((n[0], 2, bytes([0x90 | n[2], n[3], n[4]])))
                ev.append((end, 1, bytes([0x80 | n[2], n[3], 0])))
        return ev

    def chunk(self):
        body = b"\x00\xff\x03" + vlq(len(self.name)) + self.name.encode("ascii")
        last = 0
        for tick, _, data in sorted(self._materialise(), key=lambda e: (e[0], e[1], e[2])):
            body += vlq(tick - last) + data
            last = tick
        body += vlq(0) + b"\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(body)) + body


def smf(tracks):
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ) + b"".join(t.chunk() for t in tracks)


def _plan_geometry(plan):
    """Tick of each beat start and its length in ticks."""
    t, rows = 0, []
    for b in plan["beats"]:
        n = b["bars"] * 4 * PPQ
        rows.append({"beat": b["beat"], "shape": b["shape"], "bpm": b["bpm"], "bars": b["bars"], "tick": t, "ticks": n})
        t += n
    return rows, t


def _tick(g, beat, beat_pos):
    return g[beat - 1]["tick"] + int(round(beat_pos * PPQ))


def build_tracks(plan=None, luna_thin=True, thin_distance=None):
    thin_distance = THIN_DISTANCE if thin_distance is None else thin_distance
    plan = plan or tp.build()
    g, end = _plan_geometry(plan)
    cond = Track("CONDUCTOR")
    cond.meta(0, 0x58, bytes([4, 2, 24, 8]))
    for r in g:
        cond.meta(r["tick"], 0x51, struct.pack(">I", round(60_000_000 / r["bpm"]))[1:])
        cond.meta(r["tick"], 0x06, ("BEAT %d %s" % (r["beat"], r["shape"])).encode("ascii"))
    click, luna, lenia, drums = Track("CLICK"), Track("LUNA"), Track("LENIA"), Track("LENIA DRUMS")
    luna.program(0, 0, 4)          # electric piano
    lenia.program(0, 1, 81)        # saw lead
    cues = []
    for r in g:
        for q in range(r["bars"] * 4):
            tk = r["tick"] + q * PPQ
            click.note(tk, 60, 9, 76 if q % 4 == 0 else 77, 100 if q % 4 == 0 else 70)
    for e in plan["events"]:
        tk = _tick(g, e["beat"], e["start_beat"])
        dest = e["to"]
        _, x, y = dest.split("_")
        x, y = int(x), int(y)
        if e["seat"] in HERB:
            fx, fy = (int(v) for v in e["from"].split("_")[1:]) if e["from"] else (x, y)
            far = math.dist((fx, fy), (x, y)) >= thin_distance
            bar_no = tk // (4 * PPQ) + 1
            even_head = tk % (4 * PPQ) == 0 and bar_no % 2 == 0
            if not luna_thin or far or even_head:
                pitch = 65 + 12 * (1 if y < 3 else 0) + LYDIAN_F[x]            # F4 or F5 base
                vel = 62 + 3 * (x % 5) + (12 if x == 3 else 0)                  # x = 3 is B, the lydian raised fourth: accented
                luna.note(tk, PPQ // 2 if e["beat"] % 2 else PPQ, 0, pitch, vel)
        elif e["seat"] in FLOWER:
            pitch = 45 + 12 * (1 + (1 if y < 3 else 0)) + MINOR_A[x]       # A3 or A4 base
            lenia.note(tk, PPQ // 2, 1, pitch, 70 + 4 * (x % 5))
        if e["kind"] == "move":
            click.note(tk, 30, 9, 75, 40)
    for r in g:                      # pads, pedals and anchor pings
        luna.note(r["tick"], r["ticks"], 0, 53 + LYDIAN_F[(r["beat"] - 1) % 7], 48)          # F3 + degree
        luna.note(r["tick"], PPQ, 0, 65 + LYDIAN_F[3], 64)                                    # anchor L_3_2 ping on B4 (x = 3)
        lenia.note(r["tick"], r["ticks"], 1, 45, 55)                                          # A2 pedal, anchor G_6_4
    for r in g:                      # drums by beat number
        b, bars = r["beat"], r["bars"]
        for bar in range(bars):
            bt = r["tick"] + bar * 4 * PPQ
            if b == 2 or (b >= 3 and b <= 6):
                drums.note(bt, 60, 9, 36, 110)
            if b >= 3 and b <= 6:
                for q in (1, 2, 3):
                    drums.note(bt + q * PPQ, 60, 9, 36, 100)
            if b >= 4 and b <= 6:
                for q in range(4):
                    drums.note(bt + q * PPQ + PPQ // 2, 60, 9, 46, 70)
            if b in (5, 6):
                for q in (1, 3):
                    drums.note(bt + q * PPQ, 60, 9, 39, 95)
            if b == 6 and bar == bars - 1:
                for s in range(16):
                    drums.note(bt + s * (PPQ // 4), 40, 9, 38, 50 + 5 * s)
    for c in plan["cues"]:
        if c["kind"] == "title_char":
            tk = g[c["beat"] - 1]["tick"]
            click.note(tk, 120, 9, 56, 110)
            cond.meta(tk, 0x06, ("TITLE_CHAR %d" % (c["beat"] - 2)).encode("ascii"))
            cues.append((c["at_s"], tk, "title_char", c["text"]))
        else:
            tk = g[6]["tick"] + 16 * PPQ
            click.note(tk, 240, 9, 49, 115)
            drums.note(tk, 240, 9, 49, 115)
            cond.meta(tk, 0x06, b"SUBTITLE")
            cues.append((c["at_s"], tk, "subtitle", c["text"]))
    return {"conductor": cond, "click": click, "luna": luna, "lenia": lenia, "drums": drums}, end, cues, g


def write_all(out_dir, plan=None):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t, end, cues, g = build_tracks(plan)
    files = {
        "title_call_draft_all.mid": [t["conductor"], t["click"], t["luna"], t["lenia"], t["drums"]],
        "title_call_luna.mid": [t["conductor"], t["luna"]],
        "title_call_lenia.mid": [t["conductor"], t["lenia"], t["drums"]],
        "title_call_click.mid": [t["conductor"], t["click"]],
    }
    for tag, dist in (("dense_3p0", DENSE_DISTANCE), ("ambient_4p0", AMBIENT_DISTANCE)):
        tv = build_tracks(plan, thin_distance=dist)[0]
        files["title_call_luna_%s.mid" % tag] = [tv["conductor"], tv["luna"]]
    for name, tr in files.items():
        (out / name).write_bytes(smf(tr))
    with open(out / "cue_sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["at_s", "tick", "kind", "text"])
        for r in g:
            w.writerow(["%.3f" % tp.timing()[r["beat"] - 1]["start_s"], r["tick"], "beat", "BEAT %d %s (%d BPM, %d bars)" % (r["beat"], r["shape"], r["bpm"], r["bars"])])
        for at, tk, kind, text in sorted(cues):
            w.writerow(["%.3f" % at, tk, kind, text])
    return {"files": sorted(files) + ["cue_sheet.csv"], "end_tick": end}


if __name__ == "__main__":
    import sys
    print(write_all(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[2] / "docs/title_call/audio"))
