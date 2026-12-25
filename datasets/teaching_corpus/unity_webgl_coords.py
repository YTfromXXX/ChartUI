"""Unity WebGL scene data for the title call (JSON only; no Unity project or build is part of this repository).

Every number is a design proposal (仮) unless it is a fact about the grid or about water's refractive index.
Coordinates: Unity is left-handed, Y up, metres. Cell x 0..7 -> X = -7 + 2x; cell row y 0..5 -> Z = -5 + 2y (2.0 m spacing).
Height: silhouette-A seats float (sine, 0.5..2.5 m), silhouette-B seats pulse with the beat (0.0..1.2 m). The octave link is the same rule
the MIDI uses: cell row < 3 is the high octave. The title call has no bubble mass (that belongs to script scenes), so `mass_link` is null.
Colour temperature runs 7500 -> 9000 K for A and 3400 -> 2800 K for B across the seven beats; RGB comes from a standard
blackbody approximation (Tanner Helland), clamped to 0..255.
"""
import json
import math
import pathlib

from . import mentesearch_main as msm
from . import shell_architect as sa
from . import unity_wardrobe as uw
from . import title_call_plan as tp

FORMAT = "unity-webgl-coords/1"
OUT = pathlib.Path(__file__).resolve().parent / "unity_webgl_coords.json"
HERB, FLOWER = msm.seats()
SIDE = {**{s: "A" for s in HERB}, **{s: "B" for s in FLOWER}}


def kelvin_rgb(k):
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    return [int(max(0, min(255, round(v)))) for v in (r, g, b)]


def position(cell, y=0.0):
    _, x, row = cell.split("_")
    return {"x": float(-7 + 2 * int(x)), "y": float(y), "z": float(-5 + 2 * int(row))}


def motion(seat, cell, bpm, index):
    side, row = SIDE[seat], int(cell.split("_")[2])
    anchor = seat in tp.ftc.ANCHORS
    if side == "A":
        centre, amp = (1.5, 1.0) if anchor else ((2.0 if row < 3 else 1.0), 0.5)
        return {"kind": "float_sine", "center_y": centre, "amp_y": amp, "range_y": [centre - amp, centre + amp],
                "freq_hz": round(bpm / 60 / 4, 4), "phase_turns": round(index / 20, 4)}
    peak = 1.2 if (anchor or row < 3) else 0.8
    return {"kind": "beat_pulse", "base_y": 0.0, "peak_y": peak, "pulse_hz": round(bpm / 60, 4), "decay": "exponential"}


