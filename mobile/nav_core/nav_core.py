"""Car-navigation assistant core: driving-safety state machine, short voice cues, and a hash-chained 20 Hz replay receipt.

HONEST SCOPE. Input is a *simulated* 20 Hz JSON stream (source "simulated_20hz_json"). There is no GPS, no CAN bus and no CarPlay /
Android Automotive certification here, and nothing in a receipt may claim otherwise. A receipt is UNSIGNED: it proves only that its
frames are internally consistent (hash chain), never that a drive happened.

The replay contract below ("nav-replay/1": 20 Hz = 50 ms ticks, at most 15 s = 300 frames, integers only, canonical JSON) is MY reading of the
Sig2 20 Hz / 15 s contract, which this session cannot read; reconcile the field names with the Sig2 branch before the two are joined.

Safety rules:
- Locking is fast, unlocking is slow: any frame with speed > 0 or state DRIVING locks at once; unlocking needs UNLOCK_FRAMES consecutive
  stopped, non-DRIVING frames (1 s).
- While locked the only outputs are `voice_cue` (<= MAX_CUE_CHARS characters, from the cue sheet's "beat" rows) and `beat` notices. Long text,
  wardrobe/dress-up screens and anything else are refused with the lock state DO_NOT_DISTURB.
- A provider answer is never a voice cue.
"""
import csv
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CUE_SHEET = ROOT / "docs/title_call/audio/cue_sheet.csv"

RATE_HZ = 20
TICK_MS = 50
MAX_FRAMES = 300                 # 15 s at 20 Hz
UNLOCK_FRAMES = 20               # 1 s of standing still before anything unlocks
MAX_CUE_CHARS = 40
SOURCE = "simulated_20hz_json"
GENESIS = "0" * 64
LOCKED_KINDS = {"long_text", "wardrobe", "video", "free_text"}
ALLOWED_WHILE_DRIVING = {"voice_cue", "beat"}
STATES = ("PARKED", "DRIVING")
LOCK_DND, LOCK_OPEN = "DO_NOT_DISTURB", "AVAILABLE"


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class Refused(Exception):
    pass


class Safety:
    """Feed frames in order; read `.lock` after each."""

    def __init__(self):
        self.lock = LOCK_OPEN
        self._still = UNLOCK_FRAMES      # a fresh session starts unlocked only if nothing moves; first moving frame locks

    def step(self, frame):
        moving = frame["speed_mmps"] > 0 or frame["state"] == "DRIVING"
        if moving:
            self.lock, self._still = LOCK_DND, 0
        else:
            self._still += 1
            if self._still >= UNLOCK_FRAMES:
                self.lock = LOCK_OPEN
        return self.lock

    def present(self, kind, text=""):
        """May this output be shown/spoken now? Returns the allowed text (cues are shortened) or raises Refused."""
        if self.lock == LOCK_OPEN:
            return text
        if kind not in ALLOWED_WHILE_DRIVING:
            raise Refused("%s is locked while driving (DO_NOT_DISTURB)" % kind)
        return text[:MAX_CUE_CHARS]


def load_cues(path=CUE_SHEET):
    """Short spoken beat notices from the film's cue sheet: [(t_ms, text)]. Only kind == 'beat' rows."""
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["kind"] == "beat":
                out.append((round(float(r["at_s"]) * 1000), r["text"].split(" (")[0][:MAX_CUE_CHARS]))
    return out


def check_frames(frames):
    if not 1 <= len(frames) <= MAX_FRAMES:
        raise ValueError("a replay holds 1..%d frames (20 Hz, at most 15 s)" % MAX_FRAMES)
    for i, f in enumerate(frames):
        if set(f) != {"t_ms", "x_mm", "y_mm", "speed_mmps", "state"}:
            raise ValueError("frame %d has the wrong fields" % i)
        if any(type(f[k]) is not int for k in ("t_ms", "x_mm", "y_mm", "speed_mmps")) or f["speed_mmps"] < 0:
            raise ValueError("frame %d: integers only, speed >= 0" % i)
        if f["state"] not in STATES:
            raise ValueError("frame %d: state must be PARKED or DRIVING" % i)
        if f["t_ms"] != frames[0]["t_ms"] + i * TICK_MS:
            raise ValueError("frame %d: not on the 50 ms (20 Hz) grid" % i)


