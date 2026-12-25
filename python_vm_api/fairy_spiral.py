"""FairySpiral (game namespace SPIRAL_FAIRY): a deterministic FIKU operation script with two branches, built on luna-6 and fully offline.

Branch A = Luna side, cold white, inward-looking; branch B = Lenia Fairy side, amber, spiralling outward. Each branch walks the seven title-call beats
(FIKU shapes, BPM 90 -> 140) along an outward spiral over the 8x6 grid starting at its fixed anchor (Luna L_3_2, Lenia Fairy G_6_4).

Safety: nothing here performs an OS, browser or network action. The "computer use" part is DATA only: allow-listed PLAN commands with executed = false.
Biosignals: only with consent == True are gaze dwell times used (through vb.bmi_presentation); otherwise fixed DEMO values are used and the other fields are never read.
"""
import re

from python_vm_api import letter_rack, vm_bridge as vb
from python_vm_api.graphql_runtime import luna6_answer

COLS, ROWS = 8, 6
ANCHORS = {"A": ("L", 3, 2), "B": ("G", 6, 4)}
BEATS = 7
LETTERS = "SRBP"
KELVIN = {"A": "kelvinA", "B": "kelvinB"}
CELL = re.compile(r"^[GL]_[0-7]_[0-5]$")
DEMO_BMI = {"source": "DEMO", "panelWeight": 0.5, "bpmOffset": 0, "isProvisional": True}
NOTE = "simulated and provisional: a proposal for the owner to read, never executed by the server; no score and no signature status is set or changed"


def spiral(x0, y0, n):
    """The first n in-grid cells of an outward square spiral from (x0, y0): right, down, left, up with run lengths 1,1,2,2,3,3,..."""
    pts, x, y, run, d = [(x0, y0)], x0, y0, 1, 0
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    guard = 0
    while len(pts) < n and guard < 400:
        for _ in range(2):
            dx, dy = dirs[d % 4]
            for _ in range(run):
                x, y = x + dx, y + dy
                if 0 <= x < COLS and 0 <= y < ROWS and (x, y) not in pts:
                    pts.append((x, y))
                    if len(pts) == n:
                        return pts
            d += 1
        run += 1
        guard += 1
    return pts


def _bmi(bmi):
    """DEMO unless consent is exactly True. With consent the project's own bmi_presentation does the (bounded, provisional) mapping."""
    if not isinstance(bmi, dict) or bmi.get("consent") is not True:
        return dict(DEMO_BMI), 0
    p = vb.bmi_presentation(bmi, 90)
    return {"source": "OPT_IN", "panelWeight": p["panelWeight"], "bpmOffset": p["bpm"] - 90, "isProvisional": True}, p["bpm"] - 90


def _short(text, n=80):
    first = next((l.strip() for l in text.splitlines() if l.strip() and not l.startswith("[mode:")), "")
    return first[:n]


def _commands(beat, bpm):
    cmds = ["zap %d" % beat, "compile socket0", "deploy %d" % beat, "sync %d" % bpm, "emerge"]
    assert all(letter_rack.valid_command(c) for c in cmds)
    return [{"command": c, "executed": False} for c in cmds]


def script(bmi=None, cells=None):
    """The two-branch script. `cells` is the FIKU[] list (default: the two anchors); it must contain both anchors, with valid unique cells."""
    cells = list(cells) if cells is not None else ["L_3_2", "G_6_4"]
    if len(set(cells)) != len(cells) or not all(isinstance(c, str) and CELL.match(c) for c in cells):
        raise ValueError("FIKU[] must be unique cells matching ^[GL]_[0-7]_[0-5]$")
    if "L_3_2" not in cells or "G_6_4" not in cells:
        raise ValueError("FIKU[] must contain the fixed anchors L_3_2 and G_6_4")
    meta, offset = _bmi(bmi)
    branches, plan = {}, []
    for br, (pre, x0, y0) in sorted(ANCHORS.items()):
        path = spiral(x0, y0, BEATS)
        steps = []
        for i in range(BEATS):
            beat = i + 1
            f = vb.fiku_beat(beat)
            bpm = max(90, min(140, f["bpm"] + offset))
            x, y = path[i]
            cell = "%s_%d_%d" % (pre, x, y)
            ans = luna6_answer("第%d拍 %s" % (beat, f["shape"]))
            cmds = _commands(beat, bpm)
            steps.append({"step": beat, "branch": br, "beat": beat, "channelId": beat, "shape": f["shape"], "bpm": bpm, "cell": cell, "color": LETTERS[(x + y) % 4],
                          "kelvin": f[KELVIN[br]], "narration": _short(ans["text"]), "narrationMode": ans["mode"], "commands": cmds, "inFiku": cell in cells})
            for c in cmds:
                plan.append({"step": len(plan) + 1, "branch": br, "command": c["command"], "executed": False})
        branches[br] = {"name": "cold white / inward" if br == "A" else "amber / spiral outward", "anchor": "%s_%d_%d" % (pre, x0, y0), "steps": steps}
    return {"format": "fairy-spiral/1", "game": "SPIRAL_FAIRY", "bmi": meta, "fiku": cells, "branches": branches, "plan": plan,
            "isProvisional": True, "signatureStatus": "UNSIGNED", "simulated": True, "note": NOTE}
