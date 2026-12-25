import ast
import json
import pathlib
import re
import pytest

from python_vm_api import fairy_spiral as fs, letter_rack

ROOT = pathlib.Path(__file__).resolve().parents[2]
BMI = {"consent": True, "gazeDwellPanelMs": 800, "gazeDwellTextMs": 200, "alphaPower": 1.0, "betaPower": 3.0, "thetaPower": 1.0}


def test_default_script_two_branches_seven_beats_each():
    s = fs.script()
    assert s["format"] == "fairy-spiral/1" and s["game"] == "SPIRAL_FAIRY" and set(s["branches"]) == {"A", "B"}
    assert s["isProvisional"] is True and s["signatureStatus"] == "UNSIGNED" and s["simulated"] is True
    for br, anchor in (("A", "L_3_2"), ("B", "G_6_4")):
        st = s["branches"][br]["steps"]
        assert len(st) == 7 and st[0]["cell"] == anchor and s["branches"][br]["anchor"] == anchor
        assert [x["shape"] for x in st] == ["LINE", "CIRCLE", "CROSS", "TRIANGLE", "SPIRAL", "KNOT", "MOUNTAIN"]
        assert [x["bpm"] for x in st][0] == 90 and st[-1]["bpm"] == 140 and all(90 <= x["bpm"] <= 140 for x in st)
        assert all(re.match(r"^%s_[0-7]_[0-5]$" % anchor[0], x["cell"]) and x["color"] in "SRBP" and x["channelId"] == x["beat"] for x in st)
        assert len({x["cell"] for x in st}) == 7                                  # a spiral never revisits a cell
        assert all(x["narrationMode"] == "luna-6" and 0 < len(x["narration"]) <= 80 for x in st)
    a, b = s["branches"]["A"]["steps"][0], s["branches"]["B"]["steps"][0]
    assert a["kelvin"] == 7500 and b["kelvin"] != a["kelvin"] and "cold" in s["branches"]["A"]["name"] and "amber" in s["branches"]["B"]["name"]


def test_spiral_geometry_is_outward_and_inside_the_grid():
    p = fs.spiral(3, 2, 7)
    assert p == [(3, 2), (4, 2), (4, 3), (3, 3), (2, 3), (2, 2), (2, 1)]
    corner = fs.spiral(7, 5, 12)
    assert len(corner) == 12 and all(0 <= x < 8 and 0 <= y < 6 for x, y in corner) and len(set(corner)) == 12


def test_deterministic():
    assert json.dumps(fs.script(), sort_keys=True) == json.dumps(fs.script(), sort_keys=True)


def test_without_consent_the_bmi_values_are_the_fixed_demo_and_gaze_fields_are_not_read():
    base = fs.script()
    for no in (None, {}, {**BMI, "consent": False}, {**BMI, "consent": "true"}, {**BMI, "consent": 1}, "x"):
        s = fs.script(no)
        assert s["bmi"] == {"source": "DEMO", "panelWeight": 0.5, "bpmOffset": 0, "isProvisional": True}
        assert s["branches"] == base["branches"]
    class Boom(dict):
        def get(self, k, d=None):
            if k == "consent":
                return False
            raise AssertionError("a field other than consent was read without consent: " + k)
    assert fs.script(Boom())["bmi"]["source"] == "DEMO"


def test_with_consent_gaze_changes_the_weight_and_bpm_within_bounds():
    s = fs.script(BMI)
    assert s["bmi"]["source"] == "OPT_IN" and s["bmi"]["panelWeight"] == 0.8 and s["bmi"]["bpmOffset"] == 4 and s["bmi"]["isProvisional"] is True
    st = s["branches"]["A"]["steps"]
    assert st[0]["bpm"] == 94 and st[-1]["bpm"] == 140 and all(90 <= x["bpm"] <= 140 for x in st)
    with pytest.raises(ValueError):
        fs.script({"consent": True, "gazeDwellPanelMs": -5})
    assert "gaze" not in json.dumps(s).lower()                                 # the input numbers are not copied into the output


def test_plan_is_allow_listed_data_that_is_never_executed():
    s = fs.script()
    assert len(s["plan"]) == 70 and [p["step"] for p in s["plan"]] == list(range(1, 71))
    assert all(p["executed"] is False and letter_rack.valid_command(p["command"]) for p in s["plan"])
    verbs = {p["command"].split()[0] for p in s["plan"]}
    assert verbs == {"zap", "compile", "deploy", "sync", "emerge"}
    for br in s["branches"].values():
        assert all(c["executed"] is False for st in br["steps"] for c in st["commands"])
    for bad in ("rm -rf /", "zap 2; rm x", "curl http://x", "zap $(id)", "", "zap\nrm", "zap " + "x" * 50, "open https://evil"):
        assert not letter_rack.valid_command(bad), bad


def test_fiku_list_is_validated():
    assert fs.script(cells=["L_3_2", "G_6_4", "L_4_2"])["branches"]["A"]["steps"][1]["inFiku"] is True
    assert fs.script()["branches"]["A"]["steps"][1]["inFiku"] is False
    for bad in (["L_3_2"], ["G_6_4"], ["L_3_2", "G_6_4", "L_3_2"], ["L_3_2", "G_6_4", "X_1_1"], ["L_3_2", "G_6_4", "L_8_0"], ["L_3_2", "G_6_4", 5]):
        with pytest.raises(ValueError):
            fs.script(cells=bad)


def test_module_touches_no_os_browser_or_network():
    tree = ast.parse((ROOT / "python_vm_api/fairy_spiral.py").read_text(encoding="utf-8"))
    mods = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)} | {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert mods <= {"re", "python_vm_api"}, mods
