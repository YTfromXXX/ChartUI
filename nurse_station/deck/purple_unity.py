#!/usr/bin/env python3
"""Reference timing function, checker and Markdown writer for play/purple_unity_spec.json (the Unity rendering specification of the gemPurple back monitor). Nothing here touches Unity. Offline.

  python deck/purple_unity.py        writes docs/purple_unity_spec.md"""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
KEY_P = [0, 3, 10, 13, 100]
KEY_V = [0, 1, 1, 0, 0]
MOTIFS, SLOT, LOOP = 8, 10, 80
TOUCH = {"duration": 3.0, "speed": 0.08, "width": 0.08, "wavelength": 0.12, "amplitude": 0.012, "min_interval": 1.0, "tint_peak": 0.1, "attack": 0.4}


class UnitySpecError(ValueError):
    pass


def opacity(k, t, reduced=False):
    """Opacity of motif k (0-7) at t seconds; the same piecewise-linear curve as the CSS keyframes of the browser preview."""
    if not 0 <= k < MOTIFS:
        raise UnitySpecError("motif index 0-7")
    if reduced:
        return 1.0 if k == 0 else 0.0
    if t < SLOT * k:
        return 0.0
    pct = ((t - SLOT * k) % LOOP) / LOOP * 100
    for i in range(len(KEY_P) - 1):
        if KEY_P[i] <= pct <= KEY_P[i + 1]:
            a, b = KEY_V[i], KEY_V[i + 1]
            return a + (b - a) * (pct - KEY_P[i]) / (KEY_P[i + 1] - KEY_P[i])
    return 0.0


def ripple_offset(dist, age):
    """Displacement (uv units) of a line at distance `dist` from the touch point, `age` seconds after the touch. Slow, small and fading; never applied to the silhouette."""
    T = TOUCH
    if age < 0 or age > T["duration"] or dist < 0:
        return 0.0
    r = T["speed"] * age
    env = math.exp(-(((dist - r) / T["width"]) ** 2))
    fade = (1 - age / T["duration"]) ** 2
    x = min(1.0, age / T["attack"])
    attack = x * x * (3 - 2 * x)                      # the wave starts from rest: no sudden jump at the touch
    return T["amplitude"] * attack * fade * env * math.sin(2 * math.pi * (dist - r) / T["wavelength"])


def tint(age):
    """Soft lilac brightness change used INSTEAD of the wave when reduced motion is on."""
    T = TOUCH
    if age < 0 or age > T["duration"]:
        return 0.0
    return T["tint_peak"] * math.sin(math.pi * age / T["duration"]) ** 2


class TouchGate:
    """Ignores touches that come sooner than min_interval after the last accepted one."""

    def __init__(self):
        self.last = None

    def try_accept(self, now):
        if self.last is None or now - self.last >= TOUCH["min_interval"]:
            self.last = now
            return True
        return False


def load(rel="play/purple_unity_spec.json"):
    return json.loads((HERE / rel).read_text(encoding="utf-8"))


