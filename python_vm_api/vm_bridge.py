"""Python VM API bridge for the BOOK rack subgraph (design skeleton with tests).

What this is: a whitelist of deterministic, offline functions that a GraphQL resolver layer can call, each returning its result with the
SHA-256 of the canonical input and output, and a same-process re-run check. It is NOT a security sandbox: it never executes code taken from
a request (no eval/exec, no file paths from a request, no network); isolation of the process is the deployment's job.
What it is not: an Apollo server, a Unity build or a front end. Those are design items in docs/plans/2026-12-25_apollo_book_rack_and_bmi_vm.md.

BMI (biosignal) mapping, v1: opt-in only (consent must be true), raw values are never stored or returned, the output is limited to three
presentation settings (panel weight, mass threshold, BPM), every coefficient is provisional, and nothing is inferred about a person's state.
Only gaze dwell time drives the panel weight; band powers drive a bounded BPM offset as plain numbers; HRV is accepted and ignored in v1.
"""
import hashlib
import json
import math
import pathlib
import re
import zipfile

from datasets.teaching_corpus import fiku_title_call as ftc
from datasets.teaching_corpus import freedom, manga_mass as mm, title_call_midi as tcm, title_call_plan as tp, unity_webgl_coords as uc, whitepaper as wp

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROV_NOTE = "仮: 面積比は台詞長による代用値、閾値 θ=0.15 は暫定、BPM 90→140 は提案、BMI係数は暫定"
THETA = mm.THETA_PROVISIONAL
RESEARCHERS = ["シグマ", "レジャー", "コミット", "マス", "フリーダ", "オブザ"]
BUNDLE = ROOT / "docs/papers/genesis_mesh_whitepaper_draft.bundle.json"
PLAYS = {"banquet": (ROOT / "datasets/teaching_corpus/banquet/long_table.md", ()),
         "second": (ROOT / "datasets/teaching_corpus/plays/second_play.md", RESEARCHERS)}
COORDS_JSON = ROOT / "datasets/teaching_corpus/fiku_7beats_coords.json"


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(o):
    return hashlib.sha256(canon(o).encode("utf-8")).hexdigest()


# ---- signatures -------------------------------------------------------------------------------------------
def signature_status(bundle):
    n = len(wp.status(bundle)["signers"])
    return "UNSIGNED" if n == 0 else "PROVISIONAL" if n == 1 else "DUAL_SIGNED"


# ---- BOOK rack --------------------------------------------------------------------------------------------
def _coord(seat, cell, color):
    _, x, y = cell.split("_")
    return {"seat": seat, "cell": cell, "x": int(x), "y": int(y), "color": color}


def _beat_seats(beat):
    return [_coord(c["seat"], c["claim"]["cell"], c["claim"]["color"]) for c in beat["claims"]]


def _scene_items(key):
    path, extra = PLAYS[key]
    eng = mm.MangaMassSearch(mm.panels_from_play(path, extra), area_source="stand-in from line length (no panel-layout data)")
    items = []
    for i, s in enumerate(eng.scenes(), 1):
        items.append({
            "id": "drama:%s:%d" % (key, i), "category": "DRAMA_FILM", "title": s["scene_title"],
            "titlePersonaPair": s["key"], "bubbleMass": s["total_mass"], "isProvisional": True, "provisionalNote": PROV_NOTE,
            "silhouetteRatio": {"a": s["mass_share_A"], "b": s["mass_share_B"], "unsidedShare": s["unsided_mass_share"]},
            "fikuGridCoords": [], "signatureStatus": "NOT_APPLICABLE", "sourcePath": str(path.relative_to(ROOT))})
    return items


