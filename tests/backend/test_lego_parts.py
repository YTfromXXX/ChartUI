import importlib.util
from pathlib import Path

from ppc_sdk import sigma2

spec = importlib.util.spec_from_file_location("parts", Path(__file__).parents[2] / "kaggle/lego_circuit/parts.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)


def test_sign_verify_replay_expiry_tamper():
    k = sigma2.key_from_mnemonic(sigma2.new_mnemonic())
    s = P.sign_part(k, "plate_1x2", b"\x01\x02\x03\x04\x05\x06", "n1", 10)
    assert P.verify_part(s, 12, "n1") == "ok"
    assert P.verify_part(s, 12, "n2") == "replay"
    assert P.verify_part(s, 99, "n1") == "expired"
    s["rec"]["role"] = "wire"
    assert P.verify_part(s, 12, "n1") == "bad-signature"


def test_frame_roundtrip_and_check():
    f = P.frame_pack("CRYPTO", "CUT_THROUGH", 4242, coord=7)
    assert len(f) == 6
    r = P.frame_unpack(f, coord=7)
    assert (r["lane"], r["phase"], r["intensity"], r["check_ok"]) == ("CRYPTO", "CUT_THROUGH", 4242, True)
    assert not P.frame_unpack(f, coord=8)["check_ok"]
    bad = bytes([f[0] ^ 1]) + f[1:]
    assert not P.frame_unpack(bad, coord=7)["check_ok"]


def test_document_authorship():
    k = sigma2.key_from_mnemonic(sigma2.new_mnemonic())
    s = P.sign_document(k, b"paper v1", "Draft")
    assert P.verify_document(s, b"paper v1")
    assert not P.verify_document(s, b"paper v2")


def test_hole_frames_are_valid_and_page_is_built():
    spec2 = importlib.util.spec_from_file_location("mh", Path(__file__).parents[2] / "kaggle/lego_circuit/make_hole.py")
    M = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(M)
    fr = M.frames()
    for i, f in enumerate(fr):
        r = P.frame_unpack(bytes.fromhex(f["hex"]), coord=i % 256)
        assert r["check_ok"] and r["phase"] == f["phase"] and r["lane"] == f["lane"]
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/frame_hole.html").read_text()
    assert "__FRAMES__" not in html and fr[0]["hex"] in html and "not chain data" in html


def _load(name):
    s = importlib.util.spec_from_file_location(name, Path(__file__).parents[2] / f"kaggle/lego_circuit/{name}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def test_neo_rack_and_measure():
    N = _load("neo")
    a, b = N.run(5, 90), N.run(5, 90)
    assert a == b and 0 < a["kakuhen_share"] < 1
    # state only while both attached indicators agree (entered after a streak)
    first = next(x for x in a["bars"] if x["kakuhen"])
    assert all(s == first["signals"][0] for s in first["signals"]) and first["signals"][0] != 0
    m = N.measure(2)
    assert m["total_mass"] == 3 and abs(m["density"] - 3 / (2 * 2 ** 0.5)) < 1e-5
    assert N.measure(0)["total_mass"] == 0
    import pytest
    with pytest.raises(ValueError):
        N.measure(9)


def test_panel4_built_with_valid_frames():
    M = _load("make_panel4")
    d = M.data()
    for i, h in enumerate(d["right"]):
        assert P.frame_unpack(bytes.fromhex(h), coord=i % 256)["check_ok"]
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/panel4.html").read_text()
    assert "__DATA__" not in html and "Not trading advice" in html


def test_permanent_y_axis_and_carpet():
    N = _load("neo")
    M = _load("make_carpet")
    d = M.data()
    assert d["y_axis"] == [N.Y_MIN, N.Y_MAX] == [-1.0, 1.0]
    assert set(d["curves"]) == {"ma_cross", "rsi_side", "roc_side", "mfi_side"}
    for vals in d["curves"].values():
        assert len(vals) == len(d["bars"]) and all(-1.0 <= v <= 1.0 for v in vals)
    assert d["handles"]["total_mass"] == 10 and len(d["handles"]["handles"]) == 4
    assert len(d["engine"]) == len(d["bars"]) and all(0 <= r["omega"] <= 4 for r in d["engine"])
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/carpet.html").read_text()
    assert "__DATA__" not in html and "never rescales" in html
    # extreme prices still stay on the fixed axis
    assert N.momentum_value([1.0] * 5 + [1000.0], 5) == 1.0


def test_volume_style_indicators():
    N = _load("neo")
    xs = N.synth_prices(5, 90)
    vs = N.synth_volumes(5, xs)
    assert vs == N.synth_volumes(5, xs) and min(vs) > 0
    # all-up bars with equal volume: MFI is 100, the volume-flow ratio is +1
    up = [100 + i for i in range(30)]
    ev = [1000] * 30
    assert N.mfi(up, ev, 14, 29) == 100.0 and N.obv_value(up, 29, ev) == 1.0
    down = up[::-1]
    assert N.mfi(down, ev, 14, 29) == 0.0 and N.obv_value(down, 29, ev) == -1.0
    flat = [100.0] * 30
    assert N.mfi(flat, ev, 14, 29) == 50.0 and N.obv_value(flat, 29, ev) == 0.0
    # all five indicators run and every curve stays on the permanent axis
    r = N.run(5, 90, tuple(N.INDICATORS))
    assert r["handles"]["total_mass"] == sum(range(1, len(N.INDICATORS) + 1))
    assert all(-1 <= v <= 1 for c in r["curves"].values() for v in c)
    # a volume spike cannot push the value off the axis
    assert -1 <= N.obv_value(up, 29, [1] * 29 + [10 ** 9]) <= 1


def test_spring_and_engine():
    E = _load("engine")
    N = _load("neo")
    # a step of the orange curve makes the underdamped spring overshoot, then settle
    xs, x, v = [], 0.0, 0.0
    for _ in range(60):
        x, v = E.step_spring(x, v, 1.0)
        xs.append(x)
    assert max(xs) > 1.0 and abs(xs[-1] - 1.0) < 0.05
    # no purple: no torque, the engine stays off
    off = E.simulate([1.0] * 30, [0.0] * 30)
    assert all(r["omega"] == 0 and not r["acceleration"] for r in off)
    # purple confirms: the engine speeds up, and stays inside 0..OMEGA_MAX
    on = E.simulate([0.0] * 5 + [1.0] * 40, [0.9] * 45)
    assert on[-1]["omega"] > on[0]["omega"] and all(0 <= r["omega"] <= E.OMEGA_MAX for r in on)
    # the spring energy only boosts while purple is above the gate
    lo = E.simulate([0.0] * 5 + [1.0] * 40, [0.1] * 45)
    hi = E.simulate([0.0] * 5 + [1.0] * 40, [0.25] * 45)
    ratio = max(r["omega"] for r in hi) / max(r["omega"] for r in lo)
    assert ratio > 2.5 * 0.9
    # on the carpet's own run it is deterministic and bounded
    run = N.run(5, 90, ("ma_cross", "rsi_side", "roc_side", "mfi_side"))
    a, b = E.from_run(run), E.from_run(run)
    assert a == b and len(a) == 90 and all(0 <= r["omega"] <= 4 and 0 <= r["energy"] <= 1 for r in a)
    import pytest
    with pytest.raises(ValueError):
        E.simulate([0.0], [0.0, 0.0])


def test_animal_demo_json_is_current():
    import json
    M = _load("make_demo_json")
    on_disk = json.loads((Path(__file__).parents[2] / "lib/animalDemoRack.json").read_text())
    assert on_disk == json.loads(json.dumps(M.payload()))
    assert on_disk["yAxis"] == [-1.0, 1.0] and len(on_disk["engine"]) == len(on_disk["bars"])
    assert on_disk["note"].startswith("synthetic")


def test_mt5_rsi_matches_wilder_sample():
    N = _load("neo")
    c = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28,
         46.00, 46.03, 46.41, 46.22, 45.64]
    r = N.mt5_rsi_series(c)
    # the widely quoted textbook sample (70.53, 66.32, 66.55, 69.41, 66.36, 57.97); the sample prices are rounded, so allow 0.1
    for got, want in zip(r[14:], [70.53, 66.32, 66.55, 69.41, 66.36, 57.97]):
        assert abs(got - want) < 0.1
    # independent check of the recursion
    g = [max(c[j] - c[j - 1], 0) for j in range(1, 15)]
    l = [max(c[j - 1] - c[j], 0) for j in range(1, 15)]
    assert abs(r[14] - (100 - 100 / (1 + sum(g) / sum(l)))) < 1e-9
    assert N.mt5_rsi_series([float(i) for i in range(30)])[-1] == 100.0
    assert N.mt5_rsi_series([1.0] * 5) == [50.0] * 5


def test_bollinger_definition_and_axis():
    N = _load("neo")
    flat = [100.0] * 30
    b = N.bollinger(flat, 29)
    assert b["mid"] == 100 and b["sd"] == 0 and b["bandwidth"] == 0 and N.bollinger_z(flat, 29) == 0
    xs = [100.0 + (i % 2) for i in range(30)]               # alternates 100, 101: sd = 0.5, mid = 100.5
    b = N.bollinger(xs, 29)
    assert abs(b["sd"] - 0.5) < 1e-12 and abs(b["upper"] - 101.5) < 1e-12 and abs(b["lower"] - 99.5) < 1e-12
    assert abs(N.bollinger_z([100.0] * 29 + [200.0], 29)) <= 1.0


def test_shapes_stay_on_axis_and_never_look_ahead():
    S = _load("shapes")
    xs = S.N.synth_prices(5, 90)
    b = S.build(xs)
    for key in ("z", "rsi"):
        assert all(-1 <= v <= 1 for v in b[key])
    assert all(-1 <= c["upper"] <= 1 and -1 <= c["lower"] <= 1 for c in b["cloud"])
    assert all(-1 <= w["y"] <= 1 for w in b["wire"])
    step = 2 / S.ROWS
    for bolt in b["bolts"]:
        assert bolt["bar"] >= S.N.BB_PERIOD and abs(bolt["start"] / step - round(bolt["start"] / step)) < 1e-9
        assert all(-1 <= p["y"] <= 1 for p in bolt["points"])
    assert b["bolts"], "the seeded run should produce lightning"
    # no look-ahead: shapes computed on a prefix equal the same bars of the full run
    k = 60
    pre = S.build(xs[:k])
    assert pre["bolts"] == [x for x in b["bolts"] if x["bar"] < k]
    assert pre["wire"] == b["wire"][:k]
    assert pre["cloud"] == b["cloud"][:k] and pre["z"] == b["z"][:k]


def test_mesh_page_built():
    M = _load("make_mesh")
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/mesh.html").read_text()
    d = M.data()
    assert "__DATA__" not in html and "not trading advice" in html and len(d["z"]) == 90


def test_params_and_cylinder():
    import pytest
    N = _load("neo")
    C = _load("cylinder_report")
    base = N.run(5, 90, N.rotate(0, 3))
    with N.with_params(rsi_period=5, enter_streak=2):
        changed = N.run(5, 90, N.rotate(0, 3))
        assert N.PARAMS["rsi_period"] == 5
    assert N.PARAMS == N.DEFAULTS and changed != base           # defaults are restored, and the change had an effect
    assert N.run(5, 90, N.rotate(0, 3)) == base
    with pytest.raises(KeyError):
        N.with_params(nope=1)
    assert N.rotate(5, 3) == ("obv_side", "ma_cross", "mt5_rsi_side")   # wraps around
    with pytest.raises(ValueError):
        N.rotate(0, 7)
    assert C.parse_seeds("1-3") == [1, 2, 3] and C.parse_seeds("4,9") == [4, 9]
    assert C.parse_sets(["rsi_period=9", "bb_dev=2.5"]) == {"rsi_period": 9, "bb_dev": 2.5}
    with pytest.raises(KeyError):
        C.parse_sets(["nope=1"])
    rows = C.report(3, [1, 2], {})
    assert len(rows) == 6 and rows == C.report(3, [1, 2], {}) and all(r["mass"] == 6 for r in rows)
    assert "| pos |" in C.markdown(rows)


def test_mql_generation_matches_python_rack():
    import re
    G = _load_path("mt5/make_mql")
    N = _load("neo")
    built = G.build_all()
    assert {"en", "ko", "ja"} <= set(built)
    root = Path(__file__).parents[2] / "kaggle/lego_circuit/mt5"
    design = (root / "DESIGN.md").read_text()
    for code, text in built.items():
        # the committed file is exactly what the generator makes (UTF-8 with BOM)
        assert (root / f"NeoRack_{code}.mq5").read_bytes() == text.encode("utf-8-sig")
        assert "{{" not in text and "NOT COMPILED OR TESTED" in text
        assert text.count("{") == text.count("}") and text.count("(") == text.count(")")
        found = dict((m.group(2), (m.group(1), m.group(3))) for m in
                     re.finditer(r"^input (int|double)\s+(Inp\w+)\s*=\s*([-\d.]+);", text, re.M))
        for name, default in N.DEFAULTS.items():
            typ, val = found[G.camel(name)]
            assert typ == ("int" if isinstance(default, int) else "double") and float(val) == float(default)
        for forbidden in ("OrderSend", "CTrade", "PositionOpen", "#import"):
            assert forbidden not in text
    for name in N.DEFAULTS:
        assert G.camel(name) in design, name
    # every language has the same keys and the same parameter set
    i18n = G.load_i18n()
    for lang in i18n.values():
        assert G.required_keys() <= set(lang) and set(lang["params"]) == set(N.DEFAULTS)


def _load_path(rel):
    s = importlib.util.spec_from_file_location(rel.replace("/", "_"), Path(__file__).parents[2] / f"kaggle/lego_circuit/{rel}.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def test_mql_generator_refuses_missing_translation():
    import pytest
    G = _load_path("mt5/make_mql")
    bad = dict(G.load_i18n()["en"])
    del bad["alert"]
    with pytest.raises(KeyError):
        G.render("xx", bad)
    bad2 = dict(G.load_i18n()["en"]); bad2["params"] = {k: v for k, v in bad2["params"].items() if k != "bb_dev"}
    with pytest.raises(KeyError):
        G.render("xx", bad2)


def test_rule_and_bollinger_role():
    import pytest
    N = _load("neo")
    assert N.agrees([1, 1, 1]) and not N.agrees([1, 1, 0]) and not N.agrees([0, 0]) and not N.agrees([])
    assert N.agrees([1, 1, -1], "majority") and not N.agrees([1, -1], "majority") and not N.agrees([1, 1, -1, -1], "majority")
    assert not N.agrees([1, 1, 0, 0], "majority") and N.agrees([1, 1, 1, 0], "majority")
    with pytest.raises(ValueError):
        N.agrees([1], "any")
    att = ("bollinger_side", "obv_side", "ma_cross")
    a = N.run(5, 90, att, "all", "voter")
    b = N.run(5, 90, att, "all", "lightning")
    assert [x["signals"] for x in a["bars"]] == [x["signals"] for x in b["bars"]]      # same chambers, different voting
    assert a["kakuhen_share"] != b["kakuhen_share"]
    with pytest.raises(ValueError):
        N.run(5, 30, att, "all", "boss")


def test_presets_and_set_files():
    P = _load_path("mt5/presets")
    N = _load("neo")
    root = Path(__file__).parents[2] / "kaggle/lego_circuit/mt5"
    assert {"default", "quick_hands", "steady", "majority_four", "lightning_eye", "volume_focus"} <= set(P.PRESETS)
    for name in P.PRESETS:
        struct, params = P.resolve(name)
        raw = (root / "presets" / f"{name}.set").read_bytes()
        assert raw[:2] in (b"\xff\xfe", b"\xfe\xff")                                   # byte-order mark
        assert raw == P.set_text(name).encode("utf-16")
        parsed = P.parse_set(raw)
        assert parsed["InpRotate"] == str(struct["rotate"]) and parsed["InpLoaded"] == str(struct["loaded"])
        for k, v in params.items():
            assert float(parsed[P.G.camel(k)]) == float(v)
        assert 0 <= struct["rotate"] <= 5 and 1 <= struct["loaded"] <= 6
        assert 0.0 <= P.share(name) <= 1.0
    assert P.parse_set((root / "presets/default.set").read_bytes())["InpRule"] == "0"
    assert P.parse_set((root / "presets/lightning_eye.set").read_bytes())["InpAlert"] == "true"
    assert (root / "PRESETS.md").read_text(encoding="utf-8") == P.doc()
    import pytest
    P.PRESETS["_bad"] = ("x", {}, {"nope": 1})
    try:
        with pytest.raises(KeyError):
            P.resolve("_bad")
    finally:
        del P.PRESETS["_bad"]


def test_export_script_and_compare_tool(tmp_path):
    import csv, re
    X = _load_path("mt5/compare_export")
    N = _load("neo")
    root = Path(__file__).parents[2] / "kaggle/lego_circuit/mt5"
    src = (root / "NeoExport.mq5").read_text()
    assert "NOT COMPILED OR TESTED" in src and src.count("{") == src.count("}")
    for bad in ("OrderSend", "CTrade", "PositionOpen", "#import"):
        assert bad not in src
    for k in ("ma_fast", "ma_slow", "rsi_period", "mfi_period", "bb_period", "bb_dev"):
        m = re.search(r"input \w+\s+" + _camel(k) + r"\s*=\s*([\d.]+);", src)
        assert m and float(m.group(1)) == float(N.DEFAULTS[k]), k
    assert re.search(r"InpRocPeriod\s*=\s*10;", src) and N.DEFAULTS["roc_period"] == 10
    # a stand-in "export" built from the reference definitions must compare as identical
    xs = N.synth_prices(5, 200)
    vs = N.synth_volumes(5, xs)
    hi, lo = [p * (1 + 0.002 * (1 + i % 3)) for i, p in enumerate(xs)], [p * 0.999 for p in xs]
    p = {k: N.DEFAULTS[k] for k in ("ma_fast", "ma_slow", "rsi_period", "roc_period", "mfi_period", "bb_period", "bb_dev")}
    mid, up, low = X.ref_bands(xs, p["bb_period"], p["bb_dev"])
    cols = {"time": list(range(200)), "open": xs, "high": hi, "low": lo, "close": xs, "tick_volume": vs,
            "ma_fast": X.ref_sma(xs, 5), "ma_slow": X.ref_sma(xs, 20), "rsi": X.ref_rsi(xs, 14), "momentum": X.ref_momentum(xs, 10),
            "mfi": X.ref_mfi(hi, lo, xs, vs, 14), "bb_mid": mid, "bb_up": up, "bb_lo": low, "obv": X.ref_obv(xs, vs)}

    def write(path, cols):
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(X.COLUMNS)
            for i in range(200):
                w.writerow([0 if (isinstance(cols[c][i], float) and cols[c][i] != cols[c][i]) else cols[c][i] for c in X.COLUMNS])
    good = tmp_path / "good.csv"
    write(good, cols)
    rows = {r["column"]: r for r in X.compare(X.read(good), p)}
    assert all(r["vs_reference"] < 1e-9 for r in rows.values())
    assert rows["rsi"]["vs_toy"] < 1e-9 and rows["bb_up"]["vs_toy"] < 1e-9     # the toy matches these two
    assert rows["mfi"]["vs_toy"] > 1e-3                                         # the toy simplifies MFI (close as typical price)
    # a wrong column is caught and flagged
    cols2 = dict(cols); cols2["rsi"] = [v + 0.5 if v == v else v for v in cols["rsi"]]
    bad = tmp_path / "bad.csv"
    write(bad, cols2)
    out = X.markdown(X.compare(X.read(bad), p))
    assert "check" in out and X.compare(X.read(bad), p)[2]["vs_reference"] > 0.4
    import pytest
    (tmp_path / "short.csv").write_text("time,open\n1,2\n")
    with pytest.raises(ValueError):
        X.read(tmp_path / "short.csv")


def _camel(name):
    return "Inp" + "".join(p.capitalize() for p in name.split("_"))


def test_quipu_numbers_and_card():
    import pytest
    Q = _load("quipu")
    assert Q.encode(0) == [None] and Q.encode(1) == [("eight", 1)] and Q.encode(7) == [("long", 7)]
    assert Q.encode(23) == [("single", 2), ("long", 3)]
    assert Q.encode(105) == [("single", 1), None, ("long", 5)]
    assert Q.encode(41, places=4) == [None, None, ("single", 4), ("eight", 1)]
    for n in list(range(0, 3000)) + [99999, 123456789]:
        assert Q.decode(Q.encode(n)) == n
        assert Q.decode(Q.encode(n, places=10 if n > 999999999 else 9)) == n
    for bad in (-1, 1.5, True, 10 ** 9):
        with pytest.raises(ValueError):
            Q.encode(bad)
    with pytest.raises(ValueError):
        Q.encode(12345, places=3)
    with pytest.raises(ValueError):
        Q.decode([("long", 3), ("single", 2)])          # a long knot in the tens place, single knots in units
    with pytest.raises(ValueError):
        Q.decode([("eight", 1), ("eight", 1)])
    assert Q.render(Q.encode(105)) == "o | - | ((((("
    c = Q.card({"B": 42, "A": 7, "F": 1000})
    assert list(c) == ["A", "B", "F"] and Q.read_card(c) == {"A": 7, "B": 42, "F": 1000}
    with pytest.raises(ValueError):
        Q.card({"ab": 1})
    with pytest.raises(ValueError):
        Q.card({"a": 1})


def test_vdna_roundtrip_and_refusals():
    import struct, zlib, pytest
    V = _load("vdna")
    cuts = [{"bar": 21, "loops_cut": 2, "retied_mask": 0b111111}, {"bar": 40, "loops_cut": 1, "retied_mask": 0b000101}]
    rhythm = [(0, 0.0), (1, 0.25), (2, -0.5), (3, 1.0)]
    raw = V.encode(90, 5, {"A": 12, "C": 9999, "F": 0}, cuts, rhythm)
    out = V.decode(raw)
    assert out["bpm"] == 90 and out["seed"] == 5 and out["cords"] == {"A": 12, "C": 9999, "F": 0} and out["cuts"] == cuts
    assert out["rhythm"] == rhythm
    assert len(raw) < 100 and V.encode(90, 5, {"A": 12, "C": 9999, "F": 0}, cuts, rhythm) == raw      # tiny and deterministic
    for bad in (
        lambda: V.encode(20, 0, {}, [], []), lambda: V.encode(90, 0, {"G": 1}, [], []),
        lambda: V.encode(90, 0, {k: 1 for k in "ABCDEF"} | {"A": 10000}, [], []), lambda: V.encode(90, 0, {"A": True}, [], []),
        lambda: V.encode(90, 0, {}, [{"bar": 1, "loops_cut": 3, "retied_mask": 0}], []),
        lambda: V.encode(90, 0, {}, [], [(0, 1.5)]), lambda: V.encode(90, 2 ** 32, {}, [], []),
    ):
        with pytest.raises(V.VdnaError):
            bad()
    flipped = bytearray(raw); flipped[10] ^= 1
    for broken in (bytes(flipped), raw[:-1], b"VDNA", b"XXXX" + raw[4:]):
        with pytest.raises(V.VdnaError):
            V.decode(broken)
    # an extra chunk (for example a smuggled frame) is refused even with a valid checksum
    body = raw[:-4] + b"FRAM" + struct.pack(">H", 3) + b"abc"
    with pytest.raises(V.VdnaError):
        V.decode(body + struct.pack(">I", zlib.crc32(body)))


def test_holo_scene_and_page():
    H = _load("make_holo")
    V = _load("vdna")
    sc = H.scene()
    card = V.decode(bytes.fromhex(sc["vdna_hex"]))
    assert card["bpm"] == 90 and card["cuts"] == [{"bar": sc["bar"], "loops_cut": 2, "retied_mask": 63}]
    assert card["cords"] == sc["after"] and len(sc["after"]) == 6 and sc["vdna_bytes"] == len(bytes.fromhex(sc["vdna_hex"]))
    assert all(0 <= v <= 100 for v in sc["before"].values()) and len(sc["future"]) == 8
    assert all(-1 <= v <= 1 for v in sc["past"] + sc["future"])
    assert H.scene() == sc                                                     # deterministic
    html = (Path(__file__).parents[2] / "kaggle/lego_circuit/holo.html").read_text()
    assert "__DATA__" not in html and sc["vdna_hex"] in html and "not recorded, saved or sent anywhere" in html
    for forbidden in ("fetch(", "XMLHttpRequest", "WebSocket", "MediaRecorder", "toDataURL", "sendBeacon"):
        assert forbidden not in html, forbidden                                 # the page cannot store or send the camera picture


def test_tube_scene_and_page():
    spec = importlib.util.spec_from_file_location("make_tube", Path(__file__).parents[2] / "kaggle/lego_circuit/make_tube.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    sc = m.scene()
    assert sc == m.scene() and len(sc["chambers"]) == 6 and sc["n"] == 160
    assert all(len(v) == sc["n"] and all(-1 <= x <= 1 for x in v) for v in sc["curves"].values())
    page = m.build()
    assert "__DATA__" not in page and "not market data" in page
    for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "getUserMedia", "localStorage", "sendBeacon"):
        assert bad not in page


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parents[2] / f"kaggle/lego_circuit/{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_tubespec_strict():
    mm = _mod("tubespec")
    d = mm.make()
    assert mm.decode(mm.encode(d)) == d and len(mm.encode(d)) < 400
    for bad in (dict(d, extra=1), dict(d, radius=5), dict(d, kind="blob"), dict(d, lanes=7), dict(d, palette=["#fff"] * 6)):
        try:
            mm.validate(bad); assert False, bad
        except mm.TubeSpecError:
            pass
    try:
        mm.decode(mm.encode(d).replace(b'"bloom":1.2', b'"bloom": 1.2')); assert False
    except mm.TubeSpecError:
        pass


def test_knotseal_roundtrip_and_refusals(monkeypatch):
    ks, mm, V = _mod("knotseal"), _mod("tubespec"), _mod("vdna")
    key, other, secret = sigma2.generate(), sigma2.generate(), b"a-long-enough-test-secret"
    payload = mm.encode(mm.make())
    raw = ks.seal(payload, "tubespec", key, secret)
    assert ks.open_(raw, key.public, secret) == ("tubespec", payload)
    assert payload not in raw
    assert ks.seal(payload, "tubespec", key, secret) != raw                      # fresh nonce
    for bad, args in ((raw[:-1], (key.public, secret)), (raw, (other.public, secret)), (raw, (key.public, b"x" * 24))):
        try:
            ks.open_(bad, *args); assert False
        except ks.SealError:
            pass
    flipped = bytearray(raw); flipped[40] ^= 1
    try:
        ks.open_(bytes(flipped), key.public, secret); assert False
    except ks.SealError:
        pass
    monkeypatch.delenv("KNOT_SEAL_SECRET", raising=False)
    try:
        ks.secret_from_env(); assert False
    except ks.SealError as e:
        assert "KNOT_SEAL_SECRET" in str(e)
    monkeypatch.setenv("GEMINI_FLASH_API_KEY", "placeholder-not-a-real-key")
    st = ks.gemini_flash_status()
    assert st["configured"] is True and "placeholder-not-a-real-key" not in str(st)
    monkeypatch.delenv("GEMINI_FLASH_API_KEY")
    assert ks.gemini_flash_status()["configured"] is False


def _scene():
    t, mm = _mod("make_tube"), _mod("tubespec")
    s = t.scene(); s["tubespec"] = mm.make()
    return s


def test_sendgate_selection():
    g = _mod("sendgate"); s = _scene()
    m = g.build_manifest(s, "summary", "gemini-flash", "describe the scene")
    assert m["fields"] == ["chambers", "counts"] and "curves" not in m["payload"] and m["bytes"] < 300
    assert g.build_manifest(s, ["curves"], "gemini-flash", "x", bars=(10, 20))["payload"]["curves"][s["chambers"][0]] == s["curves"][s["chambers"][0]][10:20]
    assert g.build_manifest(s, "none", "gemini-flash", "x")["payload"] == {}
    assert m["digest"] == g.build_manifest(s, "summary", "gemini-flash", "describe the scene")["digest"]
    for bad in (["camera"], ["email"], ["curves", "curves"], ["nonsense"], "everything"):
        try:
            g.build_manifest(s, bad, "gemini-flash", "x"); assert False, bad
        except g.GateError:
            pass
    for args in (("other-api", "x"), ("gemini-flash", ""), ("gemini-flash", "y" * 81)):
        try:
            g.build_manifest(s, "none", *args); assert False
        except g.GateError:
            pass


def test_sendgate_two_steps():
    g = _mod("sendgate"); s = _scene()
    key, api = sigma2.generate(), "fake-test-key-123456"
    assert g.key_handle(api).startswith("kh1-") and api not in g.key_handle(api) and g.key_handle(api) == g.key_handle(api) != g.key_handle(api + "x")
    gate = g.Gate(api, key.public)
    sent = []
    send = lambda aud, p: sent.append((aud, p)) or "ok"

    def attempt(m, tk=None, ch=None, key_for_proof=api, sender=send, now=None):
        ch = ch or g.challenge(m["audience"], m["purpose"])
        return gate.release(m, tk or gate.sign_ticket(m, key), ch, g.respond(key_for_proof, ch), sender, now)

    m = g.build_manifest(s, "summary", "gemini-flash", "describe")
    assert attempt(m) == "ok" and sent == [("gemini-flash", m["payload"])]
    for label, fn in (
        ("wrong key proof", lambda: attempt(m, key_for_proof="another-key-9999999")),
        ("wrong signer", lambda: attempt(m, tk=gate.sign_ticket(m, sigma2.generate()))),
        ("other payload", lambda: attempt(g.build_manifest(s, "curves", "gemini-flash", "describe"), tk=gate.sign_ticket(m, key))),
        ("other api proof", lambda: attempt(m, ch=g.challenge("sonnet-score-api", "describe"))),
        ("tampered payload", lambda: attempt(dict(m, payload={"chambers": ["x"]}))),
        ("expired", lambda: attempt(m, now=10**12)),
        ("no sender", lambda: attempt(m, sender=None)),
    ):
        try:
            fn(); assert False, label
        except g.GateError:
            pass
    tk, ch = gate.sign_ticket(m, key), g.challenge("gemini-flash", "describe")
    gate.release(m, tk, ch, g.respond(api, ch), send)
    try:
        gate.release(m, tk, ch, g.respond(api, ch), send); assert False
    except g.GateError as e:
        assert "already used" in str(e)
    assert len(sent) == 2


def test_digest_matches_browser_and_page_is_offline():
    g = _mod("sendgate"); s = _scene()
    # these digests were also computed by knot_open.html in a real browser (JSON text must match byte for byte)
    want = {"summary": "5ee01767ce293d21920dc8264363ffbf48c71d0d082c6888bf3fe7fac7f6c301",
            "curves": "2a0724447e85b5506898d0536e42e02720693773e5bedc4c64e87489bbd3bd13",
            "scene": "914a47bf57245d8210cd166fdb92e72f8318b54637833a27b828be36e54acb08"}
    for tier, d in want.items():
        assert g.build_manifest(s, tier, "gemini-flash", "describe this scene")["digest"] == d
    assert g.canon({"a": 1.0, "b": [-1.0, 0.5], "é": "é"}) == '{"a":1,"b":[-1,0.5],"é":"é"}'.encode()
    page = _mod("make_open").build()
    assert "__DATA__" not in page and "No network call" in page
    for bad in ("fetch(", "XMLHttpRequest", "WebSocket", "getUserMedia", "localStorage", "sessionStorage", "sendBeacon", "indexedDB"):
        assert bad not in page


def test_slots_claims_login_and_rolling_code():
    sl = _mod("slots"); T = 1_800_000_000
    api = "fake-test-key-123456"
    h = _mod("sendgate").key_handle(api)
    c = sl.new_claims(h, T, "maintenance", mente=0.82, cpup=["sora"], indicator_slots=2)
    assert len(sl.CLAIMS) >= 8 and c["value"] == "placeholder"
    c1, phrase = sl.distribute(c, "maintenance")
    assert phrase is None and c1["value"] == "placeholder"
    for ph in ("placeholder", "Placeholder", "", "anything"):
        try:
            sl.login_secret(ph, c1); assert False, ph
        except sl.SlotError:
            pass
    c2, phrase = sl.distribute(c, "open")
    assert len(phrase.split()) == 6 and c2["value"].startswith("v1:") and phrase not in str(c2)
    sec = sl.login_secret(phrase, c2)
    code = sl.rolling_code(sec, 100)
    assert len(code) == 8 and code != sl.rolling_code(sec, 101)
    used = set()
    assert sl.check_code(sec, sl.rolling_code(sec, T // 30), T, used=used) is True
    assert sl.check_code(sec, sl.rolling_code(sec, T // 30), T, used=used) is False         # one use
    assert sl.check_code(sec, sl.rolling_code(sec, T // 30 + 5), T) is False                # too far off
    other = dict(c2, iat0=T + 1)                                                            # first-signature time is part of the secret
    assert sl.login_secret(phrase, other) != sec
    for bad in (dict(c, extra=1), dict(c, value=phrase), dict(c, mente=2), dict(c, state="x"), dict(c, cpup=["a"] * 9), dict(c, indicator_slots=-1)):
        try:
            sl.validate_claims(bad); assert False, bad
        except sl.SlotError:
            pass


def test_slots_signed_and_route():
    sl = _mod("slots"); op = sigma2.generate(); T = 1_800_000_000; h = "kh1-AAAA-BBBB-CCCC-DDDD"
    s = sl.issue_slot(op, h, "indicator", 3, T)
    assert sl.verify_slot(s, op.public, h, T + 10)["no"] == 3
    for args in ((dict(s, no=4), op.public, h, T), (s, sigma2.generate().public, h, T), (s, op.public, "kh1-ZZZZ-BBBB-CCCC-DDDD", T), (s, op.public, h, T + 10**8)):
        try:
            sl.verify_slot(*args); assert False
        except sl.SlotError:
            pass
    assert sl.plan_route("describe-explain", "curves", set()) == []                    # needs an indicator slot
    assert sl.plan_route("describe-explain", "curves", {"indicator"}) == ["gemini-flash"]
    assert sl.plan_route("indicator-compute", "scene", set()) == ["local-engine"]
    assert sl.plan_route("price-input", "none", {"benchmark"}) == []                   # disabled entry
    cat = {"a": dict(sl.CATALOG["gemini-flash"], role="r", slot=None), "b": dict(sl.CATALOG["local-engine"], role="r")}
    assert sl.plan_route("r", "curves", set(), cat) == ["b", "a"]                      # sends nothing beats sends something


def test_digestlog_chain_and_dryrun(tmp_path):
    dl, dr, g = _mod("digestlog"), _mod("dryrun"), _mod("sendgate"); s = _scene()
    log = dl.DigestLog()
    m = g.build_manifest(s, "scene", "gemini-flash", "describe")
    p = dr.preview(m, set(), log=log, now=1000)
    assert p["allowed"] is False and any("at most 'curves'" in x for x in p["problems"]) and any("indicator slot" in x for x in p["problems"])
    m2 = g.build_manifest(s, "curves", "gemini-flash", "describe")
    p2 = dr.preview(m2, {"indicator"}, log=log, now=1001)
    assert p2["allowed"] and p2["bytes"] == m2["bytes"] and p2["approx_tokens"] == m2["bytes"] // 4
    assert dr.preview(g.build_manifest(s, "curves", "sonnet-score-api", "x"), {"benchmark"})["problems"] == ["this API may receive at most 'summary' data"]
    big = g.build_manifest(dict(s, curves={c: v * 4 for c, v in s["curves"].items()}), "summary", "gemini-flash", "x")
    big = dict(big, bytes=30_000)
    assert dr.preview(big, {"indicator"})["problems"] == ["payload is over the size cap"]
    assert dr.preview(g.build_manifest(s, "none", "gemini-flash", "x"), {"indicator"})["allowed"] is True
    assert [e["decision"] for e in log.entries] == ["dry_run", "dry_run"]
    blob = str(log.entries)
    assert "ma_cross" not in blob and str(s["curves"]["ma_cross"][5]) not in blob          # digests only, never contents
    assert dl.verify(log.entries) and log.head() == log.entries[-1]["h"]
    path = tmp_path / "log.jsonl"; log.save(path); assert dl.DigestLog.load(path).head() == log.head()
    for tweak in (lambda e: e[0].update(bytes=1), lambda e: e.reverse(), lambda e: e.pop(0), lambda e: e[1].update(extra=1)):
        bad = [dict(x) for x in log.entries]; tweak(bad)
        try:
            dl.verify(bad); assert False
        except dl.LogError:
            pass
    try:
        dl.verify(log.entries[:1], expect_head=log.head()); assert False                   # cut off the end, caught with an outside head
    except dl.LogError:
        pass
    # release logs sent/refused with digest only
    key, api = sigma2.generate(), "fake-test-key-123456"
    gate = g.Gate(api, key.public); out = dl.DigestLog()
    ch = g.challenge("gemini-flash", "describe")
    gate.release(m2, gate.sign_ticket(m2, key), ch, g.respond(api, ch), lambda a, p: "ok", now=None, log=out)
    try:
        gate.release(m2, gate.sign_ticket(m2, key), ch, "bad", lambda a, p: "ok", log=out); assert False
    except g.GateError:
        pass
    assert [e["decision"] for e in out.entries] == ["sent", "refused"] and dl.verify(out.entries)


def test_gameloop_policy():
    gl, sl, g = _mod("gameloop"), _mod("slots"), _mod("sendgate"); T = 1_800_000_000
    h = g.key_handle("fake-test-key-123456")
    op = gl.Operator("maintenance")
    op.enroll(sl.new_claims(h, T, mente=0.82, cpup=["sora"], indicator_slots=2, benchmark_slots=1))
    try:
        op.login(h, "00000000", 0.82, T); assert False
    except gl.LoopError as e:
        assert str(e) == "maintenance"
    assert op.claims(h)["value"] == "placeholder"
    phrases = op.set_state("open")
    assert set(phrases) == {h} and len(phrases[h].split()) == 6 and phrases[h] not in str(op.claims(h))
    now = T + 100
    ok = op.login(h, op.player_code(h, now), 0.82, now)
    assert ok["indicator_slots"] == 2 and ok["state"] == "open" and ok["cpup"] == ["sora"]
    for label, fn in (("replay", lambda: op.login(h, op.player_code(h, now), 0.82, now)),
                      ("other mente", lambda: op.login(h, op.player_code(h, now + 30), 0.50, now + 30)),
                      ("unknown", lambda: op.login("kh1-NOPE-NOPE-NOPE-NOPE", "1", 0.82, now))):
        try:
            fn(); assert False, label
        except gl.LoopError:
            pass
    assert op.set_state("live") == {} and op.login(h, op.player_code(h, now + 60), 0.82, now + 60)["state"] == "live"   # no new phrase live<->open
    old = phrases[h]
    op.set_state("maintenance"); assert op.claims(h)["value"] == "placeholder"
    new = op.set_state("open")[h]
    assert new != old
    n2 = now + 200
    for _ in range(5):
        try:
            op.login(h, "12345678", 0.82, n2); assert False
        except gl.LoopError:
            pass
    try:
        op.login(h, op.player_code(h, n2), 0.82, n2); assert False
    except gl.LoopError as e:
        assert "locked" in str(e)
    assert op.login(h, op.player_code(h, n2 + 400), 0.82, n2 + 400)["state"] == "open"
    # the code is bound to mente: a client using the wrong coefficient derives a different code
    sec = sl.login_secret(new, op.claims(h))
    assert sl.rolling_code(sec, 5, 0.82) != sl.rolling_code(sec, 5, 0.83) and sl.rolling_code(sec, 5) == sl.rolling_code(sec, 5, None)


def test_free_slots_and_profiles():
    sl, g = _mod("slots"), _mod("sendgate"); T = 1_800_000_000
    assert sl.paid_slots_needed("indicator", 1) == 0 and sl.paid_slots_needed("indicator", 3) == 2 and sl.paid_slots_needed("benchmark", 2) == 1
    for bad in (("other", 1), ("indicator", -1), ("indicator", "2")):
        try:
            sl.paid_slots_needed(*bad); assert False
        except sl.SlotError:
            pass
    c = sl.new_claims(g.key_handle("fake-test-key-123456"), T)
    assert sl.effective_slots(c) == {"indicator": 1, "benchmark": 1}                      # first slot of each kind is free
    assert sl.effective_slots(dict(c, indicator_slots=3, benchmark_slots=0)) == {"indicator": 3, "benchmark": 1}
    assert "education" in sl.PROFILE["sonnet-score-api"] and "gamers" in sl.PROFILE["gemini-flash"]


def test_dual_arms():
    import time as _t
    dl, dual, g = _mod("digestlog"), _mod("dual"), _mod("sendgate"); s = _scene()
    key = sigma2.generate(); k1, k2 = "fake-gemini-key-12345", "fake-login-secret-6789"
    g1, g2 = g.Gate(k1, key.public), g.Gate(k2, key.public)

    def arm(gate, k, aud, tier, sender, purpose="describe"):
        m = g.build_manifest(s, tier, aud, purpose); ch = g.challenge(aud, purpose)
        return {"gate": gate, "manifest": m, "ticket": gate.sign_ticket(m, key), "ch": ch, "proof": g.respond(k, ch), "sender": sender}

    got = []
    ok1 = lambda a, p: got.append(a) or {"said": "hello"}
    ok2 = lambda a, p: got.append(a) or {"score": 1}
    log = dl.DigestLog()
    r = dual.release_pair([arm(g1, k1, "gemini-flash", "curves", ok1), arm(g2, k2, "sonnet-score-api", "summary", ok2)], log=log)
    assert [x["ok"] for x in r] == [True, True] and sorted(got) == ["gemini-flash", "sonnet-score-api"] and r[0]["value"] == {"said": "hello"}
    assert [e["decision"] for e in log.entries] == ["sent", "sent"] and dl.verify(log.entries)

    # one bad arm stops both, and nothing is sent or consumed
    got.clear(); bad = arm(g2, k2, "sonnet-score-api", "summary", ok2); bad["proof"] = "0" * 64
    try:
        dual.release_pair([arm(g1, k1, "gemini-flash", "curves", ok1), bad]); assert False
    except dual.PairError as e:
        assert "sonnet-score-api" in str(e)
    assert got == []
    a1 = arm(g1, k1, "gemini-flash", "curves", ok1); a2 = arm(g2, k2, "sonnet-score-api", "summary", ok2)
    assert [x["ok"] for x in dual.release_pair([a1, a2])] == [True, True]                      # still usable: preflight consumed nothing

    # arms fail independently; error text never leaks
    def boom(a, p): raise RuntimeError("secret-token-abc123 leaked in message")
    r = dual.release_pair([arm(g1, k1, "gemini-flash", "curves", boom), arm(g2, k2, "sonnet-score-api", "summary", ok2)])
    assert r[0] == {"audience": "gemini-flash", "ok": False, "error": "RuntimeError"} and r[1]["ok"] and "secret-token" not in str(r)
    def slow(a, p): _t.sleep(0.6); return 1
    r = dual.release_pair([arm(g1, k1, "gemini-flash", "curves", slow), arm(g2, k2, "sonnet-score-api", "summary", ok2)], timeout=0.1)
    assert r[0]["error"] == "timeout" and r[1]["ok"]

    # structural refusals: same API twice, shared challenge, wrong arm count
    x, y = arm(g1, k1, "gemini-flash", "curves", ok1), arm(g1, k1, "gemini-flash", "curves", ok1)
    for pair in ([x, y], [x], [x, dict(a2, ch=x["ch"])]):
        try:
            dual.release_pair(pair); assert False
        except dual.PairError:
            pass
    # tattoo: depends on arm, digest, tick and key
    m = a1["manifest"]
    assert g1.tattoo(m, 5) == g1.tattoo(m, 5) != g1.tattoo(m, 6) and g1.tattoo(m, 5) != g2.tattoo(m, 5) and len(g1.tattoo(m, 5)) == 10


# ---- chartui CLI (needs node; skipped without it) ------------------------------------------------------------------
import json as _json, shutil, subprocess
import pytest

_ROOT = Path(__file__).parents[2]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _cli(*args):
    r = subprocess.run([shutil.which("node"), str(_ROOT / "bin/chartui.mjs"), *args], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


def _mesh_meta():
    spec = importlib.util.spec_from_file_location("mesh_meta_t", _ROOT / "mesh_meta.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


@needs_node
def test_cli_mesh_is_watertight_and_reads_in_mesh_meta(tmp_path):
    mm = _mesh_meta()
    for kind in ("trefoil", "figure_eight", "torus_knot"):
        out = tmp_path / f"{kind}.stl"
        code, so, _ = _cli("mesh", kind, "--samples", "64", "--sides", "8", "--radius", "0.3", "--out", str(out))
        assert code == 0
        info = _json.loads(so)
        V, F = mm.read_stl(out.read_bytes())
        assert len(F) == info["triangles"] == 64 * 8 * 2
        V, F = mm.weld(V, F)
        edges = {}
        for a, b, c in F:
            for e in ((a, b), (b, c), (c, a)):
                key = tuple(sorted(e)); edges[key] = edges.get(key, 0) + 1
        assert set(edges.values()) == {2}                                   # every edge shared by exactly two triangles
        assert len(V) - len(edges) + len(F) == 0                            # Euler characteristic of a torus
        stl, meta = mm.build_meshmeta(V, F)                                 # the repo's own .meshmeta tool accepts it
        assert len(stl) == 84 + 50 * len(F) and info["volume"] > 0
    assert _json.loads(_cli("mesh", "trefoil", "--out", str(tmp_path / "a.stl"))[1])["selfIntersects"] is False
    assert _json.loads(_cli("mesh", "figure_eight", "--out", str(tmp_path / "b.stl"))[1])["selfIntersects"] is True       # default radius too fat for this knot
    assert _json.loads(_cli("mesh", "figure_eight", "--radius", "0.3", "--out", str(tmp_path / "c.stl"))[1])["selfIntersects"] is False
    assert _json.loads(_cli("mesh", "torus_knot", "--out", str(tmp_path / "d.stl"))[1])["clearance"] > 0.5                # one real knot, not overlapping loops
    for bad in (["mesh", "blob", "--out", str(tmp_path / "e.stl")], ["mesh", "trefoil"], ["mesh", "trefoil", "--radius", "5", "--out", str(tmp_path / "f.stl")]):
        assert _cli(*bad)[0] == 2


@needs_node
def test_cli_named_equality_rules():
    P0 = '{"kind":"point","at":[0,0,0]}'
    T0 = '{"kind":"triangle","v":[[0,0,0],[0,0,0],[0,0,0]]}'
    T1 = '{"kind":"triangle","v":[[0,0,0],[1,0,0],[0,1,0]]}'
    C0 = '{"kind":"car","anchor":[0,0,0],"size":[4,2,1.5]}'
    assert _cli("equal", P0, T0, "--rule", "degenerate")[0] == 0              # point === triangle only once it has collapsed
    assert _cli("equal", P0, T1, "--rule", "degenerate")[0] == 1
    assert _cli("equal", P0, C0, "--rule", "anchor")[0] == 0                  # point === car through the car's reference point...
    assert _cli("equal", P0, C0, "--rule", "location")[0] == 1                # ...but not through its centre, which sits half a height up
    assert _cli("equal", P0, P0, "--rule", "strict")[0] == 0 and _cli("equal", P0, T0, "--rule", "strict")[0] == 1
    assert _cli("equal", P0, T0, "--rule", "location", "--tol", "0")[0] == 0
    for bad in (("equal", P0, T0), ("equal", P0, T0, "--rule", "made-up"), ("equal", "{", T0, "--rule", "strict"), ("equal", '{"kind":"blob"}', P0, "--rule", "location")):
        assert _cli(*bad)[0] == 2


@needs_node
def test_cli_slots_matches_python_policy_and_log_audit(tmp_path):
    sl, dl, g = _mod("slots"), _mod("digestlog"), _mod("sendgate")
    pol = _json.loads(_cli("slots")[1])
    assert pol["free"] == sl.FREE_SLOTS and pol["for"] == sl.PROFILE
    s = _scene(); log = dl.DigestLog()
    for i, why in enumerate(("", "ticket not signed", "ok é 日本 😀")):
        log.add(1000 + i, g.build_manifest(s, "summary", "gemini-flash", "x"), ("sent", "refused", "dry_run")[i], why)
    f = tmp_path / "log.jsonl"; log.save(f)
    code, so, _ = _cli("verify-log", str(f))
    assert code == 0 and _json.loads(so) == {"ok": True, "entries": 3, "head": log.head()}       # JS and Python agree on the chain, even with non-ASCII text
    assert _cli("verify-log", str(f), "--head", log.head())[0] == 0
    assert _cli("verify-log", str(f), "--head", "0" * 64)[0] == 2
    lines = f.read_text().splitlines(); bad = tmp_path / "bad.jsonl"
    bad.write_text("\n".join([lines[0].replace('"bytes":', '"bytes":9') if '"bytes":' in lines[0] else lines[0].replace("1000", "1001")] + lines[1:]) + "\n")
    assert _cli("verify-log", str(bad))[0] == 2
    bad.write_text("\n".join(lines[1:]) + "\n"); assert _cli("verify-log", str(bad))[0] == 2


def test_dual_tattoo_is_optional_per_api():
    dual, g = _mod("dual"), _mod("sendgate"); s = _scene()
    key = sigma2.generate(); k1, k2 = "fake-gemini-key-12345", "fake-login-secret-6789"
    g1, g2 = g.Gate(k1, key.public), g.Gate(k2, key.public)

    def arm(gate, k, aud, tier, **extra):
        m = g.build_manifest(s, tier, aud, "describe"); ch = g.challenge(aud, "describe")
        return dict({"gate": gate, "manifest": m, "ticket": gate.sign_ticket(m, key), "ch": ch, "proof": g.respond(k, ch), "sender": lambda a, p: "ok"}, **extra)

    r = dual.release_pair([arm(g1, k1, "gemini-flash", "curves"), arm(g2, k2, "sonnet-score-api", "summary", tattoo=False)])
    assert r[0]["ok"] and len(r[0]["tattoo"]) == 10 and r[1]["ok"] and "tattoo" not in r[1]      # on by default, off where the API says so
    r = dual.release_pair([arm(g1, k1, "gemini-flash", "curves", tattoo=False), arm(g2, k2, "sonnet-score-api", "summary", tattoo=False)])
    assert all(x["ok"] and "tattoo" not in x for x in r)


def test_claims_carry_the_per_cell_mente_fingerprint():
    """The 12-item claim set is unchanged; its "mente" item may be the fingerprint of one coefficient per cell."""
    from cure_oracle.qpu_lego import layout as L
    gl, sl, g = _mod("gameloop"), _mod("slots"), _mod("sendgate"); T = 1_800_000_000
    h = g.key_handle("fake-test-key-123456")
    vec = [0.5] * 28; vec[3] = 0.9
    fp = L.mente_commit(L.SONNET, vec)
    assert sl.is_fingerprint(fp) and len(sl.CLAIMS) == 12
    c = sl.new_claims(h, T, mente=fp, indicator_slots=1)
    assert c["mente"] == fp and set(c) == set(sl.CLAIMS)
    for bad in ("mv1:xyz", "mv1:" + "0" * 15, "0.5", True, "mv2:" + "0" * 16, None):
        try:
            sl.validate_claims(dict(c, mente=bad)); assert False, bad
        except sl.SlotError:
            pass
    op = gl.Operator("maintenance"); op.enroll(c); op.set_state("open")
    now = T + 100
    assert op.login(h, op.player_code(h, now), fp, now)["mente"] == fp
    other = L.mente_commit(L.SONNET, [0.5] * 28)
    for label, given in (("other vector", other), ("single number", 0.5), ("missing", None)):
        try:
            op.login(h, op.player_code(h, now + 30), given, now + 30); assert False, label
        except gl.LoopError:
            pass
    # right fingerprint but a code derived from another fingerprint is refused too
    wrong = sl.rolling_code(sl.login_secret(op._phrase[h], op.claims(h)), (now + 60) // sl.TICK, other)
    try:
        op.login(h, wrong, fp, now + 60); assert False
    except gl.LoopError:
        pass


def test_hash_conceal_plain_is_inverted_commitment_is_not():
    hc = _mod("hash_conceal")
    assert len(hc.labels()) == 12 and len(hc.cells()) == 40
    for lab in hc.labels():                                  # every bare hash is recovered from the public label list
        assert hc.invert_plain(hc.plain(lab)) == [lab]
    key = b"k" * 32
    tag = hc.keyed(key, "SPIRAL_FAIRY", "G_0_5", "n1", "FRUITY")
    assert hc.keyed_check(key, "SPIRAL_FAIRY", "G_0_5", "n1", tag) == ["FRUITY"]            # the key holder can test guesses
    assert hc.keyed_check(b"x" * 32, "SPIRAL_FAIRY", "G_0_5", "n1", tag) == []              # a wrong key learns nothing
    assert tag != hc.keyed(key, "SPIRAL_FAIRY", "G_0_5", "n2", "FRUITY")                    # fresh nonce, different tag
    c, r = hc.commit("FRUITY")
    assert hc.open_commit(c, "FRUITY", r) and not hc.open_commit(c, "CITRUS", r)
    assert hc.commit("FRUITY")[0] != c                                                      # fresh blinder, unlinkable
    assert all(hc.invert_plain(c) == [] for _ in range(1))                                  # the dictionary attack finds nothing
    try:
        hc.commit("FRUITY", b"short"); assert False
    except ValueError:
        pass


def test_tag_leak_deterministic_tags_leak_fresh_ones_do_not():
    import sys
    hc = _mod("hash_conceal")
    sys.modules["hash_conceal"] = hc                          # tag_leak imports it by name
    tl = _mod("tag_leak")
    r = tl.run(sizes=(500,), trials=4)
    g, pc, nn, cm = (r[("zipf", s, 500)] for s in ("global", "percell", "nonce", "commit"))
    assert g["link"] == 1.0 and g["false"] == 0.0 and g["acc"] > g["base_letter"] + 0.15      # equal tags link everything; names follow from frequency
    assert pc["link"] < 0.06 and pc["false"] == 0.0
    for fresh in (nn, cm):
        assert fresh["link"] == 0.0 and fresh["acc"] == fresh["base"]                          # nothing beyond the prior
    assert r == tl.run(sizes=(500,), trials=4)                                                 # seeded, reproducible


def test_accel_plan_fits_the_cap_and_gates():
    ap = _mod("accel_plan")
    assert ap.load_cap_seconds() == 600
    p = ap.plan(18, 600)
    assert p["fits"] and p["total_est_s"] <= 480 and p["stages"][0]["est_s"] == 0 and not p["rate_is_measured"]
    assert [s["stage"] for s in p["stages"]] == ["W0", "W1", "W2", "W3", "W4"]
    shots = [s["shots"] for s in p["stages"][1:]]
    assert shots[0] == 256 and all(s % 2 == 0 for s in shots)
    fast = ap.rescale(p, 3.0)                               # a faster measured rate buys more shots, same cap
    assert fast["rate_is_measured"] and fast["stages"][4]["shots"] >= p["stages"][4]["shots"] and fast["fits"]
    slow = ap.plan(18, 600, 400.0)                          # too slow: later stages drop to zero instead of overspending
    assert slow["fits"] and slow["stages"][-1]["shots"] == 0
    ok, why = ap.gate(p["stages"][2], 0.4, 10.0, 5.0, 600)
    assert not ok and "below" in why
    assert ap.gate(p["stages"][2], 0.9, 10.0, 5.0, 600) == (True, "ok")
    assert not ap.gate(p["stages"][2], 0.9, 470.0, 20.0, 600)[0]
    with pytest.raises(ValueError):
        ap.plan(0)


def test_unitpack_life_units_and_signed_manifest():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    up = _mod("unitpack")
    blinker = 0b111 << (3 * 8 + 2)
    block = (0b11 << (1 * 8 + 1)) | (0b11 << (2 * 8 + 1))
    glider = sum(1 << (y * 8 + x) for x, y in ((1, 0), (2, 1), (0, 2), (1, 2), (2, 2)))
    g = glider
    for _ in range(32):                                       # a glider moves one cell diagonally per 4 generations and is back after 32 on the 8x8 torus
        g = up.step(g)
    assert up.step(up.step(blinker)) == blinker != up.step(blinker) and up.step(block) == block and g == glider
    m = up.manifest()
    es = m["entries"]
    fw = _mod("flavorwheel")
    assert m["count"] == 270 and len(es) == 270 and {e["sigil"] for e in es} == set(range(1, 73)) and len({e["unit"] for e in es}) == 18
    assert sum(e["kind"] == "flower" for e in es) == 120 and sum(e["kind"] == "herb" for e in es) == 150
    assert len({e["name"] for e in es}) == 270 and all(e["sigil_name"] == fw.LEAVES[e["sigil"] - 1] and e["name"].startswith(e["sigil_name"] + ".") for e in es)
    assert {tuple(e["cell"]) for e in es} == {(x, y) for x in range(8) for y in range(6)}
    assert all(len(e["pop"]) == 17 and len(e["mente"]) == 8 and e["mv"].startswith("mv1:") and len(e["mv"]) == 20 for e in es)
    assert sum(m["fates"].values()) == 270 and m["ran_on_hardware"] is False
    assert m["entries_digest"] == up.manifest()["entries_digest"]
    assert m["entries_digest"] == "633b8d0c36e79047a45ccb159d7eac4c8f6503ab419d1823d671cd42b04ac6d1"
    sigma2 = pytest.importorskip("ppc_sdk.sigma2")
    pytest.importorskip("cryptography")
    k, other = sigma2.generate(), sigma2.generate()
    s = up.sign(m, k)
    assert up.verify(s, {k.id}) == k.id
    for bad in (dict(s, count=269), dict(s, backend_noted="x")):
        with pytest.raises(ValueError):
            up.verify(bad)
    es2 = [dict(e) for e in es]; es2[5]["sigil"] = 9
    with pytest.raises(ValueError):
        up.verify(dict(s, entries=es2))
    with pytest.raises(ValueError):
        up.verify(s, {other.id})


def test_flavorwheel_has_72_leaves_matching_the_sigil_slots():
    fw = _mod("flavorwheel")
    assert len(fw.LEAVES) == 72 == len(set(fw.LEAVES)) and fw.sigil_name(1) == "mimosa" and fw.sigil_name(72) == "tabasco"
    assert {f: sum(fw.FAMILY[w] == f for w in fw.LEAVES) for f in fw.WHEEL} == {"SWEET": 19, "SOUR": 15, "BITTER": 20, "SPICY": 18}
    assert len(fw.BOTANICAL) == 18 and set(fw.BOTANICAL) <= set(fw.LEAVES)
    for bad in (0, 73):
        with pytest.raises(ValueError):
            fw.sigil_name(bad)


def test_seedgrid_commitments_keep_titles_out_of_public_data():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sg, up = _mod("seedgrid"), _mod("unitpack")
    grid = [[[f"seed-{x}-{y}"] for x in range(8)] for y in range(6)]
    grid[0][1] = None
    grid[2][3] = ["alpha", "beta"]
    sec, other = b"s" * 32, b"t" * 32
    cs = sg.commitments(grid, sec)
    assert cs[(1, 0)] is None and sum(v is not None for v in cs.values()) == 47 and cs == sg.commitments(grid, sec) != sg.commitments(grid, other)
    assert sg.opens(sec, 3, 2, "alpha & beta", cs[(3, 2)]) and not sg.opens(sec, 3, 2, "alpha", cs[(3, 2)]) and not sg.opens(other, 3, 2, "alpha & beta", cs[(3, 2)])
    pub = sg.public_grid(grid, sec)
    assert len(pub) == 48 and "seed-" not in str(pub) and "alpha" not in str(pub)
    m = up.manifest(seeds=cs)
    assert "seed-" not in str(m) and all(e["seed_commit"] == cs[tuple(e["cell"])] for e in m["entries"])
    priv = sg.private_pack(m, grid)
    assert priv["private"] and priv["entries"][0]["seed_title"] == "seed-0-0" and "seed_title" not in m["entries"][0]
    assert any(e["seed_title"] is None for e in priv["entries"])                     # the blank cell
    for bad in ([[None] * 8] * 5, [[None] * 7] * 6):
        with pytest.raises(ValueError):
            sg.commitments(bad, sec)
    with pytest.raises(ValueError):
        sg.blinder(b"short", 0, 0, "x")
    f = Path(__file__).resolve().parents[2] / "docs/unitpack/unitpack-2.json"           # the committed public pack
    pk = _json.loads(f.read_text(encoding="utf-8"))
    assert pk["format"] == "unitpack/2" and pk["count"] == 270 and not any("seed_title" in e for e in pk["entries"])
    blank = [e for e in pk["entries"] if e["cell"] == [1, 0]]
    assert len(blank) == 6 and all(e["seed_commit"] is None for e in blank) and sum(e["seed_commit"] is None for e in pk["entries"]) == 6    # only the blank cell has no commitment
    import hashlib
    assert hashlib.sha256(up.canon(pk["entries"])).hexdigest() == pk["entries_digest"]


def test_accel_schedule_400_years_is_calendar_exact_and_within_the_cap():
    import sys
    from datetime import date
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "kaggle/lego_circuit"))
    sch = _mod("accel_schedule")
    s = sch.summary(400)
    assert s["days"] == 146097 and s["leap_days"] == 97 and s["end_exclusive"] == "2426-12-20" and s["rate_assumed"]
    c = s["counts"]
    assert c["accel.W1"] == c["kit.status_check"] == 20871 == 146097 // 7          # every weekday occurs the same number of times in 400 years
    assert c["accel.W2"] == c["accel.W3"] == c["accel.W4"] == c["os.grid_compact"] == 4800 == 400 * 12
    assert c["accel.review"] == 400 and c["accel.policy_review"] == 4 and c["os.health"] == c["accel.W0"] == 146097
    assert s["peak_day_hw_s"] <= s["usable_per_day_s"] and s["total_hw_s"] < 146097 * s["usable_per_day_s"]
    ids = lambda d: {t["id"] for t in sch.due(d)}
    assert ids(date(2027, 1, 4)) == {"os.health", "accel.W0", "accel.W1", "kit.status_check", "accel.W2", "accel.W3", "accel.W4", "os.grid_compact"}   # first Monday of Jan 2027
    assert ids(date(2027, 1, 11)) == {"os.health", "accel.W0", "accel.W1", "kit.status_check"}
    assert ids(date(2027, 1, 12)) == {"os.health", "accel.W0"}
    assert "accel.policy_review" in ids(date(2100, 1, 1)) and "accel.policy_review" not in ids(date(2101, 1, 1)) and "accel.review" in ids(date(2101, 1, 1))
    assert not calendar_isleap(2100) and calendar_isleap(2400)
    kit = [t for t in sch.due(date(2027, 1, 4)) if t["lane"] == "kit"][0]
    assert kit["manual"] and kit["target"] is None                                  # nothing is automated for the undefined kit
    lanes = {t["lane"] for t in sch.due(date(2027, 1, 4))}
    assert lanes == {"os", "accel", "kit"}


def calendar_isleap(y):
    import calendar
    return calendar.isleap(y)


def test_bikekit_needs_the_key_to_change_qubits_and_maps_400_years():
    bk = _mod("bikekit")
    assert bk.unlocked({}) is False and bk.unlocked({"IBM_DASH_API_KEY": "  "}) is False and bk.unlocked({"IBM_DASH_API_KEY": "x"}) is True
    k = bk.BikeKit()
    assert k.qubits == 3
    for n in (4, 2, 5):
        with pytest.raises((PermissionError, ValueError)):
            k.set_qubits(n)
    k4 = bk.BikeKit(4, key_present=True)
    assert k4.qubits == 4 and k4.set_qubits(3) == 3 and k4.set_qubits(4) == 4
    with pytest.raises(PermissionError):
        bk.BikeKit(4)
    for kit, n in ((k, 3), (k4, 4)):
        assert kit.react(0)[0] == 1.0 and kit.react(1)[5] == 1.0 and len(kit.react(0.3)) == 1 << n
        assert abs(sum(kit.react(0.37)) - 1) < 1e-4
    assert abs(sum(k4.react(0.5)) - 1) < 1e-4 and max(k4.react(0.5)) - min(k4.react(0.5)) < 1e-6        # fraction 1/2: uniform
    rings = bk.holo_map(k4, 400, 100)
    assert [r["ly"] for r in rings] == [0, 100, 200, 300, 400] and rings[0]["peak"] == "0000" and rings[-1]["peak"] == "1010" and rings[-1]["peak_p"] == 1.0
    for bad in (0, 401, "x"):
        with pytest.raises(ValueError):
            bk.holo_map(k4, bad)
    for bad in (-0.1, 1.1, True, "0.5"):
        with pytest.raises(ValueError):
            k.react(bad)


def test_metal_table_and_sigma_cells():
    mt = _mod("metaltable")
    t = mt.table()
    assert len(t) == 14 and {m["symbol"] for m in t} >= {"Li", "Nd", "Pt", "W"} and all(0 <= m["cell"][0] < 8 and 0 <= m["cell"][1] < 6 for m in t)
    assert mt.BY_SYMBOL["Pt"][2] == 78 and mt.sigma_cell(78) == (6, 3) and mt.BY_SYMBOL["Nd"][2] == 60
    for bad in (0, 119, True, "3"):
        with pytest.raises(ValueError):
            mt.sigma_cell(bad)


def test_fikumail_lines_commands_templates_and_inbox():
    sigma2 = pytest.importorskip("ppc_sdk.sigma2")
    pytest.importorskip("cryptography")
    fm, bk = _mod("fikumail"), _mod("bikekit")
    a = fm.position_from_url("https://game.example/play?x=10&y=20&lap=2")
    b = fm.position_from_url("http://other.example/run?y=40&x=200")
    assert a == [10, 20] and b == [200, 40] and fm.fiku_of(a, b)["shape"] == "LINE" and fm.fiku_of([5, 5], [9, 12])["shape"] == "KNOT"
    for bad in ("ftp://x/?x=1&y=1", "https://x/?x=1", "https://x/?x=300&y=1", "https://x/?x=a&y=1", "javascript:alert(1)"):
        with pytest.raises(fm.MailError):
            fm.position_from_url(bad)
    ka, kb, ke = sigma2.generate(), sigma2.generate(), sigma2.generate()
    now = 1_800_000_000
    inbox = fm.Inbox({"A": {ka.id}, "B": {kb.id}}, lambda: now)
    line = fm.sign(fm.make_line("A", "B", a, b, fm.render("今 {fiku} 位置 {pos_a} から {pos_b} へ", {"fiku": "LINE", "pos_a": a, "pos_b": b}), now), ka)
    got = inbox.accept(line)
    assert got["kind"] == "line" and "LINE" in got["text"] and fm.dispatch(got, bk.BikeKit())["say"] == got["text"]
    with pytest.raises(fm.MailError, match="nonce"):
        inbox.accept(line)
    kit = bk.BikeKit(3, key_present=True)
    cmds = (("hologram.map", [400]), ("kit.qubits", [4]), ("metal.show", ["Dy"]), ("fiku.place", [1, 2, 3, 4]))
    outs = []
    for name, args in cmds:
        m = fm.Inbox({"B": {kb.id}}, lambda: now).accept(fm.sign(fm.make_command("B", "A", a, b, name, args, now), kb))
        outs.append(fm.dispatch(m, kit))
    assert len(outs[0]["rings"]) >= 2 and outs[1]["qubits"] == 4 and outs[2]["metal"]["z"] == 66 and outs[3]["fiku"]["shape"] == "KNOT"
    with pytest.raises(PermissionError):                                  # a command cannot get past the kit's own rule
        fm.dispatch(fm.Inbox({"B": {kb.id}}, lambda: now).accept(fm.sign(fm.make_command("B", "A", a, b, "kit.qubits", [4], now), kb)), bk.BikeKit())
    # refusals
    for name, args in (("os.system", ["ls"]), ("hologram.map", [0]), ("hologram.map", [401]), ("kit.qubits", [5]), ("metal.show", ["Zz"]), ("fiku.place", [1, 2, 3]), ("metal.show", [["Pt"]])):
        with pytest.raises(fm.MailError):
            fm.make_command("A", "B", a, b, name, args, now)
    for bad in ("", "x" * 121, "line\nbreak", "tab\there"):
        with pytest.raises(fm.MailError):
            fm.make_line("A", "B", a, b, bad, now)
    for t in ("{secret}", "{fiku", "fiku}", "{__class__}", "{}"):
        with pytest.raises(fm.MailError):
            fm.render(t, {"fiku": "LINE"})
    forged = dict(line, text="changed")
    wrong_sender = fm.sign(fm.make_line("A", "B", a, b, "hi", now), ke)
    spoof = fm.sign(fm.make_line("B", "A", a, b, "hi", now), ka)                    # A's key claiming to be B
    old = fm.sign(fm.make_line("A", "B", a, b, "hi", now - 5000), ka)
    for bad in (forged, wrong_sender, spoof, old, dict(line, nonce="0" * 16), dict(line, extra=1), {k: v for k, v in line.items() if k != "sigma"}):
        with pytest.raises(fm.MailError):
            fm.Inbox({"A": {ka.id}, "B": {kb.id}}, lambda: now).accept(bad)
    h1, h2 = fm.address_handle(b"s" * 32, "A@example.test"), fm.address_handle(b"s" * 32, " a@Example.test ")
    assert h1 == h2 and h1.startswith("mh1-") and "example" not in h1 and h1 != fm.address_handle(b"t" * 32, "a@example.test")
    for args in ((b"short", "a@b.test"), (b"s" * 32, "no-at-sign")):
        with pytest.raises(fm.MailError):
            fm.address_handle(*args)
