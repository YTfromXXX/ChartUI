"""Car-navigation assistant core: driving-safety state machine, short voice cues, and a hash-chained 20 Hz replay receipt.

HONEST SCOPE. Input is a *simulated* 20 Hz JSON stream (source "simulated_20hz_json"). There is no GPS, no CAN bus and no CarPlay /
Android Automotive certification here, and nothing in a receipt may claim otherwise. A receipt is UNSIGNED: it proves only that its
frames are internally consistent (hash chain), never that a drive happened.

The replay contract below ("nav-replay/1": 20 Hz = 50 ms ticks, at most 15 s = 300 frames, integers only, canonical JSON) is MY reading of the
Sig2 20 Hz / 15 s contract, which this session cannot read; reconcile the field names with the Sig2 branch before the two are joined.

Field names are the ones of schema/apollo_book_rack.graphql (types NavFrame, NavEntry, NavReceipt), the single source of truth. Mapping from the
earlier snake_case names: t_ms->tMs, x_mm->xMm, y_mm->yMm, speed_mmps->speedMmps, lock->doorState, real_gps->realGps, real_can_bus->realCanBus,
carplay_certified->carplayCertified, rate_hz->rateHz, duration_ms->durationMs, signature_status->signatureStatus, replay_contract->replayContract.
New in every frame: channelId (1..19), cell (^[GL]_[0-7]_[0-5]$) and color (S|R|B|P). Luna's anchor is L_3_2 and Lenia Fairy's G_6_4; they never move.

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
import re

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
CELL = re.compile(r"^[GL]_[0-7]_[0-5]$")
COLORS = ("S", "R", "B", "P")
FRAME_KEYS = ("tMs", "xMm", "yMm", "speedMmps", "state", "channelId", "cell", "color")
LUNA_ANCHOR, LENIA_ANCHOR = "L_3_2", "G_6_4"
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
        moving = frame["speedMmps"] > 0 or frame["state"] == "DRIVING"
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
    """Short spoken beat notices from the film's cue sheet: [(tMs, text)]. Only kind == 'beat' rows."""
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
        if set(f) != set(FRAME_KEYS):
            raise ValueError("frame %d has the wrong fields" % i)
        if any(type(f[k]) is not int for k in ("tMs", "xMm", "yMm", "speedMmps")) or f["speedMmps"] < 0:
            raise ValueError("frame %d: integers only, speed >= 0" % i)
        if f["state"] not in STATES:
            raise ValueError("frame %d: state must be PARKED or DRIVING" % i)
        if type(f["channelId"]) is not int or not 1 <= f["channelId"] <= 19:
            raise ValueError("frame %d: channelId must be an integer 1..19" % i)
        if not isinstance(f["cell"], str) or not CELL.match(f["cell"]):
            raise ValueError("frame %d: cell must match ^[GL]_[0-7]_[0-5]$" % i)
        if f["color"] not in COLORS:
            raise ValueError("frame %d: color must be one of S, R, B, P" % i)
        if f["tMs"] != frames[0]["tMs"] + i * TICK_MS:
            raise ValueError("frame %d: not on the 50 ms (20 Hz) grid" % i)


def build_entries(frames, cues=None):
    """The hash-chained log: each entry carries the frame, the lock after it, any voice cue due in this tick, and the chain link."""
    check_frames(frames)
    cues = load_cues() if cues is None else cues
    s, prev, entries = Safety(), GENESIS, []
    for i, f in enumerate(frames):
        lock = s.step(f)
        due = [t for (ct, t) in cues if f["tMs"] <= ct < f["tMs"] + TICK_MS]
        cue = None
        if due:
            try:
                cue = s.present("voice_cue", due[0])
            except Refused:
                cue = None
        e = {"seq": i, **f, "doorState": lock, "isProvisional": True, "cue": cue, "prev": prev}
        e["hash"] = sha(canon(e))
        prev = e["hash"]
        entries.append(e)
    return entries


def make_receipt(frames, cues=None):
    """Only after stopping: the last UNLOCK_FRAMES frames must be stopped and not DRIVING (so the lock has opened)."""
    entries = build_entries(frames, cues)
    if entries[-1]["doorState"] != LOCK_OPEN:
        raise Refused("a receipt is issued only after the vehicle has stopped for 1 s")
    return {"format": "nav-receipt/1", "replayContract": "nav-replay/1", "source": SOURCE, "realGps": False, "realCanBus": False,
            "carplayCertified": False, "rateHz": RATE_HZ, "frames": len(entries), "durationMs": len(entries) * TICK_MS,
            "head": entries[-1]["hash"], "signatureStatus": "UNSIGNED", "isProvisional": True, "entries": entries}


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
        if r.get("realGps") is not False or r.get("realCanBus") is not False or r.get("carplayCertified") is not False:
            return False, "a simulated receipt must not claim real GPS, CAN or certification"
        if r.get("signatureStatus") != "UNSIGNED" or r.get("isProvisional") is not True:
            return False, "a simulated receipt must read UNSIGNED and isProvisional"
        ents = r["entries"]
        frames = [{k: e[k] for k in FRAME_KEYS} for e in ents]
        check_frames(frames)
        if r["frames"] != len(ents) or r["durationMs"] != len(ents) * TICK_MS or r["rateHz"] != RATE_HZ:
            return False, "counts do not match"
        s, prev = Safety(), GENESIS
        for i, e in enumerate(ents):
            body = {k: v for k, v in e.items() if k != "hash"}
            if e.get("isProvisional") is not True:
                return False, "entry %d must be isProvisional" % i
            if e["seq"] != i or e["prev"] != prev or sha(canon(body)) != e["hash"]:
                return False, "chain broken at %d" % i
            if s.step(frames[i]) != e["doorState"]:
                return False, "lock state at %d disagrees with the safety rules" % i
            if e["doorState"] == LOCK_DND and e["cue"] is not None and len(e["cue"]) > MAX_CUE_CHARS:
                return False, "cue too long while driving at %d" % i
            prev = e["hash"]
        if r["head"] != prev:
            return False, "head does not match the last entry"
        if ents[-1]["doorState"] != LOCK_OPEN:
            return False, "receipt must end after the vehicle has stopped"
        return True, ""
    except (KeyError, TypeError, ValueError) as e:
        return False, "malformed: %s" % type(e).__name__


def simulate(seconds=15, stop_after_s=12, step_mm=30, channel_id=19, cell=LUNA_ANCHOR, color="S"):
    """A deterministic made-up drive on the 20 Hz grid (for tests and demos; NOT a GPS track)."""
    n = int(seconds * RATE_HZ)
    frames, x = [], 0
    for i in range(n):
        t = i * TICK_MS
        moving = t < stop_after_s * 1000 and t >= 1000
        if moving:
            x += step_mm
        frames.append({"tMs": t, "xMm": x, "yMm": 0, "speedMmps": step_mm * RATE_HZ if moving else 0, "state": "DRIVING" if moving else "PARKED",
                       "channelId": channel_id, "cell": cell, "color": color})
    return frames