def build_entries(frames, cues=None):
    """The hash-chained log: each entry carries the frame, the lock after it, any voice cue due in this tick, and the chain link."""
    check_frames(frames)
    cues = load_cues() if cues is None else cues
    s, prev, entries = Safety(), GENESIS, []
    for i, f in enumerate(frames):
        lock = s.step(f)
        due = [t for (ct, t) in cues if f["t_ms"] <= ct < f["t_ms"] + TICK_MS]
        cue = None
        if due:
            try:
                cue = s.present("voice_cue", due[0])
            except Refused:
                cue = None
        e = {"seq": i, **f, "lock": lock, "cue": cue, "prev": prev}
        e["hash"] = sha(canon(e))
        prev = e["hash"]
        entries.append(e)
    return entries


def make_receipt(frames, cues=None):
    """Only after stopping: the last UNLOCK_FRAMES frames must be stopped and not DRIVING (so the lock has opened)."""
    entries = build_entries(frames, cues)
    if entries[-1]["lock"] != LOCK_OPEN:
        raise Refused("a receipt is issued only after the vehicle has stopped for 1 s")
    return {"format": "nav-receipt/1", "replay_contract": "nav-replay/1", "source": SOURCE, "real_gps": False, "real_can_bus": False,
            "carplay_certified": False, "rate_hz": RATE_HZ, "frames": len(entries), "duration_ms": len(entries) * TICK_MS,
            "head": entries[-1]["hash"], "signature_status": "UNSIGNED / SIMULATED", "entries": entries}


def write_receipt(frames, path, cues=None):
    path = pathlib.Path(path)
    if path.suffix != ".receipt":
        raise ValueError("a receipt file ends in .receipt")
    r = make_receipt(frames, cues)
    path.write_text(canon(r) + "\n", encoding="utf-8")
    return r["head"]


def verify_receipt(r):
    """Returns (ok, reason). Checks the claims, the grid, the chain, the lock replay and the head; never reports a signature."""
    try:
        if r.get("format") != "nav-receipt/1" or r.get("source") != SOURCE:
            return False, "wrong format or source"
        if r.get("real_gps") is not False or r.get("real_can_bus") is not False or r.get("carplay_certified") is not False:
            return False, "a simulated receipt must not claim real GPS, CAN or certification"
        if r.get("signature_status") != "UNSIGNED / SIMULATED":
            return False, "a receipt must read UNSIGNED / SIMULATED"
        ents = r["entries"]
        frames = [{k: e[k] for k in ("t_ms", "x_mm", "y_mm", "speed_mmps", "state")} for e in ents]
        check_frames(frames)
        if r["frames"] != len(ents) or r["duration_ms"] != len(ents) * TICK_MS or r["rate_hz"] != RATE_HZ:
            return False, "counts do not match"
        s, prev = Safety(), GENESIS
        for i, e in enumerate(ents):
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["seq"] != i or e["prev"] != prev or sha(canon(body)) != e["hash"]:
                return False, "chain broken at %d" % i
            if s.step(frames[i]) != e["lock"]:
                return False, "lock state at %d disagrees with the safety rules" % i
            if e["lock"] == LOCK_DND and e["cue"] is not None and len(e["cue"]) > MAX_CUE_CHARS:
                return False, "cue too long while driving at %d" % i
            prev = e["hash"]
        if r["head"] != prev:
            return False, "head does not match the last entry"
        if ents[-1]["lock"] != LOCK_OPEN:
            return False, "receipt must end after the vehicle has stopped"
        return True, ""
    except (KeyError, TypeError, ValueError) as e:
        return False, "malformed: %s" % type(e).__name__


def simulate(seconds=15, stop_after_s=12, step_mm=30):
    """A deterministic made-up drive on the 20 Hz grid (for tests and demos; NOT a GPS track)."""
    n = int(seconds * RATE_HZ)
    frames, x = [], 0
    for i in range(n):
        t = i * TICK_MS
        moving = t < stop_after_s * 1000 and t >= 1000
        if moving:
            x += step_mm
        frames.append({"t_ms": t, "x_mm": x, "y_mm": 0, "speed_mmps": step_mm * RATE_HZ if moving else 0, "state": "DRIVING" if moving else "PARKED"})
    return frames