def check(u, monitor=None):
    if u.get("format") != "unity-render-spec/1" or u.get("isProvisional") is not True:
        raise UnitySpecError("not a provisional unity-render-spec/1")
    for needle in ("SPECIFICATION", "Nothing is built in Unity", "provisional (仮)", "FICTIONAL", "no real person's back, no scan, no face", "flash-free", "reduced motion", "No artist's work is reproduced", "No network, no camera, no stored data"):
        if needle not in u["note"]:
            raise UnitySpecError("note must state: " + needle)
    if u["engine"]["status"] != "設計のみ" or u["engine"]["vfx_graph"].startswith("使う"):
        raise UnitySpecError("design only, no VFX Graph yet")
    by = {m["id"]: m for m in u["meshes"]}
    if by["vertebra"]["count"] != 24 or by["rib_ribbon"]["count"] != 48 or by["skull_arch"]["count"] != 10 or by["motif_plane"]["count"] != 1:
        raise UnitySpecError("mesh counts match the drawing: 24 vertebrae, 48 ribs, 10 skull halves, one motif plane")
    tris = sum(m["count"] * m["tris_each"] for m in u["meshes"])
    b = u["budgets_provisional"]
    if tris > b["triangles_max"]:
        raise UnitySpecError("the triangle budget holds: %d" % tris)
    if len(u["meshes"]) > b["draw_calls_max"]:
        raise UnitySpecError("at most one draw call per mesh kind (instanced kinds share one)")
    tex = 8 * 1024 * 1024 * 4 / 1e6
    if tex > b["texture_memory_mb_max"]:
        raise UnitySpecError("the uncompressed texture array fits the memory budget (%.1f MB)" % tex)
    s = u["shader"]
    names = [p["name"] for p in s["properties"]]
    if names != ["_BaseColor", "_LineColor", "_AccentColor", "_MotifArray", "_MotifA", "_OpacityA", "_MotifB", "_OpacityB", "_ReducedMotion", "_TouchPos", "_TouchAge", "_TouchTint"]:
        raise UnitySpecError("shader properties in order")
    for p in s["properties"]:
        if p["type"] in ("Float", "Int") and not (p["range"][0] <= p["default"] <= p["range"][1]):
            raise UnitySpecError("a default inside its range: " + p["name"])
    tm = u["timing"]
    if tm["motifs"] != MOTIFS or tm["slot_seconds"] != SLOT or tm["loop_seconds"] != LOOP or tm["keyframes_percent"] != KEY_P or tm["keyframe_values"] != KEY_V or tm["flashes_per_second"] != 0 or tm["max_simultaneous_visible"] != 2:
        raise UnitySpecError("timing matches the browser preview")
    ramp = LOOP * (KEY_P[1] - KEY_P[0]) / 100
    if abs(tm["ramp_seconds"] - ramp) > 1e-9 or ramp < 2 or abs(tm["max_opacity_slope_per_second"] - round(1 / ramp, 4)) > 1e-4:
        raise UnitySpecError("ramp and slope agree and are slow")
    d = u["driver"]
    if not {"PlayerPrefs", "File I/O", "UnityWebRequest", "WebCamTexture", "Microphone"} <= set(d["forbidden"]):
        raise UnitySpecError("the driver forbids storage, network, camera and microphone")
    if u["bake"]["status"] != "手順のみ(未実施)" or u["bake"]["third_party_assets"] is not False:
        raise UnitySpecError("bake is steps only and uses no third-party asset")
    if [t["id"] for t in u["tests"]] != ["t_timing", "t_slope", "t_sum", "t_pause", "t_reduced", "t_golden", "t_budget"]:
        raise UnitySpecError("seven tests in order")
    tc = u["touch"]
    if tc["kind"] != "ripple":
        raise UnitySpecError("touch is a ripple")
    if (tc["duration_seconds"], tc["speed_uv_per_s"], tc["width_uv"], tc["wavelength_uv"], tc["amplitude_uv"], tc["min_interval_seconds"], tc["tint_peak"], tc["attack_seconds"]) != (TOUCH["duration"], TOUCH["speed"], TOUCH["width"], TOUCH["wavelength"], TOUCH["amplitude"], TOUCH["min_interval"], TOUCH["tint_peak"], TOUCH["attack"]):
        raise UnitySpecError("touch numbers match the reference function")
    if tc["duration_seconds"] < 2 or tc["amplitude_uv"] > 0.02 or tc["speed_uv_per_s"] > 0.15 or tc["wavelength_uv"] < 0.08 or tc["speed_uv_per_s"] / tc["wavelength_uv"] > tc["max_wave_hz"] or tc["max_wave_hz"] > 1.0 or tc["tint_peak"] > 0.1 or tc["min_interval_seconds"] < 0.5 or tc["attack_seconds"] < 0.3:
        raise UnitySpecError("touch is slow, small and gentle")
    if tc["layers_affected"] != ["column", "arches", "motifs"] or tc["never_affected"] != ["silhouette"] or tc["reduced_motion"] != "tint only" or tc["input"] != {"kind": "uv point", "stored": False, "sent": False} or len(tc["never"]) != 5:
        raise UnitySpecError("touch moves lines only, never the silhouette, is tint-only under reduced motion and stores and sends nothing")
    peak = 0.0
    for i in range(0, 501, 5):
        d = i * 0.001
        prev = ripple_offset(d, 0)
        for j in range(1, 3001, 3):
            cur = ripple_offset(d, j * 0.001)
            peak = max(peak, abs(cur - prev) / 0.003)
            prev = cur
    if peak > tc["max_displacement_speed_uv_per_s"]:
        raise UnitySpecError("the ripple moves slowly enough (%.4f uv/s)" % peak)
    if max(abs(tint(a * 0.01) - tint((a + 1) * 0.01)) / 0.01 for a in range(0, 300)) > tc["max_tint_slope_per_s"]:
        raise UnitySpecError("the tint changes slowly enough")
    w = u["wander"]
    if w["kind"] != "places" or "WanderPlaceChanged" not in w["event"] or "play/travel_log.json" not in w["source"] or len(w["never"]) != 3 or "作らない" not in w["note"]:
        raise UnitySpecError("the wander event reports places of the travel log only, never a people, ethnicity, race or gene")
    if len(u["guards"]) != 6 or len(u["non_goals"]) != 6 or len(u["quality_tiers"]) != 3:
        raise UnitySpecError("guards, non-goals and tiers")
    blob = json.dumps({k: v for k, v in u.items() if k not in ("note", "guards", "wander", "non_goals", "touch")}, ensure_ascii=False)
    tb = json.dumps({k: v for k, v in u["touch"].items() if k not in ("never", "note")}, ensure_ascii=False)
    for word in ("血", "痕", "あざ", "傷", "へこみ", "噛", "つね", "肌", "裸"):
        if word in tb:
            raise UnitySpecError("banned wording in touch: " + word)
    for word in ("血", "裸", "露出", "殺", "解剖", "今すぐ", "限定", "必ず", "民族", "人種", "遺伝", "DNA", "ethnic", "race "):
        if word in blob:
            raise UnitySpecError("banned wording: " + word)
    if monitor is not None:
        by_l = {x["id"]: x for x in monitor["layers"]}
        if by_l["column"]["count"] != by["vertebra"]["count"] or by_l["arches"]["count"] * 2 != by["skull_arch"]["count"] or by_l["motifs"]["count"] != tm["motifs"]:
            raise UnitySpecError("matches the monitor spec layers")
        if monitor["loop"]["slot_seconds"] != SLOT or monitor["loop"]["loop_seconds"] != LOOP:
            raise UnitySpecError("matches the monitor loop")
    return True