def book_rack(category=None, min_mass=None):
    plan = tp.build()
    bundle = json.load(open(BUNDLE, encoding="utf-8"))
    items = [{
        "id": "paper:genesis-mesh-whitepaper-0.1", "category": "WHITEPAPER", "title": bundle["title"],
        "titlePersonaPair": "(%s) : (0)" % bundle["title"], "bubbleMass": None, "isProvisional": True, "provisionalNote": PROV_NOTE,
        "silhouetteRatio": None, "fikuGridCoords": [], "signatureStatus": signature_status(bundle),
        "signerKeyIds": wp.status(bundle)["signers"], "sourcePath": str(BUNDLE.relative_to(ROOT))}]
    items += _scene_items("banquet") + _scene_items("second")
    items.append({
        "id": "film:title-call", "category": "DRAMA_FILM", "title": "タイトルコール七拍(第1拍の配置)",
        "titlePersonaPair": "(タイトルコール七拍) : (%d)" % len(plan["beats"][0]["claims"]), "bubbleMass": None, "isProvisional": True,
        "provisionalNote": PROV_NOTE, "silhouetteRatio": None, "fikuGridCoords": _beat_seats(plan["beats"][0]),
        "signatureStatus": "NOT_APPLICABLE", "sourcePath": "docs/title_call/title_call_plan.json"})
    items.append({
        "id": "film:package", "category": "DRAMA_FILM", "title": "一文字の差 — decks, audio and Unity data",
        "titlePersonaPair": "(一文字の差 パッケージ) : (20)", "bubbleMass": None, "isProvisional": True, "provisionalNote": PROV_NOTE,
        "silhouetteRatio": None, "fikuGridCoords": [], "signatureStatus": "NOT_APPLICABLE", "sourcePath": "docs/decks", "assets": assets()})
    for i in items:
        i.setdefault("assets", [])
        i.setdefault("signerKeyIds", [])
    out = [i for i in items if category in (None, i["category"])]
    if min_mass is not None:
        out = [i for i in out if i["bubbleMass"] is not None and i["bubbleMass"] >= min_mass]
    return out                                      # GOSPEL and APOCALYPSE are empty: no such corpus is stored yet


# ---- assets, unity data, overlay ring ----------------------------------------------------------------------
def _asset(kind, rel, detail):
    p = ROOT / rel
    data = p.read_bytes()
    return {"kind": kind, "path": rel, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "detail": detail}


def _slides(rel):
    with zipfile.ZipFile(ROOT / rel) as z:
        return sum(1 for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))


def assets():
    out = []
    for rel in ("docs/decks/01_long_table.pptx", "docs/decks/02_two_silhouettes.pptx", "docs/decks/03_two_signatures.pptx"):
        out.append(_asset("DECK_PPTX", rel, "slides=%d" % _slides(rel)))
    n = len(tcm.build_tracks()[0]["luna"].notes) - 14
    out.append(_asset("MIDI_STANDARD", "docs/title_call/audio/title_call_luna.mid", "luna seat notes=%d rule=%.1f cells (standard, 50%% of 70)" % (n, tcm.THIN_DISTANCE)))
    out.append(_asset("MIDI_OPTION", "docs/title_call/audio/title_call_luna_dense_3p0.mid", "dense option, 3.0 cells"))
    out.append(_asset("MIDI_OPTION", "docs/title_call/audio/title_call_luna_ambient_4p0.mid", "ambient option, 4.0 cells"))
    out.append(_asset("MIDI_ALL", "docs/title_call/audio/title_call_draft_all.mid", "5 tracks, 63.1 s"))
    out.append(_asset("UNITY_JSON", "datasets/teaching_corpus/unity_webgl_coords.json", "unity-webgl-coords/1, provisional"))
    out.append(_asset("COORDS_JSON", "datasets/teaching_corpus/fiku_7beats_coords.json", "fiku-7beats-coords/1, provisional"))
    return out


def overlay_ring(inp=None):
    """Value of the GUI's circular ring: the multi-exposure blend ratio (panel layer vs. script layer).
    Without a biosignal opt-in it is a labelled demo constant; with opt-in it is the gaze-dwell panel weight only (HRV is ignored in v1)."""
    if inp is None:
        return {"value": 0.5, "label": "DEMO", "isProvisional": True, "note": "仮: no measurement; fixed demo value"}
    o = bmi_presentation(inp)
    return {"value": o["panelWeight"], "label": "OPT-IN (gaze only)", "isProvisional": True,
            "note": "仮: panel weight from gaze dwell; no heart-rate synchrony is computed in v1"}


