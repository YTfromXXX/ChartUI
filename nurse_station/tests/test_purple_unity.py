import copy
import importlib.util
import json
import pathlib
import re
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]


def _load(rel, name):
    s = importlib.util.spec_from_file_location(name, NS / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


pu, pm = _load("deck/purple_unity.py", "purple_unity"), _load("deck/purple_monitor.py", "purple_monitor")
U = pu.load()
MON = json.loads((NS / "play/purple_back_monitor.json").read_text(encoding="utf-8"))


def test_spec_is_valid_and_matches_the_monitor_spec_and_the_browser_drawing():
    assert pu.check(U, MON) is True
    css = re.search(r"<style>(.*?)</style>", pm.build_html(), re.S).group(1)
    kf = re.search(r"@keyframes fade\{(.*?)\}\s*\.m1", css, re.S).group(1) if "@keyframes fade{" in css else ""
    pcts = [int(x) for x in re.findall(r"(\d+)%\{opacity", css)]
    vals = [int(x) for x in re.findall(r"%\{opacity:(\d)\}", css)]
    assert pcts == pu.KEY_P == U["timing"]["keyframes_percent"] and vals == pu.KEY_V == U["timing"]["keyframe_values"]
    assert pm.SLOT_S == pu.SLOT and pm.LOOP_S == pu.LOOP and len(pm.MOTIFS) == pu.MOTIFS == U["timing"]["motifs"]
    assert pm.VERTEBRAE == [m for m in U["meshes"] if m["id"] == "vertebra"][0]["count"] and pm.ARCHES * 2 == [m for m in U["meshes"] if m["id"] == "skull_arch"][0]["count"]


def test_reference_timing_function_is_slow_bounded_and_never_exceeds_one_in_total():
    dt = 0.05
    ts = [i * dt for i in range(int(170 / dt))]
    slope = U["timing"]["max_opacity_slope_per_second"]
    for k in range(8):
        prev = pu.opacity(k, 0)
        for t in ts[1:]:
            cur = pu.opacity(k, t)
            assert 0 <= cur <= 1 and abs(cur - prev) / dt <= slope + 1e-6
            prev = cur
    for t in ts:
        vis = [pu.opacity(k, t) for k in range(8)]
        assert sum(vis) <= 1 + 1e-9 and sum(1 for v in vis if v > 0) <= 2


def test_reference_values_at_the_sample_times_and_the_deep_breath_between_motifs():
    assert [round(pu.opacity(0, t), 3) for t in (0, 1.2, 2.4, 5, 8, 9.2, 10, 10.2, 12.4)] == [0.0, 0.5, 1.0, 1.0, 1.0, 0.5, 0.167, 0.083, 0.0]
    assert [round(pu.opacity(1, t), 3) for t in (0, 9.9, 10, 10.2, 12.4)] == [0.0, 0.0, 0.0, 0.083, 1.0]
    lo = min(sum(pu.opacity(k, t) for k in range(8)) for t in [10 + i * 0.01 for i in range(60)])
    assert lo < 0.2                                                                                     # the image passes through the base drawing, a slow breath
    assert pu.opacity(5, 3.0, reduced=True) == 0.0 and pu.opacity(0, 3.0, reduced=True) == 1.0 and pu.opacity(0, 0, reduced=True) == 1.0
    assert pu.opacity(0, 80) == pu.opacity(0, 0) == 0.0 and pu.opacity(0, 82.4) == 1.0
    with pytest.raises(pu.UnitySpecError):
        pu.opacity(8, 0)


def test_budgets_and_counts_hold_and_the_markdown_is_current():
    tris = sum(m["count"] * m["tris_each"] for m in U["meshes"])
    assert tris == 300 + 24 * 64 + 48 * 24 + 2 * 96 + 10 * 90 + 2 == 4082 and tris <= U["budgets_provisional"]["triangles_max"]
    assert len(U["meshes"]) <= U["budgets_provisional"]["draw_calls_max"] and 8 * 1024 * 1024 * 4 / 1e6 <= U["budgets_provisional"]["texture_memory_mb_max"]
    assert (NS / "docs/purple_unity_spec.md").read_text(encoding="utf-8") == pu.markdown(U)
    md = pu.markdown(U)
    assert "Unity では、何も作っていません" in md and "_MotifArray" in md and "| 10.2 | 0.083 | 0.083 |" in md


def test_the_driver_forbids_storage_network_camera_and_microphone_and_there_is_no_third_party_asset():
    assert {"PlayerPrefs", "File I/O", "UnityWebRequest", "WebCamTexture", "Microphone"} == set(U["driver"]["forbidden"])
    assert U["bake"]["third_party_assets"] is False and U["bake"]["status"] == "手順のみ(未実施)" and U["engine"]["status"] == "設計のみ"
    assert [t["id"] for t in U["tests"]] == ["t_timing", "t_slope", "t_sum", "t_pause", "t_reduced", "t_golden", "t_budget"]
    assert "顔の描画" in U["non_goals"] and "裸や血の表現" in U["non_goals"]


@pytest.mark.parametrize("edit,needle", [
    (lambda u: u["engine"].update(status="完成"), "design only"), (lambda u: u["engine"].update(vfx_graph="使う"), "design only"),
    (lambda u: u["meshes"][1].update(count=12), "mesh counts"), (lambda u: u["meshes"][1].update(tris_each=5000), "triangle budget"),
    (lambda u: u["budgets_provisional"].update(texture_memory_mb_max=10), "memory"), (lambda u: u["budgets_provisional"].update(draw_calls_max=3), "draw call"),
    (lambda u: u["shader"]["properties"].pop(), "shader properties"), (lambda u: u["shader"]["properties"][4].update(default=9), "inside its range"),
    (lambda u: u["timing"].update(slot_seconds=5), "timing matches"), (lambda u: u["timing"].update(flashes_per_second=2), "timing matches"),
    (lambda u: u["timing"].update(max_opacity_slope_per_second=2.0), "ramp and slope"), (lambda u: u["timing"].update(ramp_seconds=0.5), "ramp and slope"),
    (lambda u: u["driver"]["forbidden"].remove("UnityWebRequest"), "driver forbids"), (lambda u: u["bake"].update(third_party_assets=True), "bake"),
    (lambda u: u["tests"].pop(), "seven tests"), (lambda u: u["guards"].pop(), "guards, non-goals"), (lambda u: u.update(note="spec"), "must state"),
    (lambda u: u["meshes"][0].update(note="血の表現"), "banned"),
])
def test_checker_rejects_unsafe_variants(edit, needle):
    u = copy.deepcopy(U)
    edit(u)
    with pytest.raises(pu.UnitySpecError, match=needle):
        pu.check(u, MON)


def test_touch_ripple_reference_is_small_slow_starts_from_rest_and_the_gate_ignores_quick_touches():
    T = pu.TOUCH
    assert pu.ripple_offset(0.05, 0) == 0.0 and pu.ripple_offset(0.05, -1) == 0.0 and pu.ripple_offset(0.05, 3.01) == 0.0 and pu.ripple_offset(-0.1, 1) == 0.0
    peak_off = peak_speed = 0.0
    for i in range(0, 501, 2):
        d = i * 0.001
        prev = pu.ripple_offset(d, 0)
        for j in range(1, 3001, 2):
            cur = pu.ripple_offset(d, j * 0.001)
            peak_off = max(peak_off, abs(cur))
            peak_speed = max(peak_speed, abs(cur - prev) / 0.002)
            prev = cur
    assert peak_off <= T["amplitude"] and peak_speed <= U["touch"]["max_displacement_speed_uv_per_s"] and T["speed"] / T["wavelength"] <= U["touch"]["max_wave_hz"] <= 1.0
    assert abs(pu.tint(0)) == 0 and abs(pu.tint(3.0)) < 1e-12 and abs(pu.tint(1.5) - T["tint_peak"]) < 1e-12 and max(pu.tint(a * 0.01) for a in range(301)) <= T["tint_peak"] + 1e-12
    assert max(abs(pu.tint(a * 0.01) - pu.tint((a + 1) * 0.01)) / 0.01 for a in range(299)) <= U["touch"]["max_tint_slope_per_s"]
    g = pu.TouchGate()
    assert [g.try_accept(x) for x in (0, 0.5, 0.99, 1.0, 1.4, 2.0)] == [True, False, False, True, False, True]


def test_touch_spec_moves_lines_only_and_never_the_silhouette_nor_any_mark_of_injury():
    tc = U["touch"]
    assert tc["layers_affected"] == ["column", "arches", "motifs"] and tc["never_affected"] == ["silhouette"] and tc["reduced_motion"] == "tint only"
    assert tc["input"] == {"kind": "uv point", "stored": False, "sent": False} and len(tc["never"]) == 5 and "へこみ、痕、あざ、傷、血の色" in tc["never"][0]
    blob = json.dumps({k: v for k, v in tc.items() if k not in ("never", "note")}, ensure_ascii=False)
    for w in ("血", "痕", "あざ", "傷", "へこみ", "噛", "つね", "肌", "裸"):
        assert w not in blob, w
    assert [p["name"] for p in U["shader"]["properties"]][-3:] == ["_TouchPos", "_TouchAge", "_TouchTint"]
    assert "触れたときの反応(やさしい波)" in pu.markdown(U) and (NS / "docs/purple_unity_spec.md").read_text(encoding="utf-8") == pu.markdown(U)


@pytest.mark.parametrize("edit,needle", [
    (lambda u: u["touch"].update(amplitude_uv=0.05), "match the reference"), (lambda u: u["touch"].update(attack_seconds=0.0), "match the reference"), (lambda u: u["touch"].update(kind="bite"), "ripple"),
    (lambda u: u["touch"].update(max_wave_hz=3.0), "slow, small and gentle"), (lambda u: u["touch"].update(max_displacement_speed_uv_per_s=0.001), "slowly enough"), (lambda u: u["touch"].update(max_tint_slope_per_s=0.001), "slowly enough"),
    (lambda u: u["touch"].update(layers_affected=["silhouette", "column"]), "lines only"), (lambda u: u["touch"].update(never_affected=[]), "lines only"), (lambda u: u["touch"].update(reduced_motion="wave"), "lines only"),
    (lambda u: u["touch"]["input"].update(stored=True), "lines only"), (lambda u: u["touch"]["never"].pop(), "lines only"), (lambda u: u["touch"].update(what="肌にあざを描く"), "banned wording in touch"),
    (lambda u: u["shader"]["properties"].pop(), "shader properties"),
])
def test_touch_checker_rejects_unsafe_variants(edit, needle):
    u = copy.deepcopy(U)
    edit(u)
    with pytest.raises(pu.UnitySpecError, match=needle):
        pu.check(u, MON)


def test_a_mismatch_with_the_monitor_spec_is_caught():
    mon = copy.deepcopy(MON)
    mon["layers"][1]["count"] = 20
    with pytest.raises(pu.UnitySpecError, match="monitor spec layers"):
        pu.check(U, mon)
    mon = copy.deepcopy(MON)
    mon["loop"]["slot_seconds"] = 12
    with pytest.raises(pu.UnitySpecError, match="monitor loop"):
        pu.check(U, mon)