def build():
    plan = tp.build()
    beats, order = [], list(msm.seats()[0]) + list(msm.seats()[1])
    for b in plan["beats"]:
        k_a, k_b = 7500 + 250 * (b["beat"] - 1), 3400 - 100 * (b["beat"] - 1)
        seats = []
        for i, c in enumerate(sorted(b["claims"], key=lambda c: order.index(c["seat"]))):
            seat, cell = c["seat"], c["claim"]["cell"]
            side = SIDE[seat]
            m = motion(seat, cell, b["bpm"], i)
            seats.append({"seat": seat, "side": side, "anchor": seat in tp.ftc.ANCHORS, "cell": cell,
                          "position": position(cell, m.get("center_y", m.get("base_y"))), "motion": m,
                          "emission_hex": "#00E5FF" if side == "A" else "#FFB300",
                          "kelvin": k_a if side == "A" else k_b})
        beats.append({"beat": b["beat"], "shape": b["shape"], "bpm": b["bpm"], "start_s": b["start_s"], "length_s": b["length_s"],
                      "kelvin": {"A": k_a, "B": k_b}, "rgb": {"A": kelvin_rgb(k_a), "B": kelvin_rgb(k_b)}, "seats": seats})
    events = []
    for e in plan["events"]:
        events.append({"beat": e["beat"], "seat": e["seat"], "kind": e["kind"], "start_s": e["start_s"], "end_s": e["end_s"],
                       "from": position(e["from"]) if e["from"] else None, "to": position(e["to"])})
    return {
        "format": FORMAT, "isProvisional": True,
        "note": "仮: all colours, coefficients and motion numbers are design proposals; the grid mapping and water's refractive index are the only fixed facts",
        "coordinate_system": {"handedness": "left (Unity)", "up": "Y", "units": "metres", "X": "-7 + 2*cell_x (cell_x 0..7)", "Z": "-5 + 2*cell_row (row 0..5)",
                              "octave_link": "cell row < 3 = high octave of the MIDI note; Luna F5/F4, Lenia A4/A3"},
        "mass_link": None, "mass_link_note": "the title call has no bubble mass; script scenes carry it (see the BOOK rack)",
        "anchors": {"ルナ": "L_3_2", "レニア・フェアリー": "G_6_4"},
        "palette": {"A": {"emission": "#00E5FF", "rim": "#D4AF37", "kelvin": [7500, 9000]},
                    "B": {"core": "#FFB300", "circuit": "#00FF9D", "kelvin": [2800, 3400]},
                    "abyss": {"base": "#0B3B24"}},
        "shader": {
            "luna_skin_passes": [
                {"layer": 1, "name": "base_skin", "sss": True, "sss_radius_mm": 3.0, "translucency": 0.6},
                {"layer": 2, "name": "water_caustics_bubbles", "ior_water": 1.33, "refraction_strength": 0.35, "caustic_scale": 1.2,
                 "caustic_speed": 0.4, "bubble_density": 0.3, "ambient_particles": ["bubbles", "small_fish"]},
                {"layer": 3, "name": "gold_shell_ornament", "metallic": 0.9, "smoothness": 0.8, "tint": "#D4AF37", "pearl": "#F2EFE6"}],
            "lenia_emission_layers": [
                {"layer": 1, "name": "amber_core", "color": "#FFB300", "intensity": 1.5},
                {"layer": 2, "name": "circuit_lines", "color": "#00FF9D", "intensity": 2.0, "pulse_sync": "beat"}],
            "abyss_layer": {"base": "#0B3B24", "glow_nodes": 3, "node_layout": "triangle", "node_uv": [[0.5, 0.58], [0.46, 0.50], [0.54, 0.50]]}},
        "skin_triggers": [
            {"film_beat": 7, "skin": 1, "view": "outside observer", "shader_switch": "abyss_layer.node_0"},
            {"film_beat": 8, "skin": 2, "view": "signing hand", "shader_switch": "abyss_layer.node_1"},
            {"film_beat": 9, "skin": 3, "view": "ledger page", "shader_switch": "abyss_layer.node_2"}],
        "skin_triggers_note": "film beats are the 19-beat skeleton of the film, not the seven title-call beats",
        "shell_architect": sa.definitions(),
        "wardrobe": {
            "format": "wardrobe-frame/1", "manifest_env": uw.ENV, "manifest_default": "datasets/teaching_corpus/unity_wardrobe_manifest.json",
            "rig_binding": "datasets/teaching_corpus/luna_rig_spec.json#wardrobe_binding", "slots": sorted(uw.SLOTS),
            "overlay_flag": uw.FLAG,
            "overlay_rule": "while any manifest asset is applied the shader overlay layer receives overlay_flag; it is drawn apart from, and never replaces, the signature badge or a receipt status (DUAL_SIGNED belongs to signed papers only)",
            "asset_rules": "placeholder:// references, or relative paths inside StreamingAssets/Wardrobe with an allowed extension; no URLs, no absolute paths, no '..'",
            "art": "none bundled; wigs, outfits and videos are the owner's own or licensed files"},
        "channel_dock": {
            "slots": 20, "channels": [{k: c[k] for k in ("id", "label", "film_beat", "theme", "polyhedron", "category", "gate")} for c in sa.channels()["channels"]],
            "slot_20": {"name": "luna-6", "states": ["ZZZ", "AVAILABLE"]},
            "themes": sa.channels()["themes"], "note": "channel = film skeleton beat; assignments are proposals (仮)"},
        "door_hangers": {
            "states": {"AVAILABLE": {"icon": "hanger_available", "text": "AVAILABLE"}, "NO_ENTRY": {"icon": "hanger_no_entry", "text": "NO ENTRY"},
                       "DO_NOT_DISTURB": {"icon": "hanger_do_not_disturb", "text": "DO NOT DISTURB"}, "ZZZ": {"icon": "hanger_zzz", "text": "ZZZ"}},
            "art": "icon ids only; no artwork is bundled (use your own or licensed art; the 20-slot reference sheet is not reproduced)"},
        "overlay": {
            "multi_exposure": {
                "layers": [{"name": "panel_grid", "source": "manga/storyboard panel frames (own art only)"},
                           {"name": "heart_waveform", "source": "tempo map (DEMO) or, with opt-in, bmi_presentation"}],
                "blend_ratio": {"value": 0.5, "label": "DEMO", "live_source": "bmi_presentation.panelWeight (opt-in, gaze dwell only)"}},
            "braces": {"left": {"glyph": "{", "side": "A", "color": "#00E5FF"}, "right": {"glyph": "}", "side": "B", "color": "#FFB300"},
                       "meaning": "boundary brackets of silhouette A and silhouette B"},
            "heart_waveform": {"shape": "parametric_heart", "pulse_hz_from": "BPM ramp 90..140", "is_demo": True,
                               "note": "drawn from the tempo map; it is not a measurement of anyone unless the viewer opted in, and v1 ignores HRV"},
            "sig2_badge": {"states": ["UNSIGNED", "PROVISIONAL", "DUAL_SIGNED"],
                           "emblem": "the text 'Sig2' in the project's own lettering; no third-party logo art is reproduced"},
            "key_pair_slot": {"label": "Key_A x Key_B", "key_ids": [None, None], "third_party_logos": False,
                              "note": "placeholder for the two public key ids of a double signature; claims no partnership with any company"}},
        "total_s": plan["total_s"], "beats": beats, "events": events, "cues": plan["cues"]}


def write(path=OUT):
    pathlib.Path(path).write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write()
    print("written", OUT)