# ---- channels (zapping) ----------------------------------------------------------------------------------
CHANNELS_JSON = ROOT / "datasets/teaching_corpus/channels.json"


def _channels():
    return json.load(open(CHANNELS_JSON, encoding="utf-8"))["channels"]


def _door(ch, items, status, offline):
    """ChannelDoorState and the reason. A closed gate stays closed in offline mode (luna-6 never bypasses the signature gate)."""
    if ch["gate"] == "dual_signed" and status != "DUAL_SIGNED":
        return "NO_ENTRY", "gate: opens only when the white paper has two valid signatures (now %s)" % status
    if not items:
        return "ZZZ", "no items are stored in %s yet" % ch["category"]
    if not offline and any(i["signatureStatus"] == "PROVISIONAL" for i in items):
        return "DO_NOT_DISTURB", "one valid signature present: a signing ceremony is in progress, an edit would void it"
    return "AVAILABLE", ""


def _channel_rows(offline):
    all_items = book_rack()
    status = signature_status(json.load(open(BUNDLE, encoding="utf-8")))
    rows = []
    for ch in _channels():
        items = [i for i in all_items if i["category"] == ch["category"]]
        door, why = _door(ch, items, status, offline)
        rows.append((ch, items, door, why))
    return rows


def channel_dock(offline=False):
    return [{"channelId": ch["id"], "label": ch["label"], "theme": ch["theme"], "polyhedron": ch["polyhedron"], "category": ch["category"],
             "doorState": door, "doorReason": why} for ch, _, door, why in _channel_rows(offline)]


def zap_channel(channel_id, offline=False):
    if not 1 <= channel_id <= 19:
        raise ValueError("channelId must be 1..19")
    ch, items, door, why = _channel_rows(offline)[channel_id - 1]
    return {"channelId": ch["id"], "label": ch["label"], "theme": ch["theme"], "polyhedron": ch["polyhedron"], "filmBeat": ch["film_beat"],
            "category": ch["category"], "doorState": door, "doorReason": why,
            "items": items if door in ("AVAILABLE", "DO_NOT_DISTURB") else [], "isProvisional": True}


# ---- FIKU beats -------------------------------------------------------------------------------------------
def fiku_beat(beat_index):
    plan = tp.build()
    if not 1 <= beat_index <= len(plan["beats"]):
        raise ValueError("beatIndex must be 1..%d" % len(plan["beats"]))
    b = plan["beats"][beat_index - 1]
    cue = {c["kind"]: c["text"] for c in plan["cues"] if c["beat"] == beat_index}
    ub = uc.build()["beats"][beat_index - 1]
    return {"beatIndex": beat_index, "shape": b["shape"], "bpm": b["bpm"], "bars": b["bars"], "startS": b["start_s"],
            "lengthS": b["length_s"], "seats": _beat_seats(b), "titleChar": cue.get("title_char"),
            "subtitle": cue.get("subtitle"), "isProvisional": True,
            "kelvinA": ub["kelvin"]["A"], "kelvinB": ub["kelvin"]["B"],
            "unitySeats": [{"seat": x["seat"], "side": x["side"], "x": x["position"]["x"], "y": x["position"]["y"],
                            "z": x["position"]["z"], "motionKind": x["motion"]["kind"], "kelvin": x["kelvin"]} for x in ub["seats"]]}


def stream_fiku_beat(beat_index):
    for i in range(beat_index, 8):
        yield fiku_beat(i)


def coords_json():
    plan = tp.build()
    return {"format": "fiku-7beats-coords/1", "grid": "8x6 gridnode/1 cells", "anchors": {"ルナ": "L_3_2", "レニア・フェアリー": "G_6_4"},
            "bpm_ramp": "proposal from the project notes (90 -> 140)", "total_s": plan["total_s"], "isProvisional": True,
            "claims_are": plan["claims_are"],
            "beats": [dict({k: b[k] for k in ("beat", "shape", "bpm", "bars", "start_s", "length_s", "arrangement_root")},
                           seats=_beat_seats(b)) for b in plan["beats"]],
            "events": plan["events"], "cues": plan["cues"]}