def markdown(u):
    L = ["# " + u["title"], "", "> 仕様だけです。Unity では、何も作っていません。数字はすべて仮(測ってから決める)。", "", "## メッシュ", "", "| id | 層 | 数 | 1つの三角形 | インスタンス | メモ |", "|---|---|---|---|---|---|"]
    for m in u["meshes"]:
        L.append("| %s | %s | %d | %d | %s | %s |" % (m["id"], m["layer"], m["count"], m["tris_each"], "はい" if m["instancing"] else "いいえ", m["note"]))
    L += ["", "合計の三角形: %d(上限 %d、仮)" % (sum(m["count"] * m["tris_each"] for m in u["meshes"]), u["budgets_provisional"]["triangles_max"]), "", "## シェーダーの入力(%s)" % u["shader"]["name"], "", "| 名前 | 型 | 範囲 | 既定 | メモ |", "|---|---|---|---|---|"]
    for p in u["shader"]["properties"]:
        L.append("| %s | %s | %s | %s | %s |" % (p["name"], p["type"], p.get("range", "-"), p["default"], p["note"]))
    t = u["timing"]
    L += ["", "## 時間の関数", "", "- 模様 %d 個、1 つ %d 秒、%d 秒で一巡。現れる %.1f 秒、消える %.1f 秒(傾きは最大 %.4f/秒)。点滅 %d 回/秒。" % (t["motifs"], t["slot_seconds"], t["loop_seconds"], t["ramp_seconds"], t["ramp_seconds"], t["max_opacity_slope_per_second"], t["flashes_per_second"]), "- " + t["note"], "", "基準の値(Python の関数 `deck/purple_unity.py: opacity`):", "", "| 時刻(秒) | 模様0 | 模様1 |", "|---|---|---|"]
    for s in u["tests"][0]["sample_seconds"]:
        L.append("| %s | %.3f | %.3f |" % (s, opacity(0, s), opacity(1, s)))
    tc = u["touch"]
    L += ["", "## 触れたときの反応(やさしい波)", "", "- " + tc["what"], "- 式: `" + tc["formula"] + "`", "- 続く %.1f 秒、広がる速さ %.2f/秒、波の幅 %.2f、波長 %.2f、揺れの大きさ %.3f(すべて仮。座標は 0〜1)。波の速さは %.2f Hz 以下。" % (tc["duration_seconds"], tc["speed_uv_per_s"], tc["width_uv"], tc["wavelength_uv"], tc["amplitude_uv"], tc["max_wave_hz"]), "- 影響する層: " + "、".join(tc["layers_affected"]) + "(シルエットは動かさない)", "- 動きを減らす設定: 揺れの代わりに、淡い藤色の明るさが、最大 %.2f まで、ゆっくり上がって下がるだけ" % tc["tint_peak"], "- " + tc["note"], "", "| 触れてからの秒数 | 線の揺れ(距離 0.05 の線) | 淡い藤色の変化 |", "|---|---|---|"]
    for a in (0, 0.5, 1, 1.5, 2, 2.5, 3):
        L.append("| %s | %.5f | %.4f |" % (a, ripple_offset(0.05, a), tint(a)))
    L += ["", "## 予算(仮)", ""] + ["- %s: %s" % (k, v) for k, v in u["budgets_provisional"].items()] + ["", "## 試験", ""] + ["- %s(%s): %s" % (x["id"], x["kind"], x["what"]) for x in u["tests"]] + ["", "## 範囲外", ""] + ["- " + x for x in u["non_goals"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    (HERE / "docs/purple_unity_spec.md").write_text(markdown(load()), encoding="utf-8")
    print("wrote docs/purple_unity_spec.md")
