import json
import pathlib
import re
from datasets.teaching_corpus import unity_webgl_coords as uc

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = json.load(open(ROOT / "datasets/teaching_corpus/unity_webgl_coords.json", encoding="utf-8"))


def test_committed_file_matches_the_code():
    assert D == json.loads(json.dumps(uc.build(), ensure_ascii=False)) and D["isProvisional"] is True


def test_grid_to_unity_mapping_is_exact_and_unique_per_beat():
    assert D["coordinate_system"]["handedness"].startswith("left")
    for b in D["beats"]:
        pos = [(s["position"]["x"], s["position"]["z"]) for s in b["seats"]]
        assert len(b["seats"]) == 20 and len(set(pos)) == 20
        for s in b["seats"]:
            _, x, row = s["cell"].split("_")
            assert s["position"]["x"] == -7 + 2 * int(x) and s["position"]["z"] == -5 + 2 * int(row)
            assert -7 <= s["position"]["x"] <= 7 and -5 <= s["position"]["z"] <= 5


def test_anchors_never_move_in_x_or_z():
    seen = {}
    for b in D["beats"]:
        for s in b["seats"]:
            if s["anchor"]:
                seen.setdefault(s["seat"], set()).add((s["position"]["x"], s["position"]["z"]))
    assert seen == {"ルナ": {(-1.0, -1.0)}, "レニア・フェアリー": {(5.0, 3.0)}}


def test_height_ranges_follow_the_stated_bands():
    for b in D["beats"]:
        for s in b["seats"]:
            m = s["motion"]
            if s["side"] == "A":
                lo, hi = m["range_y"]
                assert m["kind"] == "float_sine" and 0.5 <= lo < hi <= 2.5
            else:
                assert m["kind"] == "beat_pulse" and 0.0 == m["base_y"] and m["peak_y"] <= 1.2
    row_low = next(s for s in D["beats"][0]["seats"] if s["side"] == "A" and not s["anchor"] and int(s["cell"].split("_")[2]) >= 3)
    row_high = next(s for s in D["beats"][0]["seats"] if s["side"] == "A" and not s["anchor"] and int(s["cell"].split("_")[2]) < 3)
    assert row_high["motion"]["center_y"] > row_low["motion"]["center_y"]          # octave link


def test_colour_temperature_ranges_and_rgb():
    ka = [b["kelvin"]["A"] for b in D["beats"]]
    kb = [b["kelvin"]["B"] for b in D["beats"]]
    assert ka == [7500, 7750, 8000, 8250, 8500, 8750, 9000] and kb == [3400, 3300, 3200, 3100, 3000, 2900, 2800]
    for b in D["beats"]:
        ra, rb = b["rgb"]["A"], b["rgb"]["B"]
        assert ra[2] >= ra[0] and rb[0] >= rb[2] and all(0 <= v <= 255 for v in ra + rb)
    assert uc.kelvin_rgb(6600) == [255, 255, 255] or max(uc.kelvin_rgb(6600)) == 255


def test_palette_hex_and_shader_facts():
    hexes = re.findall(r'"(#[0-9A-Fa-f]{6})"', json.dumps(D))
    assert {"#00E5FF", "#D4AF37", "#FFB300", "#00FF9D", "#0B3B24"} <= set(hexes)
    assert D["shader"]["luna_skin_passes"][1]["ior_water"] == 1.33
    assert len(D["shader"]["luna_skin_passes"]) == 3 and D["shader"]["abyss_layer"]["glow_nodes"] == 3
    assert len(D["skin_triggers"]) == 3 and D["mass_link"] is None


def test_events_cues_and_timing_carried_over():
    assert len(D["events"]) == 125 and abs(D["total_s"] - 63.147) < 0.01
    assert [c["text"] for c in D["cues"] if c["kind"] == "title_char"] == list("一文字の差")
    mv = next(e for e in D["events"] if e["kind"] == "move")
    assert mv["from"] is not None and mv["to"]["x"] % 2 == 1


def test_luna_rig_spec_has_19_bones_and_3_skins():
    spec = json.load(open(ROOT / "datasets/teaching_corpus/luna_rig_spec.json", encoding="utf-8"))
    groups = {k: len(v) for k, v in spec["bones"].items()}
    assert groups == {"trunk_head": 3, "fin_ears_crown": 4, "arms_hands": 6, "hair_waist": 4, "legs_swim": 2}
    allb = [b for v in spec["bones"].values() for b in v]
    assert len(allb) == 19 and len(set(allb)) == 19
    assert [s["layer"] for s in spec["skin_passes"]] == [1, 2, 3]
    assert spec["isProvisional"] is True