def write_coords(path=COORDS_JSON):
    pathlib.Path(path).write_text(json.dumps(coords_json(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---- BMI presentation mapping -----------------------------------------------------------------------------
class BmiConsentError(ValueError):
    pass


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def bmi_presentation(inp, base_bpm=90):
    if not isinstance(inp, dict) or inp.get("consent") is not True:
        raise BmiConsentError("biosignal input needs explicit consent=true; the default experience works without it")
    for k in ("gazeDwellPanelMs", "gazeDwellTextMs", "alphaPower", "betaPower", "thetaPower", "hrvRmssdMs"):
        v = inp.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0):
            raise ValueError("%s must be a finite number >= 0" % k)
    if isinstance(base_bpm, bool) or not isinstance(base_bpm, int):
        raise ValueError("baseBpm must be an integer")
    base_bpm = _clamp(base_bpm, 90, 140)
    p, t = inp.get("gazeDwellPanelMs"), inp.get("gazeDwellTextMs")
    weight = _clamp(p / (p + t), 0.2, 0.8) if p is not None and t is not None and p + t > 0 else 0.5
    theta = round(_clamp(THETA + 0.10 * (weight - 0.5), 0.10, 0.20), 4)
    a, b, th = inp.get("alphaPower"), inp.get("betaPower"), inp.get("thetaPower")
    tot = (a or 0) + (b or 0) + (th or 0) if None not in (a, b, th) else 0
    ratio = (b / tot) if tot > 0 else 1 / 3
    offset = round(_clamp(16 * (ratio - 1 / 3), -8, 8))
    return {"panelWeight": round(weight, 4), "massThreshold": theta, "bpm": _clamp(base_bpm + offset, 90, 140),
            "isProvisional": True,
            "provisionalNote": "仮: 係数(0.10, 16)と範囲は暫定。ガゼ滞留のみがパネル重みを決める。帯域パワーは数値としてBPMの小さな増減に使うだけで、状態の推定はしない。HRVは受け取るが v1 では使わない。",
            "storedRaw": False}


# ---- the whitelist runner ---------------------------------------------------------------------------------
def _freedom(p):
    c = freedom.counts(p.get("entries", []), p.get("papers", []), p.get("min_signers", 2))
    return freedom.level(c)


def _scenes(p):
    key = p.get("play")
    if key not in PLAYS:
        raise ValueError("play must be one of %s" % sorted(PLAYS))
    path, extra = PLAYS[key]
    return mm.MangaMassSearch(mm.panels_from_play(path, extra), area_source="stand-in from line length (no panel-layout data)").scenes()


FUNCTIONS = {
    "freedom_level": _freedom,
    "manga_mass_scenes": _scenes,
    "book_rack": lambda p: book_rack(p.get("category"), p.get("minMass")),
    "fiku_beat": lambda p: fiku_beat(p["beatIndex"]),
    "bmi_presentation": lambda p: bmi_presentation(p["input"], p.get("baseBpm", 90)),
    "overlay_ring": lambda p: overlay_ring(p.get("input")),
    "channel_dock": lambda p: channel_dock(bool(p.get("offline", False))),
    "zap_channel": lambda p: zap_channel(p["channelId"], bool(p.get("offline", False))),
}


def run(name, payload):
    """Runs one whitelisted function on a JSON payload; returns result, hashes of input and output, and whether a second run matched."""
    if name not in FUNCTIONS:
        raise KeyError("function %r is not on the whitelist" % name)
    try:
        canon(payload)
    except (TypeError, ValueError):
        raise ValueError("payload must be plain JSON") from None
    first = FUNCTIONS[name](json.loads(canon(payload)))
    second = FUNCTIONS[name](json.loads(canon(payload)))
    return {"function": name, "result": first, "input_sha256": sha(payload), "output_sha256": sha(first),
            "reproduced_in_process": sha(first) == sha(second), "network": False}
