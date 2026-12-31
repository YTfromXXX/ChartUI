import copy
import importlib.util
import json
import pathlib
import shutil
import subprocess
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hs", NS / "unity/humanoid_spec.py")
hs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hs)
SPEC = hs.load()


def mutated(edit):
    s = copy.deepcopy(SPEC)
    edit(s)
    return s


def test_the_shipped_spec_passes_every_check_and_is_provisional():
    assert hs.check(SPEC) is True and SPEC["isProvisional"] is True and "No Unity project exists" in SPEC["note"]
    assert SPEC["rig"]["type"] == "unity-humanoid" and SPEC["rig"]["gem"] == "gemBlue" and SPEC["rig"]["gemHex"]["base"] == "#2E6BE6"
    assert set(SPEC["characters"]) == {"psych_nurse", "weather_forecaster"} and all(c["engine"] == "luna-6" for c in SPEC["characters"].values())
    assert SPEC["characters"]["psych_nurse"]["label"] == "心理テストナース" and SPEC["characters"]["weather_forecaster"]["label"] == "天気予報士"


def test_nothing_in_the_spec_diagnoses_or_claims_live_data():
    assert "診断ではありません" in SPEC["characters"]["psych_nurse"]["lines"]["provisional"]
    assert "DEMO" in SPEC["characters"]["weather_forecaster"]["lines"]["provisional"]
    assert "never interprets or diagnoses" in SPEC["characters"]["psych_nurse"]["role"] and "DEMO or not live" in SPEC["characters"]["weather_forecaster"]["role"]


def test_every_motion_respects_limits_speeds_and_returns_home():
    assert len(SPEC["motions"]) == 9 and "umbrella_hold" in SPEC["motions"]
    for name, m in SPEC["motions"].items():
        for bone, axes in m["tracks"].items():
            assert bone in hs.HUMAN_BONES
    assert SPEC["motions"]["idle_breathe"]["loop"] is True and SPEC["motions"]["listen_tilt"].get("hold") is True
    assert SPEC["limits"]["maxAngularSpeedDegPerS"] <= 180 and SPEC["limits"]["maxBlendshapeWeight"] <= 0.8


@pytest.mark.parametrize("edit,needle", [
    (lambda s: s["limits"]["bones"].update(Tail={"x": [0, 1], "y": [0, 1], "z": [0, 1]}), "unknown bone"),
    (lambda s: s["limits"]["bones"]["Head"].update(x=[10, -10]), "inverted"),
    (lambda s: s["expressions"]["smile_soft"].update(mouthSmileLeft=0.9), "weight"),
    (lambda s: s["expressions"]["smile_soft"].update(mouthSmileLeft=-0.1), "weight"),
    (lambda s: s["expressions"]["smile_soft"].update(tongueOut=0.2), "unknown blendshape"),
    (lambda s: s["expressions"]["smile_soft"].update(mouthSmileLeft=0.8, mouthSmileRight=0.3), "lopsided"),
    (lambda s: s["motions"]["greet"]["tracks"]["RightUpperArm"]["z"].__setitem__(1, [1300, -65]), "strictly"),
    (lambda s: s["motions"]["greet"]["tracks"]["RightUpperArm"]["z"].__setitem__(1, [500, -150]), "limit"),
    (lambda s: s["motions"]["greet"]["tracks"]["RightUpperArm"]["z"].__setitem__(1, [100, -65]), "speed"),
    (lambda s: s["motions"]["greet"]["tracks"]["RightUpperArm"]["z"].__setitem__(-1, [1800, 10]), "rest pose"),
    (lambda s: s["motions"]["idle_breathe"]["tracks"]["Chest"]["x"].__setitem__(-1, [4000, 1.0]), "end where it starts"),
    (lambda s: s["motions"]["greet"].update(durationMs=100), "duration"),
    (lambda s: s["motions"]["greet"]["tracks"].update(Hips={"x": [[0, 0], [1800, 0]]}), "no limit entry"),
    (lambda s: s["events"]["ready"].update(motion="moonwalk"), "unknown expression or motion"),
    (lambda s: s["events"]["ready"].update(line="missing"), "needs line"),
    (lambda s: s["reducedMotion"]["allowedMotions"].append("moonwalk"), "unknown motion"),
    (lambda s: s["gaze"].update(eyeMaxDeg=60), "gaze"),
    (lambda s: s["characters"]["psych_nurse"].update(engine="candy"), "luna-6"),
    (lambda s: s["characters"]["psych_nurse"]["lines"].update(ready="あ" * 29), "28"),
    (lambda s: s["blink"].update(intervalMs=[100, 200]), "blink interval"),
])
def test_the_validator_catches_bad_specs(edit, needle):
    with pytest.raises(hs.SpecError, match=needle):
        hs.check(mutated(edit))


def test_events_cover_every_state_the_monitor_bridge_can_produce():
    # monitor.state values and the events eventFor() returns in monitor_bridge.js
    for ev in ("loading", "ready", "blocked", "error", "provisional", "point", "idle", "answer_taken", "forecast_umbrella"):
        assert ev in SPEC["events"], ev
    assert SPEC["events"]["blocked"]["expression"] == "apology" and SPEC["events"]["ready"]["motion"] == "greet"
    assert SPEC["reducedMotion"]["allowedMotions"] == ["idle_breathe"] and SPEC["reducedMotion"]["captionsAlwaysOn"] is True


def test_the_lighting_notes_use_the_gemblue_rim_and_the_budget_is_small():
    assert SPEC["lighting"]["rimLight"]["color"] == "#8FB4FF" and SPEC["budget"]["characters"] == 2 and SPEC["budget"]["webglTargetFps"] <= 30


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_monitor_bridge_node_tests():
    r = subprocess.run(["node", "--test", "test/bridge.test.js"], cwd=NS / "monitor", capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "iframeAttrs" in (NS / "monitor/monitor_bridge.js").read_text()


def test_the_aqua_garden_scene_is_a_target_not_a_claim():
    sc = SPEC["scenes"]["aqua_garden"]
    assert sc["character"] in SPEC["characters"] and sc["variant"] == {"wings": True, "gem": "gemBlue", "umbrella": True, "underwater": True}
    assert "no model or service has been chosen or run" in sc["note"] and "unverified" in sc["imageTools"] and "DEMO label always visible" in sc["popup"]
    assert SPEC["events"]["forecast_umbrella"]["motion"] == "umbrella_hold"
